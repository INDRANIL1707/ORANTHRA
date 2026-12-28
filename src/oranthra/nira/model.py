"""Causal windowed NIRA encoder for EEG or somatic signal windows.

This is a task-specific research baseline over preprocessed, provenance-bearing
signal windows. It is not unrestricted thought decoding, a clinical device,
or an OS authorization component.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

try:
    import torch
    from torch import nn
    import torch.nn.functional as F
except ImportError as exc:
    raise ImportError(
        "NIRA Torch backend requires PyTorch; install the optional model dependencies"
    ) from exc


@dataclass(frozen=True)
class NIRAConfig:
    modality: str
    channel_names: tuple[str, ...]
    sampling_rate_hz: float
    bandpass_hz: tuple[float, float]
    preprocessing_ref: str
    class_names: tuple[str, ...]
    observed_class_ids: tuple[int, ...] = ()
    interaction_evidence_eligible: bool = False
    quality_dim: int = 4
    quality_feature_names: tuple[str, ...] = ()
    hidden_dim: int = 96
    kernel_size: int = 9
    dilations: tuple[int, ...] = (1, 2, 4, 8)
    dropout: float = 0.1

    def __post_init__(self) -> None:
        if self.modality not in {"eeg", "semg"}:
            raise ValueError("modality must be eeg or semg; train these tracks independently")
        names = tuple(self.channel_names)
        classes = tuple(self.class_names)
        band = tuple(self.bandpass_hz)
        dilations = tuple(self.dilations)
        quality_names = tuple(self.quality_feature_names)
        if not quality_names:
            quality_names = tuple(
                f"quality_{index}" for index in range(self.quality_dim)
            )
        observed_classes = tuple(self.observed_class_ids)
        if not observed_classes:
            observed_classes = tuple(range(len(classes)))
        if not isinstance(self.interaction_evidence_eligible, bool):
            raise ValueError("interaction_evidence_eligible must be boolean")
        if (
            not observed_classes
            or any(
                isinstance(value, bool) or not isinstance(value, int)
                or value < 0 or value >= len(classes)
                for value in observed_classes
            )
            or len(set(observed_classes)) != len(observed_classes)
        ):
            raise ValueError("observed_class_ids must be unique valid class indices")
        if self.interaction_evidence_eligible and 0 not in observed_classes:
            raise ValueError(
                "interaction-eligible NIRA models must observe NO_CONTROL class index 0"
            )
        if not names or any(not isinstance(x, str) or not x.strip() for x in names):
            raise ValueError("channel_names must contain non-empty names")
        if len(set(names)) != len(names):
            raise ValueError("channel_names must be unique and ordered")
        if len(classes) < 2 or classes[0] != "NO_CONTROL":
            raise ValueError("class_names[0] must be NO_CONTROL and at least one task class is required")
        if len(set(classes)) != len(classes):
            raise ValueError("class_names must be unique")
        if isinstance(self.sampling_rate_hz, bool) or not isinstance(self.sampling_rate_hz, (int, float)) or self.sampling_rate_hz <= 0:
            raise ValueError("sampling_rate_hz must be positive")
        if len(band) != 2 or any(
            isinstance(x, bool) or not isinstance(x, (int, float)) for x in band
        ):
            raise ValueError("bandpass_hz must contain numeric lower and upper frequencies")
        if not 0 < float(band[0]) < float(band[1]) < float(self.sampling_rate_hz) / 2:
            raise ValueError("bandpass must be positive, ordered and below Nyquist")
        if not isinstance(self.preprocessing_ref, str) or not self.preprocessing_ref.strip():
            raise ValueError("preprocessing_ref must identify the preprocessing pipeline")
        if (
            len(quality_names) != self.quality_dim
            or any(not isinstance(value, str) or not value.strip() for value in quality_names)
            or len(set(quality_names)) != len(quality_names)
        ):
            raise ValueError("quality_feature_names must be unique non-empty names matching quality_dim")
        for name in ("quality_dim", "hidden_dim", "kernel_size"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if self.kernel_size < 3 or self.kernel_size % 2 == 0:
            raise ValueError("kernel_size must be odd and at least three")
        if not dilations or any(isinstance(x, bool) or not isinstance(x, int) or x < 1 for x in dilations):
            raise ValueError("dilations must be positive integers")
        if not 0 <= self.dropout < 1:
            raise ValueError("dropout must be in [0,1)")
        object.__setattr__(self, "channel_names", names)
        object.__setattr__(self, "class_names", classes)
        object.__setattr__(self, "bandpass_hz", (float(band[0]), float(band[1])))
        object.__setattr__(self, "dilations", dilations)
        object.__setattr__(self, "quality_feature_names", quality_names)
        object.__setattr__(self, "observed_class_ids", tuple(sorted(observed_classes)))

    @property
    def channel_count(self) -> int:
        return len(self.channel_names)

    @property
    def class_count(self) -> int:
        return len(self.class_names)


class CausalResidualBlock(nn.Module):
    """Depthwise temporal convolution with left-only padding."""

    def __init__(self, channels: int, *, kernel_size: int, dilation: int, dropout: float) -> None:
        super().__init__()
        self.left_padding = dilation * (kernel_size - 1)
        self.depthwise = nn.Conv1d(
            channels, channels, kernel_size=kernel_size, dilation=dilation,
            groups=channels, bias=False,
        )
        self.norm = nn.LayerNorm(channels)
        self.pointwise = nn.Conv1d(channels, channels, kernel_size=1)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        y = self.depthwise(F.pad(x, (self.left_padding, 0)))
        y = self.norm(y.transpose(1, 2)).transpose(1, 2)
        y = F.gelu(y)
        y = self.dropout(y)
        y = self.pointwise(y)
        y = F.gelu(x + y)
        return y


@dataclass
class NIRAOutput:
    class_logits: torch.Tensor
    observed_class_mask: torch.Tensor
    abstain_logits: torch.Tensor
    embedding: torch.Tensor
    valid_window: torch.Tensor
    temporal_features: torch.Tensor


class NIRAWindowModel(nn.Module):
    """Task-conditioned EEG or sEMG window encoder.

    Input signal shape is [B,C,T]. The acquisition adapter must supply the
    exact ordered channel map declared by NIRAConfig. A missing channel is
    masked; a missing numeric zero is never treated as evidence of a valid
    measurement. The completed window is decoded after its capture interval.
    """

    def __init__(self, config: NIRAConfig) -> None:
        super().__init__()
        self.config = config
        hidden = config.hidden_dim
        self.signal_projection = nn.Conv1d(config.channel_count, hidden, kernel_size=1)
        self.channel_mask_projection = nn.Linear(config.channel_count, hidden)
        self.sample_mask_projection = nn.Conv1d(1, hidden, kernel_size=1)
        self.quality_projection = nn.Sequential(
            nn.Linear(config.quality_dim, hidden),
            nn.Tanh(),
        )
        self.blocks = nn.ModuleList([
            CausalResidualBlock(
                hidden,
                kernel_size=config.kernel_size,
                dilation=dilation,
                dropout=config.dropout,
            )
            for dilation in config.dilations
        ])
        self.attention = nn.Linear(hidden, 1)
        self.embedding_norm = nn.LayerNorm(hidden)
        self.class_head = nn.Linear(hidden, config.class_count)
        self.abstain_head = nn.Linear(hidden, 1)
        observed_mask = torch.zeros(config.class_count, dtype=torch.bool)
        observed_mask[list(config.observed_class_ids)] = True
        self.register_buffer("observed_class_mask", observed_mask)

    def encode_temporal(
        self,
        signal: torch.Tensor,
        channel_mask: torch.Tensor,
        sample_mask: torch.Tensor,
        quality: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        if signal.ndim != 3:
            raise ValueError("signal must have shape [B,C,T]")
        batch, channels, steps = signal.shape
        if channels != self.config.channel_count or steps < 1:
            raise ValueError("signal channel count or time dimension is invalid")
        if channel_mask.shape != (batch, channels) or channel_mask.dtype != torch.bool:
            raise ValueError("channel_mask must be bool [B,C]")
        if sample_mask.shape != (batch, steps) or sample_mask.dtype != torch.bool:
            raise ValueError("sample_mask must be bool [B,T]")
        if quality.shape != (batch, self.config.quality_dim):
            raise ValueError("quality must have shape [B,Q]")
        if not torch.isfinite(signal).all() or not torch.isfinite(quality).all():
            raise ValueError("signal and quality must contain finite values")

        valid_window = channel_mask.any(dim=1) & sample_mask.any(dim=1)
        effective_mask = channel_mask.unsqueeze(-1) & sample_mask.unsqueeze(1)
        masked_signal = signal * effective_mask.to(dtype=signal.dtype)

        x = self.signal_projection(masked_signal)
        channel_context = self.channel_mask_projection(
            channel_mask.to(dtype=signal.dtype)
        ).unsqueeze(-1)
        quality_context = self.quality_projection(quality).unsqueeze(-1)
        temporal_mask = sample_mask.to(dtype=signal.dtype).unsqueeze(1)
        sample_context = self.sample_mask_projection(temporal_mask)
        # Keep the missingness embedding at invalid sample positions. The raw
        # value is zeroed, but the temporal model must still know that this
        # position was not measured rather than a physical zero-valued sample.
        x = x + channel_context + quality_context + sample_context

        for block in self.blocks:
            x = block(x)

        return x, valid_window

    def forward(
        self,
        signal: torch.Tensor,
        channel_mask: torch.Tensor,
        sample_mask: torch.Tensor,
        quality: torch.Tensor,
    ) -> NIRAOutput:
        temporal, valid_window = self.encode_temporal(
            signal, channel_mask, sample_mask, quality
        )
        tokens = temporal.transpose(1, 2)  # [B,T,H]
        scores = self.attention(tokens).squeeze(-1)
        scores = scores.masked_fill(~sample_mask, torch.finfo(scores.dtype).min)
        weights = torch.softmax(scores, dim=-1)
        weights = torch.where(
            valid_window.unsqueeze(-1), weights, torch.zeros_like(weights)
        )
        embedding = (weights.unsqueeze(-1) * tokens).sum(dim=1)
        embedding = self.embedding_norm(embedding)
        class_logits = self.class_head(embedding)
        class_logits = class_logits.masked_fill(
            ~self.observed_class_mask.unsqueeze(0),
            torch.finfo(class_logits.dtype).min,
        )
        abstain_logits = self.abstain_head(embedding).squeeze(-1)
        return NIRAOutput(
            class_logits=class_logits,
            observed_class_mask=self.observed_class_mask,
            abstain_logits=abstain_logits,
            embedding=embedding,
            valid_window=valid_window,
            temporal_features=temporal,
        )


def compute_nira_loss(
    output: NIRAOutput,
    class_labels: torch.Tensor,
    abstain_labels: torch.Tensor,
    *,
    class_weight: float = 1.0,
    abstain_weight: float = 0.5,
) -> dict[str, torch.Tensor]:
    """Masked task loss; -1 means unannotated, class 0 is NO_CONTROL."""
    expected = output.valid_window.shape
    if class_labels.shape != expected or abstain_labels.shape != expected:
        raise ValueError("class and abstain labels must have shape [B]")
    if torch.any(class_labels < -1) or torch.any(class_labels >= output.class_logits.shape[-1]):
        raise ValueError("class label outside configured vocabulary")
    if torch.any((abstain_labels < -1) | (abstain_labels > 1)):
        raise ValueError("abstain label must be -1, 0 or 1")
    active_class = output.valid_window & (class_labels >= 0)
    if torch.any(active_class):
        selected_labels = class_labels[active_class].long()
        if torch.any(~output.observed_class_mask[selected_labels]):
            raise ValueError("class label is outside the model's observed class support")
    active_abstain = output.valid_window & (abstain_labels >= 0)
    class_loss = (
        F.cross_entropy(output.class_logits[active_class], class_labels[active_class].long())
        if torch.any(active_class) else output.class_logits.sum() * 0.0
    )
    abstain_loss = (
        F.binary_cross_entropy_with_logits(
            output.abstain_logits[active_abstain],
            abstain_labels[active_abstain].to(dtype=output.abstain_logits.dtype),
        )
        if torch.any(active_abstain) else output.abstain_logits.sum() * 0.0
    )
    if class_weight < 0 or abstain_weight < 0:
        raise ValueError("loss weights must be non-negative")
    total = class_weight * class_loss + abstain_weight * abstain_loss
    return {"class": class_loss, "abstain": abstain_loss, "total": total}


__all__ = ["NIRAConfig", "NIRAOutput", "NIRAWindowModel", "compute_nira_loss"]
