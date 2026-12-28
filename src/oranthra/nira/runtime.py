"""Persistent local NIRA window inference for the ORANTHRA compute puck.

The service keeps one modality-specific model resident and validates each
window's acquisition contract before inference. It emits uncalibrated,
non-authoritative signal-decoding assessments only; it never creates
IntentEvidence with COMMAND/ACTIVATION roles or an OS command request.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from enum import Enum
import math
import threading

try:
    import torch
except ImportError as exc:
    raise ImportError(
        "NIRA inference requires the optional PyTorch dependency"
    ) from exc

from .model import NIRAWindowModel


class NIRAResultStatus(str, Enum):
    SHADOW_ASSESSMENT = "shadow_assessment"
    REJECTED = "rejected"


@dataclass(frozen=True)
class NIRAWindowInput:
    window_id: str
    session_id: str
    candidate_id: str
    source_id: str
    stream_id: str
    source_clock_domain: str
    source_clock_epoch: str
    clock_mapping_ref: str
    sequence: int
    event_time_ns: int
    timestamp_uncertainty_ns: int
    expires_at_ns: int
    modality: str
    channel_names: tuple[str, ...]
    sampling_rate_hz: float
    preprocessing_ref: str
    calibration_ref: str
    provenance_ref: str
    quality_state: str
    quality_feature_names: tuple[str, ...]
    signal: torch.Tensor
    channel_mask: tuple[bool, ...]
    sample_mask: tuple[bool, ...]
    quality: tuple[float, ...]

    def __post_init__(self) -> None:
        for name in (
            "window_id", "session_id", "candidate_id", "source_id", "stream_id",
            "source_clock_domain", "source_clock_epoch", "clock_mapping_ref",
            "modality", "preprocessing_ref", "calibration_ref", "provenance_ref",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        for name in (
            "sequence", "event_time_ns", "timestamp_uncertainty_ns", "expires_at_ns"
        ):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.expires_at_ns <= self.event_time_ns + self.timestamp_uncertainty_ns:
            raise ValueError("expires_at_ns must exceed the event-time uncertainty interval")
        if isinstance(self.sampling_rate_hz, bool) or not isinstance(self.sampling_rate_hz, (int, float)):
            raise ValueError("sampling_rate_hz must be numeric")
        if not math.isfinite(float(self.sampling_rate_hz)) or self.sampling_rate_hz <= 0:
            raise ValueError("sampling_rate_hz must be positive and finite")
        if self.modality not in {"eeg", "semg"}:
            raise ValueError("modality must be eeg or semg")
        if not isinstance(self.channel_names, tuple) or not self.channel_names:
            raise ValueError("channel_names must be a non-empty ordered tuple")
        if any(not isinstance(name, str) or not name.strip() for name in self.channel_names):
            raise ValueError("channel_names must contain non-empty strings")
        if len(set(self.channel_names)) != len(self.channel_names):
            raise ValueError("channel_names must be unique")
        if not isinstance(self.channel_mask, tuple) or len(self.channel_mask) != len(self.channel_names):
            raise ValueError("channel_mask must match channel_names")
        if any(not isinstance(flag, bool) for flag in self.channel_mask):
            raise ValueError("channel_mask must contain booleans")
        if not isinstance(self.sample_mask, tuple) or not self.sample_mask:
            raise ValueError("sample_mask must be a non-empty tuple")
        if any(not isinstance(flag, bool) for flag in self.sample_mask):
            raise ValueError("sample_mask must contain booleans")
        if (
            not isinstance(self.quality_feature_names, tuple)
            or len(self.quality_feature_names) != 4
            or any(not isinstance(name, str) or not name.strip() for name in self.quality_feature_names)
            or len(set(self.quality_feature_names)) != 4
        ):
            raise ValueError("quality_feature_names must contain four unique ordered names")
        if not isinstance(self.quality, tuple) or len(self.quality) != 4:
            raise ValueError("quality must contain four normalized acquisition metrics")
        if any(
            isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(float(value)) or not 0.0 <= float(value) <= 1.0
            for value in self.quality
        ):
            raise ValueError("quality values must be finite numbers in [0,1]")
        if self.quality_state not in {"valid", "degraded", "invalid", "unknown"}:
            raise ValueError("unsupported quality_state")
        if not isinstance(self.signal, torch.Tensor) or self.signal.ndim not in {2, 3}:
            raise ValueError("signal must be a Torch tensor shaped [C,T] or [1,C,T]")
        if self.signal.ndim == 3 and self.signal.shape[0] != 1:
            raise ValueError("one input window must contain exactly one batch item")
        if self.signal.dtype == torch.bool or self.signal.is_complex():
            raise ValueError("signal must use a real numeric tensor dtype")
        expected_channels = self.signal.shape[-2]
        expected_samples = self.signal.shape[-1]
        if expected_channels != len(self.channel_names):
            raise ValueError("signal channel dimension differs from channel_names")
        if expected_samples != len(self.sample_mask):
            raise ValueError("signal time dimension differs from sample_mask")


@dataclass(frozen=True)
class NIRAWindowAssessment:
    assessment_id: str
    window_id: str
    session_id: str
    candidate_id: str
    model_id: str
    model_version: str
    checkpoint_sha256: str
    modality: str
    stream_id: str
    source_id: str
    sequence: int
    observed_class_ids: tuple[int, ...]
    interaction_evidence_eligible: bool
    embedding: tuple[float, ...]
    quality_feature_names: tuple[str, ...]
    quality_features: tuple[float, ...]
    timestamp_uncertainty_ns: int
    quality_state: str
    provenance_ref: str
    class_scores_uncalibrated: tuple[float, ...]
    abstain_score_uncalibrated: float
    top_class_label: str
    evidence_refs: tuple[str, ...]
    source_clock_domain: str
    source_clock_epoch: str
    clock_mapping_ref: str
    calibration_ref: str
    preprocessing_ref: str
    event_time_ns: int
    created_at_ns: int
    expires_at_ns: int
    calibration_status: str = "uncalibrated"
    decision_status: str = "shadow_only"
    authority: str = "none"


@dataclass(frozen=True)
class NIRAProcessResult:
    status: NIRAResultStatus
    reason: str
    assessment: NIRAWindowAssessment | None = None

    def __post_init__(self) -> None:
        if self.status is NIRAResultStatus.SHADOW_ASSESSMENT and self.assessment is None:
            raise ValueError("shadow assessment result requires an assessment")
        if self.status is NIRAResultStatus.REJECTED and self.assessment is not None:
            raise ValueError("rejected result cannot contain an assessment")


@dataclass
class NIRAInferenceSession:
    session_id: str
    calibration_ref: str
    preprocessing_ref: str
    started_at_ns: int
    last_event_time_ns: int = -1
    last_sequence_by_stream: dict[tuple[str, str], int] = field(default_factory=dict)
    recent_window_ids: OrderedDict[str, None] = field(default_factory=OrderedDict)
    assessment_sequence: int = 0
    lock: threading.RLock = field(default_factory=threading.RLock, repr=False)


class NIRAInferenceService:
    """Compute-puck resident inference service for a single NIRA modality/model.

    Raw signal arrays are accepted only in-process from the protected acquisition
    store. They are not serialized into assessments or copied to OS audit logs.
    The service's model must be calibrated separately before any downstream
    component can interpret scores as semantic confidence.
    """

    def __init__(
        self,
        *,
        model: NIRAWindowModel,
        model_id: str,
        model_version: str,
        checkpoint_sha256: str,
        device: str = "cpu",
        max_window_age_ns: int = 500_000_000,
        max_clock_uncertainty_ns: int = 5_000_000,
        sampling_rate_tolerance_hz: float = 1e-6,
        max_recent_window_ids: int = 8192,
    ) -> None:
        if not isinstance(model, NIRAWindowModel):
            raise ValueError("model must be a NIRAWindowModel")
        if model.config.quality_dim != 4:
            raise ValueError("resident NIRA v0.1 window contract requires quality_dim=4")
        if not model_id.strip() or not model_version.strip():
            raise ValueError("model identity is required")
        if len(checkpoint_sha256) != 64 or any(
            character not in "0123456789abcdef" for character in checkpoint_sha256
        ):
            raise ValueError("checkpoint_sha256 must be lowercase SHA-256")
        for name, value in (
            ("max_window_age_ns", max_window_age_ns),
            ("max_clock_uncertainty_ns", max_clock_uncertainty_ns),
            ("max_recent_window_ids", max_recent_window_ids),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if (
            isinstance(sampling_rate_tolerance_hz, bool)
            or not isinstance(sampling_rate_tolerance_hz, (int, float))
            or not math.isfinite(float(sampling_rate_tolerance_hz))
            or sampling_rate_tolerance_hz < 0
        ):
            raise ValueError("sampling_rate_tolerance_hz must be finite and non-negative")

        self.model = model.to(device)
        self.model.eval()
        self.device = torch.device(device)
        self.model_id = model_id
        self.model_version = model_version
        self.checkpoint_sha256 = checkpoint_sha256
        self.max_window_age_ns = max_window_age_ns
        self.max_clock_uncertainty_ns = max_clock_uncertainty_ns
        self.sampling_rate_tolerance_hz = float(sampling_rate_tolerance_hz)
        self.max_recent_window_ids = max_recent_window_ids
        self._sessions: dict[str, NIRAInferenceSession] = {}
        self._lock = threading.RLock()

        self.accepted_count = 0
        self.expired_count = 0
        self.stale_count = 0
        self.duplicate_count = 0
        self.contract_rejection_count = 0
        self.invalid_window_count = 0

    def create_session(
        self,
        session_id: str,
        *,
        calibration_ref: str,
        started_at_ns: int,
    ) -> NIRAInferenceSession:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        if not isinstance(calibration_ref, str) or not calibration_ref.strip():
            raise ValueError("calibration_ref is required")
        if isinstance(started_at_ns, bool) or not isinstance(started_at_ns, int) or started_at_ns < 0:
            raise ValueError("started_at_ns must be non-negative")
        with self._lock:
            if session_id in self._sessions:
                raise ValueError("NIRA session already exists")
            session = NIRAInferenceSession(
                session_id=session_id,
                calibration_ref=calibration_ref,
                preprocessing_ref=self.model.config.preprocessing_ref,
                started_at_ns=started_at_ns,
            )
            self._sessions[session_id] = session
            return session

    def process_window(
        self,
        window: NIRAWindowInput,
        *,
        now_ns: int,
    ) -> NIRAProcessResult:
        if not isinstance(window, NIRAWindowInput):
            raise ValueError("window must be NIRAWindowInput")
        if isinstance(now_ns, bool) or not isinstance(now_ns, int) or now_ns < 0:
            raise ValueError("now_ns must be non-negative")
        with self._lock:
            session = self._sessions.get(window.session_id)
        if session is None:
            raise KeyError(f"unknown NIRA session: {window.session_id}")

        if window.modality != self.model.config.modality:
            self.contract_rejection_count += 1
            return NIRAProcessResult(NIRAResultStatus.REJECTED, "modality_mismatch")
        if tuple(window.quality_feature_names) != tuple(self.model.config.quality_feature_names):
            self.contract_rejection_count += 1
            return NIRAProcessResult(
                NIRAResultStatus.REJECTED, "quality_feature_schema_mismatch"
            )
        if tuple(window.channel_names) != tuple(self.model.config.channel_names):
            self.contract_rejection_count += 1
            return NIRAProcessResult(NIRAResultStatus.REJECTED, "ordered_channel_map_mismatch")
        if abs(float(window.sampling_rate_hz) - self.model.config.sampling_rate_hz) > self.sampling_rate_tolerance_hz:
            self.contract_rejection_count += 1
            return NIRAProcessResult(NIRAResultStatus.REJECTED, "sampling_rate_mismatch")
        if window.preprocessing_ref != self.model.config.preprocessing_ref:
            self.contract_rejection_count += 1
            return NIRAProcessResult(NIRAResultStatus.REJECTED, "preprocessing_revision_mismatch")
        if window.timestamp_uncertainty_ns > self.max_clock_uncertainty_ns:
            self.contract_rejection_count += 1
            return NIRAProcessResult(NIRAResultStatus.REJECTED, "clock_uncertainty_exceeded")

        with session.lock:
            if window.calibration_ref != session.calibration_ref:
                self.contract_rejection_count += 1
                return NIRAProcessResult(NIRAResultStatus.REJECTED, "calibration_reference_mismatch")
            if window.window_id in session.recent_window_ids:
                self.duplicate_count += 1
                return NIRAProcessResult(NIRAResultStatus.REJECTED, "duplicate_window")
            if window.expires_at_ns <= now_ns:
                self.expired_count += 1
                return NIRAProcessResult(NIRAResultStatus.REJECTED, "window_expired")
            interval_start_ns = max(
                0, window.event_time_ns - window.timestamp_uncertainty_ns
            )
            interval_end_ns = (
                window.event_time_ns + window.timestamp_uncertainty_ns
            )
            if interval_end_ns > now_ns:
                return NIRAProcessResult(
                    NIRAResultStatus.REJECTED, "event_time_interval_not_final"
                )
            if interval_start_ns < session.started_at_ns:
                self.stale_count += 1
                return NIRAProcessResult(
                    NIRAResultStatus.REJECTED, "window_predates_session"
                )
            if now_ns - interval_start_ns > self.max_window_age_ns:
                self.stale_count += 1
                return NIRAProcessResult(NIRAResultStatus.REJECTED, "window_exceeds_maximum_age")
            if window.event_time_ns < session.last_event_time_ns:
                self.stale_count += 1
                return NIRAProcessResult(NIRAResultStatus.REJECTED, "late_window")
            stream_key = (window.stream_id, window.source_clock_epoch)
            previous_sequence = session.last_sequence_by_stream.get(stream_key, -1)
            if window.sequence <= previous_sequence:
                self.stale_count += 1
                return NIRAProcessResult(NIRAResultStatus.REJECTED, "sequence_not_monotonic")
            if window.quality_state == "invalid" or not any(window.channel_mask) or not any(window.sample_mask):
                self.invalid_window_count += 1
                return NIRAProcessResult(NIRAResultStatus.REJECTED, "invalid_or_empty_window")

            signal = window.signal
            if signal.ndim == 2:
                signal = signal.unsqueeze(0)
            if not torch.isfinite(signal).all():
                self.invalid_window_count += 1
                return NIRAProcessResult(NIRAResultStatus.REJECTED, "non_finite_signal")
            signal = signal.to(device=self.device, dtype=torch.float32)
            if not torch.isfinite(signal).all():
                self.invalid_window_count += 1
                return NIRAProcessResult(NIRAResultStatus.REJECTED, "signal_not_representable_as_float32")
            channel_mask = torch.tensor(
                [window.channel_mask], dtype=torch.bool, device=self.device
            )
            sample_mask = torch.tensor(
                [window.sample_mask], dtype=torch.bool, device=self.device
            )
            quality = torch.tensor(
                [window.quality], dtype=torch.float32, device=self.device
            )
            with torch.inference_mode():
                output = self.model(
                    signal=signal,
                    channel_mask=channel_mask,
                    sample_mask=sample_mask,
                    quality=quality,
                )
            if not bool(output.valid_window[0].item()):
                self.invalid_window_count += 1
                return NIRAProcessResult(NIRAResultStatus.REJECTED, "model_rejected_window")

            class_scores = torch.softmax(output.class_logits[0], dim=-1).cpu().tolist()
            abstain_score = float(torch.sigmoid(output.abstain_logits[0]).cpu())
            session.assessment_sequence += 1
            assessment = NIRAWindowAssessment(
                assessment_id=f"nira:{window.session_id}:{session.assessment_sequence}",
                window_id=window.window_id,
                session_id=window.session_id,
                candidate_id=window.candidate_id,
                model_id=self.model_id,
                model_version=self.model_version,
                checkpoint_sha256=self.checkpoint_sha256,
                modality=window.modality,
                stream_id=window.stream_id,
                source_id=window.source_id,
                sequence=window.sequence,
                observed_class_ids=tuple(self.model.config.observed_class_ids),
                interaction_evidence_eligible=self.model.config.interaction_evidence_eligible,
                embedding=tuple(float(x) for x in output.embedding[0].cpu().tolist()),
                quality_feature_names=(
                    *self.model.config.quality_feature_names,
                    "timestamp_uncertainty_seconds",
                ),
                quality_features=tuple(float(x) for x in (
                    *window.quality,
                    window.timestamp_uncertainty_ns / 1_000_000_000.0,
                )),
                timestamp_uncertainty_ns=window.timestamp_uncertainty_ns,
                quality_state=window.quality_state,
                provenance_ref=window.provenance_ref,
                class_scores_uncalibrated=tuple(float(x) for x in class_scores),
                abstain_score_uncalibrated=abstain_score,
                top_class_label=self.model.config.class_names[
                    int(torch.argmax(output.class_logits[0]).item())
                ],
                evidence_refs=tuple(dict.fromkeys((
                    window.window_id,
                    window.provenance_ref,
                    window.calibration_ref,
                    window.clock_mapping_ref,
                ))),
                source_clock_domain=window.source_clock_domain,
                source_clock_epoch=window.source_clock_epoch,
                clock_mapping_ref=window.clock_mapping_ref,
                calibration_ref=window.calibration_ref,
                preprocessing_ref=window.preprocessing_ref,
                event_time_ns=window.event_time_ns,
                created_at_ns=now_ns,
                expires_at_ns=window.expires_at_ns,
            )
            session.last_event_time_ns = window.event_time_ns
            session.last_sequence_by_stream[stream_key] = window.sequence
            session.recent_window_ids[window.window_id] = None
            session.recent_window_ids.move_to_end(window.window_id)
            if len(session.recent_window_ids) > self.max_recent_window_ids:
                session.recent_window_ids.popitem(last=False)
            self.accepted_count += 1
            return NIRAProcessResult(
                NIRAResultStatus.SHADOW_ASSESSMENT,
                "uncalibrated non-authoritative NIRA signal assessment",
                assessment,
            )

    def close_session(self, session_id: str) -> None:
        """Remove a resident NIRA session and its replay window IDs."""
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"unknown NIRA session: {session_id}")
        with session.lock:
            with self._lock:
                if self._sessions.get(session_id) is not session:
                    raise RuntimeError("NIRA session changed during close")
                del self._sessions[session_id]

    def reset_session(
        self,
        session_id: str,
        *,
        calibration_ref: str,
        now_ns: int,
    ) -> None:
        if not isinstance(calibration_ref, str) or not calibration_ref.strip():
            raise ValueError("calibration_ref is required")
        if isinstance(now_ns, bool) or not isinstance(now_ns, int) or now_ns < 0:
            raise ValueError("now_ns must be non-negative")
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"unknown NIRA session: {session_id}")
        with session.lock:
            session.calibration_ref = calibration_ref
            session.preprocessing_ref = self.model.config.preprocessing_ref
            session.started_at_ns = now_ns
            session.last_event_time_ns = -1
            session.last_sequence_by_stream.clear()
            session.recent_window_ids.clear()
            session.assessment_sequence = 0


__all__ = [
    "NIRAResultStatus",
    "NIRAWindowInput",
    "NIRAWindowAssessment",
    "NIRAProcessResult",
    "NIRAInferenceSession",
    "NIRAInferenceService",
]
