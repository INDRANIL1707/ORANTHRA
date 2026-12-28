"""Causal event-sequence baseline for ORANTHRA IIPE.

Inputs are adapter-produced feature events. This is not a raw EEG/EMG encoder,
an OS authority component, or a claim of trained interaction intelligence.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

try:
    import torch
    from torch import nn
    import torch.nn.functional as F
except ImportError as exc:
    raise ImportError(
        "IIPE training model requires PyTorch; install the optional model dependencies"
    ) from exc


@dataclass(frozen=True)
class IIPEConfig:
    feature_dim: int
    source_count: int
    event_type_count: int
    role_count: int
    intent_count: int
    target_count: int
    state_count: int
    quality_dim: int = 5
    time_dim: int = 3
    hidden_dim: int = 128
    dropout: float = 0.1

    def __post_init__(self) -> None:
        for name in (
            "feature_dim", "source_count", "event_type_count", "role_count",
            "intent_count", "target_count", "state_count", "quality_dim",
            "time_dim", "hidden_dim",
        ):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if self.intent_count < 2 or self.target_count < 2 or self.state_count < 2:
            raise ValueError("intent, target and state vocabularies need reserved null classes")
        if not 0.0 <= self.dropout < 1.0:
            raise ValueError("dropout must lie in [0,1)")


@dataclass
class IIPEOutput:
    intent_logits: torch.Tensor
    target_logits: torch.Tensor
    state_logits: torch.Tensor
    abstain_logits: torch.Tensor
    valid_mask: torch.Tensor
    final_state: torch.Tensor


class IIPEStreamModel(nn.Module):
    """Unidirectional recurrent event model with explicit one-event stepping.

    Tensor conventions:
      features       [B,T,F], float
      feature_mask   [B,T,F], boolean
      source_ids     [B,T], long
      event_type_ids [B,T], long
      role_ids       [B,T], long
      quality        [B,T,Q], float
      time_features  [B,T,K], float
      valid_mask     [B,T], bool

    Intent class zero is reserved for NO_INTENT. Target class zero is reserved
    for NO_TARGET. ABSTAIN is a separate binary head because uncertainty is not
    the same as the ground-truth absence of an operation.
    """

    def __init__(self, config: IIPEConfig) -> None:
        super().__init__()
        self.config = config
        width = config.hidden_dim
        self.feature_encoder = nn.Sequential(
            nn.Linear(config.feature_dim, width),
            nn.LayerNorm(width),
            nn.GELU(),
        )
        self.source_embedding = nn.Embedding(config.source_count, width)
        self.event_embedding = nn.Embedding(config.event_type_count, width)
        self.role_embedding = nn.Embedding(config.role_count, width)
        self.feature_mask_encoder = nn.Linear(config.feature_dim, width)
        self.quality_encoder = nn.Sequential(
            nn.Linear(config.quality_dim, width),
            nn.Tanh(),
        )
        self.time_encoder = nn.Sequential(
            nn.Linear(config.time_dim, width),
            nn.Tanh(),
        )
        self.fusion = nn.Sequential(
            nn.Linear(width * 7, width),
            nn.LayerNorm(width),
            nn.GELU(),
            nn.Dropout(config.dropout),
        )
        self.temporal_cell = nn.GRUCell(width, width)
        self.intent_head = nn.Linear(width, config.intent_count)
        self.target_head = nn.Linear(width, config.target_count)
        self.state_head = nn.Linear(width, config.state_count)
        self.abstain_head = nn.Linear(width, 1)

    def initial_state(self, batch_size: int, *, device: torch.device) -> torch.Tensor:
        if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
            raise ValueError("batch_size must be positive")
        return torch.zeros(batch_size, self.config.hidden_dim, device=device)

    def _validate(
        self,
        features: torch.Tensor,
        feature_mask: torch.Tensor,
        source_ids: torch.Tensor,
        event_type_ids: torch.Tensor,
        role_ids: torch.Tensor,
        quality: torch.Tensor,
        time_features: torch.Tensor,
        valid_mask: torch.Tensor,
    ) -> tuple[int, int]:
        if features.ndim != 3 or features.shape[-1] != self.config.feature_dim:
            raise ValueError("features must have shape [B,T,feature_dim]")
        batch, steps = features.shape[:2]
        if steps < 1:
            raise ValueError("event sequence must contain at least one time step")
        for name, value in (
            ("source_ids", source_ids),
            ("event_type_ids", event_type_ids),
            ("role_ids", role_ids),
        ):
            if value.shape != (batch, steps) or value.dtype != torch.long:
                raise ValueError(f"{name} must be long [B,T]")
        if feature_mask.shape != (batch, steps, self.config.feature_dim) or feature_mask.dtype != torch.bool:
            raise ValueError("feature_mask must be bool [B,T,F]")
        if quality.shape != (batch, steps, self.config.quality_dim):
            raise ValueError("quality has incorrect shape")
        if time_features.shape != (batch, steps, self.config.time_dim):
            raise ValueError("time_features has incorrect shape")
        if valid_mask.shape != (batch, steps) or valid_mask.dtype != torch.bool:
            raise ValueError("valid_mask must be bool [B,T]")
        for name, value in (
            ("features", features),
            ("quality", quality),
            ("time_features", time_features),
        ):
            if not torch.isfinite(value).all():
                raise ValueError(f"{name} must contain only finite values")
        if torch.any(source_ids < 0) or torch.any(source_ids >= self.config.source_count):
            raise ValueError("source_id outside configured vocabulary")
        if torch.any(event_type_ids < 0) or torch.any(event_type_ids >= self.config.event_type_count):
            raise ValueError("event_type_id outside configured vocabulary")
        if torch.any(role_ids < 0) or torch.any(role_ids >= self.config.role_count):
            raise ValueError("role_id outside configured vocabulary")
        return batch, steps

    def encode_event(
        self,
        features: torch.Tensor,
        feature_mask: torch.Tensor,
        source_ids: torch.Tensor,
        event_type_ids: torch.Tensor,
        role_ids: torch.Tensor,
        quality: torch.Tensor,
        time_features: torch.Tensor,
    ) -> torch.Tensor:
        masked_features = torch.where(
            feature_mask, features, torch.zeros_like(features)
        )
        pieces = (
            self.feature_encoder(masked_features),
            self.feature_mask_encoder(feature_mask.to(dtype=features.dtype)),
            self.source_embedding(source_ids),
            self.event_embedding(event_type_ids),
            self.role_embedding(role_ids),
            self.quality_encoder(quality),
            self.time_encoder(time_features),
        )
        # Seven independently named terms are intentionally concatenated. The
        # feature encoder remains source-adapter agnostic; source identity is explicit.
        return self.fusion(torch.cat(pieces, dim=-1))

    def _heads(self, state: torch.Tensor) -> dict[str, torch.Tensor]:
        return {
            "intent_logits": self.intent_head(state),
            "target_logits": self.target_head(state),
            "state_logits": self.state_head(state),
            "abstain_logits": self.abstain_head(state).squeeze(-1),
        }

    def forward_step(
        self,
        features: torch.Tensor,
        feature_mask: torch.Tensor,
        source_ids: torch.Tensor,
        event_type_ids: torch.Tensor,
        role_ids: torch.Tensor,
        quality: torch.Tensor,
        time_features: torch.Tensor,
        valid_mask: torch.Tensor,
        *,
        state: torch.Tensor | None = None,
    ) -> tuple[dict[str, torch.Tensor], torch.Tensor]:
        """Consume one event for each batch member and preserve state on invalid rows."""
        if features.ndim != 2:
            raise ValueError("step features must have shape [B,F]")
        batch = features.shape[0]
        if features.shape[1] != self.config.feature_dim:
            raise ValueError("step feature dimension mismatch")
        if feature_mask.shape != features.shape or feature_mask.dtype != torch.bool:
            raise ValueError("step feature_mask must be bool [B,F]")
        for name, value in (
            ("source_ids", source_ids),
            ("event_type_ids", event_type_ids),
            ("role_ids", role_ids),
        ):
            if value.shape != (batch,) or value.dtype != torch.long:
                raise ValueError(f"step {name} must be long [B]")
        if quality.shape != (batch, self.config.quality_dim):
            raise ValueError("step quality has incorrect shape")
        if time_features.shape != (batch, self.config.time_dim):
            raise ValueError("step time_features has incorrect shape")
        if valid_mask.shape != (batch,) or valid_mask.dtype != torch.bool:
            raise ValueError("step valid_mask must be bool [B]")
        if not torch.isfinite(features).all() or not torch.isfinite(quality).all() or not torch.isfinite(time_features).all():
            raise ValueError("step features, quality and time_features must be finite")
        if torch.any(source_ids < 0) or torch.any(source_ids >= self.config.source_count):
            raise ValueError("step source_id outside configured vocabulary")
        if torch.any(event_type_ids < 0) or torch.any(event_type_ids >= self.config.event_type_count):
            raise ValueError("step event_type_id outside configured vocabulary")
        if torch.any(role_ids < 0) or torch.any(role_ids >= self.config.role_count):
            raise ValueError("step role_id outside configured vocabulary")
        if state is None:
            state = self.initial_state(batch, device=features.device)
        if state.shape != (batch, self.config.hidden_dim):
            raise ValueError("state has incorrect shape")
        event = self.encode_event(
            features, feature_mask, source_ids, event_type_ids, role_ids, quality, time_features
        )
        proposed = self.temporal_cell(event, state)
        next_state = torch.where(valid_mask.unsqueeze(-1), proposed, state)
        return self._heads(next_state), next_state

    def forward(
        self,
        features: torch.Tensor,
        feature_mask: torch.Tensor,
        source_ids: torch.Tensor,
        event_type_ids: torch.Tensor,
        role_ids: torch.Tensor,
        quality: torch.Tensor,
        time_features: torch.Tensor,
        valid_mask: torch.Tensor,
        *,
        initial_state: torch.Tensor | None = None,
    ) -> IIPEOutput:
        batch, steps = self._validate(
            features, feature_mask, source_ids, event_type_ids, role_ids,
            quality, time_features, valid_mask,
        )
        state = (
            self.initial_state(batch, device=features.device)
            if initial_state is None else initial_state
        )
        if state.shape != (batch, self.config.hidden_dim):
            raise ValueError("initial_state has incorrect shape")

        outputs: dict[str, list[torch.Tensor]] = {
            "intent_logits": [],
            "target_logits": [],
            "state_logits": [],
            "abstain_logits": [],
        }
        for index in range(steps):
            head, state = self.forward_step(
                features[:, index],
                feature_mask[:, index],
                source_ids[:, index],
                event_type_ids[:, index],
                role_ids[:, index],
                quality[:, index],
                time_features[:, index],
                valid_mask[:, index],
                state=state,
            )
            for key in outputs:
                outputs[key].append(head[key])

        stacked = {key: torch.stack(value, dim=1) for key, value in outputs.items()}
        return IIPEOutput(
            intent_logits=stacked["intent_logits"],
            target_logits=stacked["target_logits"],
            state_logits=stacked["state_logits"],
            abstain_logits=stacked["abstain_logits"],
            valid_mask=valid_mask,
            final_state=state,
        )


def _masked_cross_entropy(
    logits: torch.Tensor,
    labels: torch.Tensor,
    valid_mask: torch.Tensor,
) -> torch.Tensor:
    active = valid_mask & (labels >= 0)
    if torch.any(active):
        return F.cross_entropy(logits[active], labels[active].long())
    return logits.sum() * 0.0


def _masked_binary_cross_entropy(
    logits: torch.Tensor,
    labels: torch.Tensor,
    valid_mask: torch.Tensor,
) -> torch.Tensor:
    active = valid_mask & (labels >= 0)
    if torch.any(active):
        return F.binary_cross_entropy_with_logits(
            logits[active], labels[active].to(dtype=logits.dtype)
        )
    return logits.sum() * 0.0


def compute_iipe_loss(
    output: IIPEOutput,
    labels: Mapping[str, torch.Tensor],
    *,
    intent_weight: float = 1.0,
    target_weight: float = 0.5,
    state_weight: float = 0.5,
    abstain_weight: float = 0.5,
) -> dict[str, torch.Tensor]:
    """Compute separately masked losses; label -1 means not annotated.

    Intent labels include NO_INTENT at class zero. Target label zero is
    NO_TARGET. Abstention labels are 0/1; -1 means no annotation. Missing labels
    do not become negative labels.
    """
    required = {"intent", "target", "state", "abstain"}
    if set(labels) != required:
        raise ValueError(f"labels must contain exactly {sorted(required)}")
    expected = output.valid_mask.shape
    for key, value in labels.items():
        if value.shape != expected:
            raise ValueError(f"{key} labels must have shape {expected}")
    if torch.any(labels["intent"] >= output.intent_logits.shape[-1]):
        raise ValueError("intent label outside configured vocabulary")
    if torch.any(labels["target"] >= output.target_logits.shape[-1]):
        raise ValueError("target label outside configured vocabulary")
    if torch.any(labels["state"] >= output.state_logits.shape[-1]):
        raise ValueError("state label outside configured vocabulary")
    if torch.any((labels["abstain"] < -1) | (labels["abstain"] > 1)):
        raise ValueError("abstain labels must be -1, 0 or 1")
    losses = {
        "intent": _masked_cross_entropy(
            output.intent_logits, labels["intent"], output.valid_mask
        ),
        "target": _masked_cross_entropy(
            output.target_logits, labels["target"], output.valid_mask
        ),
        "state": _masked_cross_entropy(
            output.state_logits, labels["state"], output.valid_mask
        ),
        "abstain": _masked_binary_cross_entropy(
            output.abstain_logits, labels["abstain"], output.valid_mask
        ),
    }
    weights = {
        "intent": intent_weight,
        "target": target_weight,
        "state": state_weight,
        "abstain": abstain_weight,
    }
    if any(value < 0 for value in weights.values()):
        raise ValueError("loss weights must be non-negative")
    losses["total"] = sum(weights[key] * losses[key] for key in weights)
    return losses


__all__ = ["IIPEConfig", "IIPEOutput", "IIPEStreamModel", "compute_iipe_loss"]
