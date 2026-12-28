"""RT-JEPA–WSM causal multimodal predictive model backend.

This is a trainable research reference, not a V-JEPA reproduction or a
validated general world model. It consumes modality-specific adapter features,
keeps a causal recurrent context, predicts future latent states conditioned on
candidate action sequences, and estimates a task-specific joint categorical
law over next observation and successor-state proxies.

The model outputs predictions only. Canonical world state is updated elsewhere
from measurement-backed evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping, Sequence

try:
    import torch
    from torch import nn
    import torch.nn.functional as F
except ImportError as exc:  # keep the non-ML OS runtime usable without PyTorch
    raise ImportError(
        "RT-JEPA–WSM Torch backend requires PyTorch; install the optional model dependencies"
    ) from exc


@dataclass(frozen=True)
class RTJEPAWSMConfig:
    modality_dims: Mapping[str, int]
    action_dim: int
    executed_action_dim: int | None = None
    candidate_action_dim: int | None = None
    quality_dim: int = 4
    time_feature_dim: int = 2
    latent_dim: int = 96
    memory_dim: int = 128
    width: int = 192
    max_horizons: int = 8
    observation_classes: int = 8
    successor_state_classes: int = 8
    ema_tau: float = 0.01

    def __post_init__(self) -> None:
        if not self.modality_dims or any(not k.strip() or isinstance(v, bool) or v < 1
                                         for k, v in self.modality_dims.items()):
            raise ValueError("modality_dims must map names to positive dimensions")
        for name in ("action_dim", "quality_dim", "time_feature_dim", "latent_dim",
                     "memory_dim", "width", "max_horizons", "observation_classes",
                     "successor_state_classes"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("executed_action_dim", "candidate_action_dim"):
            value = getattr(self, name)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, int) or value < 1
            ):
                raise ValueError(f"{name} must be a positive integer when supplied")
        if not 0.0 < self.ema_tau <= 1.0:
            raise ValueError("ema_tau must lie in (0,1]")

    @property
    def effective_executed_action_dim(self) -> int:
        return self.executed_action_dim or self.action_dim

    @property
    def effective_candidate_action_dim(self) -> int:
        return self.candidate_action_dim or self.action_dim


class _MLP(nn.Module):
    def __init__(self, input_dim: int, output_dim: int, width: int) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, width),
            nn.LayerNorm(width),
            nn.GELU(),
            nn.Linear(width, width),
            nn.GELU(),
            nn.Linear(width, output_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


@dataclass
class WSMForecast:
    horizon_index: int
    predicted_latent: torch.Tensor
    latent_scale: torch.Tensor
    joint_logits: torch.Tensor

    def joint_probabilities(self) -> torch.Tensor:
        return torch.softmax(self.joint_logits.flatten(start_dim=-2), dim=-1).reshape_as(self.joint_logits)

    def observation_marginal(self) -> torch.Tensor:
        return self.joint_probabilities().sum(dim=-1)

    def successor_state_marginal(self) -> torch.Tensor:
        return self.joint_probabilities().sum(dim=-2)


@dataclass
class WSMTrainingOutput:
    total_loss: torch.Tensor
    latent_loss: torch.Tensor
    joint_nll: torch.Tensor
    prediction_count: int
    scale_nll: torch.Tensor
    valid_target_count: int


class RTJEPAWSM(nn.Module):
    """Causal multimodal encoder, recurrent world-state estimator and predictor.

    Input tensors use batch-first layout. For each modality:
      modalities[name]      [B, T, feature_dim]
      valid_masks[name]     [B, T] boolean
      quality_features[name][B, T, quality_dim]
      time_features[name]   [B, T, time_feature_dim]

    past_actions is [B,T,A_exec], with index t containing the realized effect
    of the action executed between observations t-1 and t. Candidate future
    action sequences are [B,H,A_candidate] and contain semantic requests only.
    A_exec and A_candidate may have different dimensions. During training,
    executed_actions[t] caused observation t+1 and is used only to condition
    the forecast from observation t to its future target.
    """

    def __init__(self, config: RTJEPAWSMConfig) -> None:
        super().__init__()
        self.config = config
        self.modalities = tuple(sorted(config.modality_dims))
        self.context_encoders = nn.ModuleDict({
            name: _MLP(dim, config.latent_dim, config.width)
            for name, dim in config.modality_dims.items()
        })
        self.target_encoders = nn.ModuleDict({
            name: _MLP(dim, config.latent_dim, config.width)
            for name, dim in config.modality_dims.items()
        })
        self.quality_encoders = nn.ModuleDict({
            name: nn.Linear(config.quality_dim, config.latent_dim)
            for name in config.modality_dims
        })
        self.time_encoders = nn.ModuleDict({
            name: nn.Linear(config.time_feature_dim, config.latent_dim)
            for name in config.modality_dims
        })
        self.attention_scores = nn.ModuleDict({
            name: nn.Sequential(nn.Linear(config.latent_dim * 2, config.width),
                                nn.Tanh(), nn.Linear(config.width, 1))
            for name in config.modality_dims
        })
        self.fusion_query = nn.Parameter(torch.zeros(config.latent_dim))
        nn.init.normal_(self.fusion_query, std=0.02)
        self.missing_observation = nn.Parameter(torch.zeros(config.latent_dim))

        # The target path is a complete EMA copy of the representation and
        # fusion stack. Sharing online quality/time/attention modules with the
        # target path weakens the stop-gradient target definition.
        self.target_quality_encoders = nn.ModuleDict({
            name: nn.Linear(config.quality_dim, config.latent_dim)
            for name in config.modality_dims
        })
        self.target_time_encoders = nn.ModuleDict({
            name: nn.Linear(config.time_feature_dim, config.latent_dim)
            for name in config.modality_dims
        })
        self.target_attention_scores = nn.ModuleDict({
            name: nn.Sequential(nn.Linear(config.latent_dim * 2, config.width),
                                nn.Tanh(), nn.Linear(config.width, 1))
            for name in config.modality_dims
        })
        self.target_fusion_query = nn.Parameter(
            self.fusion_query.detach().clone(), requires_grad=False
        )
        self.target_missing_observation = nn.Parameter(
            self.missing_observation.detach().clone(), requires_grad=False
        )
        self.context_gru = nn.GRU(
            input_size=config.latent_dim + config.effective_executed_action_dim,
            hidden_size=config.memory_dim,
            batch_first=True,
        )
        # Training transitions consume realized effect vectors; prospective
        # rollout consumes semantic candidate requests. Their input widths and
        # semantics differ, but both map into the same memory_dim prediction space.
        self.executed_action_gru = nn.GRU(
            input_size=config.effective_executed_action_dim,
            hidden_size=config.memory_dim,
            batch_first=True,
        )
        self.candidate_action_gru = nn.GRU(
            input_size=config.effective_candidate_action_dim,
            hidden_size=config.memory_dim,
            batch_first=True,
        )
        self.horizon_embedding = nn.Embedding(config.max_horizons, config.memory_dim)
        self.predictor = _MLP(config.memory_dim * 3, config.latent_dim, config.width)
        self.scale_head = nn.Linear(config.latent_dim, config.latent_dim)
        joint_size = config.observation_classes * config.successor_state_classes
        self.joint_outcome_head = _MLP(config.latent_dim, joint_size, config.width)
        for modality in self.modalities:
            module_pairs = (
                (self.target_encoders[modality], self.context_encoders[modality]),
                (self.target_quality_encoders[modality], self.quality_encoders[modality]),
                (self.target_time_encoders[modality], self.time_encoders[modality]),
                (self.target_attention_scores[modality], self.attention_scores[modality]),
            )
            for target_module, online_module in module_pairs:
                target_module.load_state_dict(online_module.state_dict())
                for parameter in target_module.parameters():
                    parameter.requires_grad_(False)

    @property
    def model_contract(self) -> dict[str, object]:
        return {
            "architecture_id": "rt-jepa-wsm-multimodal-reference",
            "architecture_version": "0.3.0",
            "modality_names": list(self.modalities),
            "action_dim": self.config.action_dim,
            "executed_action_dim": self.config.effective_executed_action_dim,
            "candidate_action_dim": self.config.effective_candidate_action_dim,
            "action_semantics": {
                "history": (
                    "realized_executed_effect"
                    if self.config.executed_action_dim is not None
                    else "legacy_shared_numeric_action"
                ),
                "future": (
                    "semantic_candidate_request"
                    if self.config.candidate_action_dim is not None
                    else "legacy_shared_numeric_action"
                ),
                "executed_schema_id": (
                    "oranthra.presentation.executed-effect-features.v1"
                    if self.config.executed_action_dim is not None
                    else "oranthra.action.numeric.v1"
                ),
                "candidate_schema_id": (
                    "oranthra.presentation.candidate-features.v1"
                    if self.config.candidate_action_dim is not None
                    else "oranthra.action.numeric.v1"
                ),
                "training_transition_input": "executed_action_gru",
                "prospective_rollout_input": "candidate_action_gru"
            },
            "quality_dim": self.config.quality_dim,
            "time_feature_dim": self.config.time_feature_dim,
            "latent_dim": self.config.latent_dim,
            "memory_dim": self.config.memory_dim,
            "max_horizons": self.config.max_horizons,
            "joint_observation_classes": self.config.observation_classes,
            "joint_successor_state_classes": self.config.successor_state_classes,
            "ema_tau": self.config.ema_tau,
            "target_fusion": "full_ema_copy",
            "latent_scale_objective": "masked_diagonal_gaussian_nll",
            "prediction_is_canonical_state": False,
        }

    def initial_memory(self, batch_size: int, *, device: torch.device) -> torch.Tensor:
        if batch_size < 1:
            raise ValueError("batch_size must be positive")
        return torch.zeros(batch_size, self.config.memory_dim, device=device)

    def _validate_inputs(
        self,
        modalities: Mapping[str, torch.Tensor],
        valid_masks: Mapping[str, torch.Tensor],
        quality_features: Mapping[str, torch.Tensor],
        time_features: Mapping[str, torch.Tensor],
    ) -> tuple[int, int]:
        missing = set(self.modalities) - set(modalities)
        if missing:
            raise ValueError(f"missing modality tensors: {sorted(missing)}")
        batch_size = time_steps = None
        for name in self.modalities:
            x = modalities[name]
            mask = valid_masks[name]
            quality = quality_features[name]
            time = time_features[name]
            if x.ndim != 3 or x.shape[-1] != self.config.modality_dims[name]:
                raise ValueError(f"{name} must have shape [B,T,{self.config.modality_dims[name]}]")
            b, t = x.shape[:2]
            if mask.shape != (b, t) or mask.dtype != torch.bool:
                raise ValueError(f"{name} validity mask must be boolean [B,T]")
            if quality.shape != (b, t, self.config.quality_dim):
                raise ValueError(f"{name} quality features have incorrect shape")
            if time.shape != (b, t, self.config.time_feature_dim):
                raise ValueError(f"{name} time features have incorrect shape")
            if batch_size is None:
                batch_size, time_steps = b, t
            elif (b, t) != (batch_size, time_steps):
                raise ValueError("all modality streams must share B,T dimensions")
            if not torch.isfinite(x).all() or not torch.isfinite(quality).all() or not torch.isfinite(time).all():
                raise ValueError(f"{name} inputs must be finite")
        return int(batch_size), int(time_steps)

    def fuse_modalities(
        self,
        modalities: Mapping[str, torch.Tensor],
        valid_masks: Mapping[str, torch.Tensor],
        quality_features: Mapping[str, torch.Tensor],
        time_features: Mapping[str, torch.Tensor],
        *,
        target: bool = False,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Fuse already-aligned modalities while retaining quality and time channels."""
        batch_size, time_steps = self._validate_inputs(
            modalities, valid_masks, quality_features, time_features
        )
        tokens, masks, scores = [], [], []
        if target:
            encoders = self.target_encoders
            quality_encoders = self.target_quality_encoders
            time_encoders = self.target_time_encoders
            attention_scores = self.target_attention_scores
            query_parameter = self.target_fusion_query
            missing_token = self.target_missing_observation
        else:
            encoders = self.context_encoders
            quality_encoders = self.quality_encoders
            time_encoders = self.time_encoders
            attention_scores = self.attention_scores
            query_parameter = self.fusion_query
            missing_token = self.missing_observation
        query = query_parameter.view(1, 1, -1).expand(batch_size, time_steps, -1)
        for name in self.modalities:
            value = (
                encoders[name](modalities[name])
                + quality_encoders[name](quality_features[name])
                + time_encoders[name](time_features[name])
            )
            score = attention_scores[name](torch.cat((value, query), dim=-1)).squeeze(-1)
            tokens.append(value)
            masks.append(valid_masks[name])
            scores.append(score)
        token_tensor = torch.stack(tokens, dim=2)  # [B,T,M,D]
        mask_tensor = torch.stack(masks, dim=2)    # [B,T,M]
        score_tensor = torch.stack(scores, dim=2)  # [B,T,M]
        has_observation = mask_tensor.any(dim=-1)
        masked_scores = score_tensor.masked_fill(~mask_tensor, torch.finfo(score_tensor.dtype).min)
        weights = torch.softmax(masked_scores, dim=-1)
        weights = torch.where(has_observation.unsqueeze(-1), weights, torch.zeros_like(weights))
        fused = (weights.unsqueeze(-1) * token_tensor).sum(dim=2)
        fused = torch.where(
            has_observation.unsqueeze(-1),
            fused,
            missing_token.view(1, 1, -1).expand(batch_size, time_steps, -1),
        )
        return fused, has_observation

    def encode_context(
        self,
        modalities: Mapping[str, torch.Tensor],
        valid_masks: Mapping[str, torch.Tensor],
        quality_features: Mapping[str, torch.Tensor],
        time_features: Mapping[str, torch.Tensor],
        past_actions: torch.Tensor,
        *,
        initial_memory: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        batch_size, time_steps = self._validate_inputs(
            modalities, valid_masks, quality_features, time_features
        )
        if past_actions.shape != (batch_size, time_steps, self.config.effective_executed_action_dim):
            raise ValueError("past_actions must have shape [B,T,A]")
        if not torch.isfinite(past_actions).all():
            raise ValueError("past_actions must be finite")
        fused, observed = self.fuse_modalities(
            modalities, valid_masks, quality_features, time_features, target=False
        )
        recurrent_input = torch.cat((fused, past_actions), dim=-1)
        if initial_memory is None:
            states, hidden = self.context_gru(recurrent_input)
        else:
            if initial_memory.shape != (1, batch_size, self.config.memory_dim):
                raise ValueError("initial_memory must have shape [1,B,memory_dim]")
            states, hidden = self.context_gru(recurrent_input, initial_memory)
        return states, hidden

    def _predict_one(
        self,
        context_state: torch.Tensor,
        action_sequence: torch.Tensor,
        horizon_index: int,
        *,
        action_kind: str,
    ) -> WSMForecast:
        if action_sequence.ndim != 3 or action_sequence.shape[1] < 1:
            raise ValueError("action_sequence must have shape [B,H,A] with H>=1")
        if action_kind == "executed":
            expected_dim = self.config.effective_executed_action_dim
            action_encoder = self.executed_action_gru
        elif action_kind == "candidate":
            expected_dim = self.config.effective_candidate_action_dim
            action_encoder = self.candidate_action_gru
        else:
            raise ValueError("action_kind must be 'executed' or 'candidate'")
        if action_sequence.shape[-1] != expected_dim:
            raise ValueError(f"{action_kind} action dimension mismatch")
        if not 0 <= horizon_index < self.config.max_horizons:
            raise ValueError("horizon_index exceeds configured maximum")
        _, hidden = action_encoder(action_sequence)
        action_state = hidden[-1]
        horizon = self.horizon_embedding.weight[horizon_index].unsqueeze(0).expand(context_state.shape[0], -1)
        predicted = self.predictor(torch.cat((context_state, action_state, horizon), dim=-1))
        scale = F.softplus(self.scale_head(predicted)) + 1e-4
        logits = self.joint_outcome_head(predicted)
        logits = logits.reshape(
            -1, self.config.observation_classes, self.config.successor_state_classes
        )
        return WSMForecast(horizon_index + 1, predicted, scale, logits)

    def encode_stream_step(
        self,
        modalities: Mapping[str, torch.Tensor],
        valid_masks: Mapping[str, torch.Tensor],
        quality_features: Mapping[str, torch.Tensor],
        time_features: Mapping[str, torch.Tensor],
        previous_action: torch.Tensor,
        *,
        hidden: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Consume exactly one causal multimodal tick while retaining GRU state."""
        batch_size, time_steps = self._validate_inputs(
            modalities, valid_masks, quality_features, time_features
        )
        if time_steps != 1:
            raise ValueError("encode_stream_step accepts exactly one time index")
        if previous_action.shape != (batch_size, self.config.effective_executed_action_dim):
            raise ValueError("previous_action must have shape [B,A]")
        if not torch.isfinite(previous_action).all():
            raise ValueError("previous_action must be finite")
        if hidden is None:
            hidden = self.initial_memory(batch_size, device=previous_action.device).unsqueeze(0)
        if hidden.shape != (1, batch_size, self.config.memory_dim):
            raise ValueError("hidden must have shape [1,B,memory_dim]")
        fused, observed = self.fuse_modalities(
            modalities, valid_masks, quality_features, time_features, target=False
        )
        recurrent_input = torch.cat((fused, previous_action.unsqueeze(1)), dim=-1)
        state, next_hidden = self.context_gru(recurrent_input, hidden)
        return state[:, 0], next_hidden, observed[:, 0]

    def predict_from_memory(
        self,
        hidden: torch.Tensor,
        candidate_action_sequences: torch.Tensor,
    ) -> tuple[WSMForecast, ...]:
        """Predict action-conditioned horizons from a persistent streaming state."""
        if hidden.ndim != 3 or hidden.shape[0] != 1 or hidden.shape[2] != self.config.memory_dim:
            raise ValueError("hidden must have shape [1,B,memory_dim]")
        if candidate_action_sequences.ndim != 3 or candidate_action_sequences.shape[0] != hidden.shape[1]:
            raise ValueError("candidate_action_sequences must have shape [B,H,A]")
        if candidate_action_sequences.shape[1] < 1 or not torch.isfinite(candidate_action_sequences).all():
            raise ValueError("candidate action sequence must be non-empty and finite")
        if candidate_action_sequences.shape[2] != self.config.effective_candidate_action_dim:
            raise ValueError("candidate action dimension mismatch")
        count = min(candidate_action_sequences.shape[1], self.config.max_horizons)
        context_state = hidden[-1]
        return tuple(
            self._predict_one(context_state, candidate_action_sequences[:, :h], h - 1, action_kind="candidate")
            for h in range(1, count + 1)
        )

    def predict(
        self,
        modalities: Mapping[str, torch.Tensor],
        valid_masks: Mapping[str, torch.Tensor],
        quality_features: Mapping[str, torch.Tensor],
        time_features: Mapping[str, torch.Tensor],
        past_actions: torch.Tensor,
        candidate_action_sequences: torch.Tensor,
        *,
        initial_memory: torch.Tensor | None = None,
    ) -> tuple[WSMForecast, ...]:
        """Predict all prefixes of candidate action sequences from current history.

        No future observation enters this method. Candidate actions may be
        hypothetical and are not treated as executed actions or permission.
        """
        states, _ = self.encode_context(
            modalities, valid_masks, quality_features, time_features,
            past_actions, initial_memory=initial_memory,
        )
        context = states[:, -1]
        if candidate_action_sequences.ndim != 3:
            raise ValueError("candidate_action_sequences must have shape [B,H,A]")
        if candidate_action_sequences.shape[1] < 1 or not torch.isfinite(candidate_action_sequences).all():
            raise ValueError("candidate action sequence must be non-empty and finite")
        horizon = min(candidate_action_sequences.shape[1], self.config.max_horizons)
        return tuple(
            self._predict_one(context, candidate_action_sequences[:, :h], h - 1, action_kind="candidate")
            for h in range(1, horizon + 1)
        )

    def training_loss(
        self,
        modalities: Mapping[str, torch.Tensor],
        valid_masks: Mapping[str, torch.Tensor],
        quality_features: Mapping[str, torch.Tensor],
        time_features: Mapping[str, torch.Tensor],
        past_actions: torch.Tensor,
        executed_actions: torch.Tensor,
        *,
        observation_class_labels: torch.Tensor | None = None,
        successor_state_class_labels: torch.Tensor | None = None,
        latent_weight: float = 1.0,
        joint_weight: float = 0.25,
        uncertainty_weight: float = 0.1,
    ) -> WSMTrainingOutput:
        """JEPA latent prediction plus optional joint observable-outcome training.

        Training targets use future observations in the stop-gradient target
        branch only. The context branch is causal. Joint outcome labels must be
        derived from declared agent-visible observation/state proxies unless a
        separate privileged-state experiment is explicitly registered.
        """
        batch_size, time_steps = self._validate_inputs(
            modalities, valid_masks, quality_features, time_features
        )
        if executed_actions.shape != (batch_size, time_steps - 1, self.config.effective_executed_action_dim):
            raise ValueError("executed_actions must have shape [B,T-1,A]")
        if past_actions.shape != (batch_size, time_steps, self.config.effective_executed_action_dim):
            raise ValueError("past_actions must have shape [B,T,A]")
        if (observation_class_labels is None) != (successor_state_class_labels is None):
            raise ValueError("both joint label tensors must be supplied together")
        if observation_class_labels is not None:
            expected = (batch_size, time_steps - 1, self.config.max_horizons)
            if observation_class_labels.shape != expected or successor_state_class_labels.shape != expected:
                raise ValueError(f"joint labels must have shape {expected}")
            if torch.any(observation_class_labels < 0) or torch.any(observation_class_labels >= self.config.observation_classes):
                raise ValueError("observation class label outside configured range")
            if torch.any(successor_state_class_labels < 0) or torch.any(successor_state_class_labels >= self.config.successor_state_classes):
                raise ValueError("successor-state class label outside configured range")

        for name, weight in (
            ("latent_weight", latent_weight),
            ("joint_weight", joint_weight),
            ("uncertainty_weight", uncertainty_weight),
        ):
            if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not torch.isfinite(torch.tensor(float(weight))) or weight < 0:
                raise ValueError(f"{name} must be finite and non-negative")

        context_states, _ = self.encode_context(
            modalities, valid_masks, quality_features, time_features, past_actions
        )
        target_encoder_inputs = dict(modalities)
        latent_losses, joint_losses, scale_losses = [], [], []
        valid_target_count = 0
        max_h = min(self.config.max_horizons, time_steps - 1)
        for t in range(time_steps - max_h):
            context = context_states[:, t]
            for h in range(1, max_h + 1):
                action_prefix = executed_actions[:, t:t+h]
                forecast = self._predict_one(context, action_prefix, h - 1, action_kind="executed")
                target_modalities = {
                    name: tensor[:, t+h:t+h+1]
                    for name, tensor in target_encoder_inputs.items()
                }
                target_masks = {
                    name: tensor[:, t+h:t+h+1]
                    for name, tensor in valid_masks.items()
                }
                target_quality = {
                    name: tensor[:, t+h:t+h+1]
                    for name, tensor in quality_features.items()
                }
                target_time = {
                    name: tensor[:, t+h:t+h+1]
                    for name, tensor in time_features.items()
                }
                with torch.no_grad():
                    target_latent_sequence, target_observed = self.fuse_modalities(
                        target_modalities, target_masks, target_quality,
                        target_time, target=True,
                    )
                target_latent = target_latent_sequence[:, 0]
                valid_target = target_observed[:, 0].to(dtype=forecast.predicted_latent.dtype)
                batch_valid_count = int(valid_target.sum().item())
                if batch_valid_count == 0:
                    continue
                valid_target_count += batch_valid_count
                mask_denominator = valid_target.sum().clamp_min(1.0)

                residual = forecast.predicted_latent - target_latent
                per_sample_latent = F.smooth_l1_loss(
                    forecast.predicted_latent, target_latent, reduction="none"
                ).mean(dim=-1)
                latent_losses.append((per_sample_latent * valid_target).sum() / mask_denominator)

                # The scale head is interpreted as a per-latent standard
                # deviation and is trained with a diagonal Gaussian NLL.
                # Calibration of this distribution remains a held-out task.
                scale = forecast.latent_scale.clamp_min(1e-4)
                per_dimension_nll = 0.5 * (
                    residual.square() / scale.square()
                    + 2.0 * torch.log(scale)
                    + math.log(2.0 * math.pi)
                )
                per_sample_nll = per_dimension_nll.mean(dim=-1)
                scale_losses.append((per_sample_nll * valid_target).sum() / mask_denominator)

                if observation_class_labels is not None:
                    obs_label = observation_class_labels[:, t, h-1].long()
                    state_label = successor_state_class_labels[:, t, h-1].long()
                    joint_label = obs_label * self.config.successor_state_classes + state_label
                    logits = forecast.joint_logits.flatten(start_dim=1)
                    per_sample_joint = F.cross_entropy(logits, joint_label, reduction="none")
                    joint_losses.append((per_sample_joint * valid_target).sum() / mask_denominator)
        if not latent_losses or valid_target_count == 0:
            raise ValueError("no valid future target observations for configured prediction horizons")
        latent_loss = torch.stack(latent_losses).mean()
        joint_loss = torch.stack(joint_losses).mean() if joint_losses else latent_loss.new_zeros(())
        scale_nll = torch.stack(scale_losses).mean()
        total = (
            latent_weight * latent_loss
            + joint_weight * joint_loss
            + uncertainty_weight * scale_nll
        )
        return WSMTrainingOutput(
            total, latent_loss, joint_loss, len(latent_losses),
            scale_nll, valid_target_count
        )

    @torch.no_grad()
    def update_target_encoders(self) -> None:
        """EMA-update the complete target representation/fusion stack."""
        tau = self.config.ema_tau
        module_pairs = []
        for modality in self.modalities:
            module_pairs.extend((
                (self.target_encoders[modality], self.context_encoders[modality]),
                (self.target_quality_encoders[modality], self.quality_encoders[modality]),
                (self.target_time_encoders[modality], self.time_encoders[modality]),
                (self.target_attention_scores[modality], self.attention_scores[modality]),
            ))
        with torch.no_grad():
            for target_module, online_module in module_pairs:
                for target_parameter, online_parameter in zip(
                    target_module.parameters(), online_module.parameters()
                ):
                    target_parameter.mul_(1.0 - tau).add_(online_parameter, alpha=tau)
                for parameter in target_module.parameters():
                    parameter.requires_grad_(False)
            self.target_fusion_query.mul_(1.0 - tau).add_(self.fusion_query, alpha=tau)
            self.target_missing_observation.mul_(1.0 - tau).add_(
                self.missing_observation, alpha=tau
            )


__all__ = ["RTJEPAWSMConfig", "WSMForecast", "WSMTrainingOutput", "RTJEPAWSM"]
