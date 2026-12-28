"""Bounded, event-time-driven IIPE streaming inference service.

The service emits uncalibrated shadow assessments only. It has no OS action
adapter, permit authority, or provider side effects.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
import math
import threading
from typing import Mapping, Sequence

try:
    import torch
except ImportError as exc:
    raise ImportError(
        "IIPE streaming inference requires the optional PyTorch dependency"
    ) from exc

from .model import IIPEStreamModel


@dataclass(frozen=True)
class IIPEInputEvent:
    event_id: str
    session_id: str
    candidate_id: str
    stream_id: str
    sequence: int
    source_id: str
    event_type: str
    evidence_role: str
    event_time_ns: int
    source_clock_domain: str
    source_clock_epoch: str
    clock_mapping_ref: str
    timestamp_uncertainty_ns: int
    feature_schema_id: str
    features: tuple[float, ...]
    feature_mask: tuple[bool, ...]
    quality: tuple[float, ...]
    quality_state: str
    calibration_ref: str
    provenance_ref: str
    expires_at_ns: int
    quality_schema_id: str = "oranthra.quality.generic.v1"
    quality_feature_names: tuple[str, ...] = (
        "valid_fraction", "artifact_fraction", "snr_normalized", "freshness"
    )

    def __post_init__(self) -> None:
        required_text = (
            "event_id", "session_id", "candidate_id", "stream_id", "source_id", "event_type",
            "evidence_role", "source_clock_domain", "source_clock_epoch",
            "clock_mapping_ref", "feature_schema_id", "calibration_ref",
            "provenance_ref", "quality_schema_id",
        )
        for name in required_text:
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        for name in ("sequence", "event_time_ns", "timestamp_uncertainty_ns", "expires_at_ns"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.expires_at_ns <= self.event_time_ns + self.timestamp_uncertainty_ns:
            raise ValueError("expires_at_ns must be later than the upper event-time bound")
        if not self.features or len(self.features) != len(self.feature_mask):
            raise ValueError("features and feature_mask must have matching non-zero lengths")
        if any(not isinstance(flag, bool) for flag in self.feature_mask):
            raise ValueError("feature_mask must contain booleans")
        if any(
            isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value))
            for value in self.features
        ):
            raise ValueError("features must contain finite numeric values")
        if len(self.quality) != 5 or any(
            isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
            for value in self.quality
        ):
            raise ValueError("quality must contain five finite numeric values")
        if any(not 0.0 <= float(value) <= 1.0 for value in self.quality[:4]):
            raise ValueError("first four quality features must be normalized to [0,1]")
        if float(self.quality[4]) < 0:
            raise ValueError("clock uncertainty quality feature must be non-negative")
        if (
            not isinstance(self.quality_feature_names, tuple)
            or len(self.quality_feature_names) != 4
            or any(not isinstance(name, str) or not name.strip() for name in self.quality_feature_names)
            or len(set(self.quality_feature_names)) != 4
        ):
            raise ValueError("quality_feature_names must contain four unique ordered names")
        if self.quality_state not in {"valid", "degraded", "invalid", "unknown"}:
            raise ValueError("unsupported quality_state")


@dataclass(frozen=True)
class IIPEEventAssessment:
    assessment_id: str
    event_id: str
    session_id: str
    candidate_id: str
    model_id: str
    model_version: str
    checkpoint_sha256: str
    intent_scores_uncalibrated: tuple[float, ...]
    target_scores_uncalibrated: tuple[float, ...]
    state_scores_uncalibrated: tuple[float, ...]
    abstain_score_uncalibrated: float
    top_intent_label: str
    top_target_label: str
    top_state_label: str
    evidence_refs: tuple[str, ...]
    calibration_ref: str
    created_at_ns: int
    expires_at_ns: int
    calibration_status: str = "uncalibrated"
    decision_status: str = "shadow_only"
    authority: str = "none"


@dataclass(frozen=True)
class IIPERejectedEvent:
    event_id: str
    reason: str


@dataclass
class IIPEInferenceSession:
    session_id: str
    hidden: torch.Tensor
    started_at_ns: int
    last_event_time_ns: int = -1
    last_watermark_ns: int = -1
    last_processed_sequence: dict[tuple[str, str], int] = field(default_factory=dict)
    recent_evidence: list[tuple[str, tuple[str, ...], int]] = field(default_factory=list)
    quality_schema_by_source: dict[str, tuple[str, tuple[str, ...]]] = field(default_factory=dict)
    assessment_sequence: int = 0
    lock: threading.RLock = field(default_factory=threading.RLock, repr=False)


@dataclass(frozen=True)
class IIPEAdvanceResult:
    assessments: tuple[IIPEEventAssessment, ...]
    rejected: tuple[IIPERejectedEvent, ...]
    pending_count: int
    watermark_ns: int


class IIPEStreamingService:
    """Persistent causal IIPE inference with bounded per-session event queues.

    event_time_ns must already be mapped by the OCSF/clock adapter into the
    service's monotonic reference domain. The source clock domain/epoch and
    mapping reference are retained for provenance. Same-time events are
    ordered deterministically by stream ID, sequence and event ID in v0.1;
    simultaneous-event set fusion remains a separately testable model revision.
    """

    def __init__(
        self,
        *,
        model: IIPEStreamModel,
        vocabularies: Mapping[str, Sequence[str]],
        model_id: str,
        model_version: str,
        checkpoint_sha256: str,
        max_pending_events: int = 2048,
        max_recent_events: int = 8192,
        max_event_age_ns: int = 500_000_000,
        max_clock_uncertainty_ns: int = 5_000_000,
        max_evidence_history: int = 256,
        device: str = "cpu",
    ) -> None:
        if not isinstance(model, IIPEStreamModel):
            raise ValueError("model must be an IIPEStreamModel")
        if model.config.time_dim != 3:
            raise ValueError("v0.1 streaming service requires time_dim=3")
        if not model_id.strip() or not model_version.strip():
            raise ValueError("model identity is required")
        if len(checkpoint_sha256) != 64 or any(
            character not in "0123456789abcdef" for character in checkpoint_sha256
        ):
            raise ValueError("checkpoint_sha256 must be lowercase SHA-256")
        limits = (
            max_pending_events, max_recent_events, max_event_age_ns,
            max_clock_uncertainty_ns, max_evidence_history,
        )
        if any(isinstance(value, bool) or not isinstance(value, int) or value < 1 for value in limits):
            raise ValueError("queue and age limits must be positive integers")

        expected = {
            "source": model.config.source_count,
            "event_type": model.config.event_type_count,
            "evidence_role": model.config.role_count,
            "intent": model.config.intent_count,
            "target": model.config.target_count,
            "interaction_state": model.config.state_count,
        }
        normalized: dict[str, tuple[str, ...]] = {}
        for name, size in expected.items():
            values = tuple(vocabularies.get(name, ()))
            if len(values) != size or any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"vocabulary {name!r} must contain {size} non-empty labels")
            if len(set(values)) != len(values):
                raise ValueError(f"vocabulary {name!r} must be unique")
            normalized[name] = values
        if normalized["intent"][0] != "NO_INTENT" or normalized["target"][0] != "NO_TARGET":
            raise ValueError("intent/target class zero must be NO_INTENT/NO_TARGET")
        if normalized["source"][0] != "UNKNOWN":
            raise ValueError("source class zero must be UNKNOWN")

        self.model = model.to(device)
        self.model.eval()
        self.device = torch.device(device)
        self.vocabularies = normalized
        self.indices = {
            name: {label: index for index, label in enumerate(values)}
            for name, values in normalized.items()
        }
        self.model_id = model_id
        self.model_version = model_version
        self.checkpoint_sha256 = checkpoint_sha256
        self.max_pending_events = max_pending_events
        self.max_recent_events = max_recent_events
        self.max_event_age_ns = max_event_age_ns
        self.max_clock_uncertainty_ns = max_clock_uncertainty_ns
        self.max_evidence_history = max_evidence_history

        self._sessions: dict[str, IIPEInferenceSession] = {}
        self._pending: dict[str, list[IIPEInputEvent]] = {}
        self._seen_event_ids: dict[str, OrderedDict[str, None]] = {}
        self._seen_sequences: dict[str, OrderedDict[tuple[str, str, int], None]] = {}
        self._lock = threading.RLock()
        self.duplicate_count = 0
        self.backpressure_count = 0
        self.expired_count = 0
        self.stale_count = 0
        self.invalid_count = 0

    def create_session(self, session_id: str, *, started_at_ns: int) -> IIPEInferenceSession:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        if isinstance(started_at_ns, bool) or not isinstance(started_at_ns, int) or started_at_ns < 0:
            raise ValueError("started_at_ns must be non-negative")
        with self._lock:
            if session_id in self._sessions:
                raise ValueError("session already exists")
            hidden = self.model.initial_state(1, device=self.device)
            session = IIPEInferenceSession(session_id, hidden, started_at_ns)
            self._sessions[session_id] = session
            self._pending[session_id] = []
            self._seen_event_ids[session_id] = OrderedDict()
            self._seen_sequences[session_id] = OrderedDict()
            return session

    def _remember(self, session_id: str, event: IIPEInputEvent) -> None:
        ids = self._seen_event_ids[session_id]
        sequences = self._seen_sequences[session_id]
        ids[event.event_id] = None
        ids.move_to_end(event.event_id)
        key = (event.stream_id, event.source_clock_epoch, event.sequence)
        sequences[key] = None
        sequences.move_to_end(key)
        while len(ids) > self.max_recent_events:
            ids.popitem(last=False)
        while len(sequences) > self.max_recent_events:
            sequences.popitem(last=False)

    def ingest(self, event: IIPEInputEvent) -> str:
        if not isinstance(event, IIPEInputEvent):
            raise ValueError("event must be IIPEInputEvent")
        with self._lock:
            session = self._sessions.get(event.session_id)
        if session is None:
            raise KeyError(f"unknown IIPE session: {event.session_id}")
        if len(event.features) != self.model.config.feature_dim:
            raise ValueError("event feature dimension does not match model")
        if len(event.quality) != self.model.config.quality_dim:
            raise ValueError("event quality dimension does not match model")
        if event.timestamp_uncertainty_ns > self.max_clock_uncertainty_ns:
            return "clock_uncertainty_exceeded"
        if event.source_id not in self.indices["source"]:
            raise ValueError(f"unknown source vocabulary label: {event.source_id}")
        if event.event_type not in self.indices["event_type"]:
            raise ValueError(f"unknown event-type vocabulary label: {event.event_type}")
        if event.evidence_role not in self.indices["evidence_role"]:
            raise ValueError(f"unknown evidence-role vocabulary label: {event.evidence_role}")

        # Session lock then service lock is the consistent lock order used by
        # advance/reset; a capture event behind the committed watermark is late.
        with session.lock:
            prior_quality_schema = session.quality_schema_by_source.get(event.source_id)
            current_quality_schema = (
                event.quality_schema_id,
                tuple(event.quality_feature_names),
            )
            if prior_quality_schema is not None and prior_quality_schema != current_quality_schema:
                return "quality_schema_mismatch_for_source"
            if event.event_time_ns - event.timestamp_uncertainty_ns < session.started_at_ns:
                self.stale_count += 1
                return "pre_session_event"
            if event.event_time_ns + event.timestamp_uncertainty_ns <= session.last_watermark_ns:
                self.stale_count += 1
                return "late_after_watermark"
            with self._lock:
                ids = self._seen_event_ids[event.session_id]
                sequences = self._seen_sequences[event.session_id]
                sequence_key = (event.stream_id, event.source_clock_epoch, event.sequence)
                if event.event_id in ids or sequence_key in sequences:
                    self.duplicate_count += 1
                    return "duplicate"
                pending = self._pending[event.session_id]
                if len(pending) >= self.max_pending_events:
                    self.backpressure_count += 1
                    return "backpressure"
                self._remember(event.session_id, event)
                session.quality_schema_by_source[event.source_id] = current_quality_schema
                pending.append(event)
                return "accepted"

    @torch.inference_mode()
    def advance(
        self,
        session_id: str,
        *,
        watermark_ns: int,
        max_events: int = 256,
    ) -> IIPEAdvanceResult:
        if isinstance(watermark_ns, bool) or not isinstance(watermark_ns, int) or watermark_ns < 0:
            raise ValueError("watermark_ns must be non-negative")
        if isinstance(max_events, bool) or not isinstance(max_events, int) or max_events < 1:
            raise ValueError("max_events must be positive")

        with self._lock:
            session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"unknown IIPE session: {session_id}")

        assessments: list[IIPEEventAssessment] = []
        rejected: list[IIPERejectedEvent] = []
        with session.lock:
            if watermark_ns < session.last_watermark_ns:
                raise ValueError("session watermark must be monotonic")
            with self._lock:
                pending = self._pending[session_id]
                ready = [
                    event for event in pending
                    if event.event_time_ns + event.timestamp_uncertainty_ns <= watermark_ns
                ]
                ready.sort(key=lambda event: (
                    event.event_time_ns, event.stream_id, event.sequence, event.event_id
                ))
                selected = ready[:max_events]
                selected_ids = {event.event_id for event in selected}
                self._pending[session_id] = [
                    event for event in pending if event.event_id not in selected_ids
                ]

            # Work on private copies. Commit recurrent state, watermarks and
            # diagnostics only after the selected batch completes successfully.
            working_hidden = session.hidden
            working_last_event_time = session.last_event_time_ns
            working_sequences = dict(session.last_processed_sequence)
            working_evidence_history = list(session.recent_evidence)
            working_assessment_sequence = session.assessment_sequence
            expired_delta = stale_delta = invalid_delta = 0
            try:
                for event in selected:
                    if event.expires_at_ns <= watermark_ns:
                        expired_delta += 1
                        rejected.append(IIPERejectedEvent(event.event_id, "expired_before_inference"))
                        continue
                    if watermark_ns - event.event_time_ns > self.max_event_age_ns:
                        stale_delta += 1
                        rejected.append(IIPERejectedEvent(event.event_id, "event_exceeds_maximum_age"))
                        continue
                    if event.event_time_ns < working_last_event_time:
                        stale_delta += 1
                        rejected.append(IIPERejectedEvent(event.event_id, "late_after_processed_watermark"))
                        continue
                    sequence_key = (event.stream_id, event.source_clock_epoch)
                    last_sequence = working_sequences.get(sequence_key, -1)
                    if event.sequence <= last_sequence:
                        stale_delta += 1
                        rejected.append(IIPERejectedEvent(event.event_id, "sequence_not_monotonic"))
                        continue
                    if event.quality_state == "invalid" or not any(event.feature_mask):
                        invalid_delta += 1
                        rejected.append(IIPERejectedEvent(event.event_id, "invalid_or_empty_feature_window"))
                        continue

                    delta_s = (
                        0.0 if working_last_event_time < 0
                        else (event.event_time_ns - working_last_event_time) / 1_000_000_000.0
                    )
                    elapsed_s = max(0.0, (event.event_time_ns - session.started_at_ns) / 1_000_000_000.0)
                    time_features = torch.tensor(
                        [[
                            math.log1p(delta_s),
                            math.log1p(event.timestamp_uncertainty_ns / 1_000_000_000.0),
                            math.log1p(elapsed_s),
                        ]],
                        dtype=torch.float32,
                        device=self.device,
                    )
                    features = torch.tensor(
                        [event.features], dtype=torch.float32, device=self.device
                    )
                    feature_mask = torch.tensor(
                        [event.feature_mask], dtype=torch.bool, device=self.device
                    )
                    source_id = torch.tensor(
                        [self.indices["source"][event.source_id]],
                        dtype=torch.long, device=self.device,
                    )
                    event_type_id = torch.tensor(
                        [self.indices["event_type"][event.event_type]],
                        dtype=torch.long, device=self.device,
                    )
                    role_id = torch.tensor(
                        [self.indices["evidence_role"][event.evidence_role]],
                        dtype=torch.long, device=self.device,
                    )
                    quality = torch.tensor(
                        [event.quality], dtype=torch.float32, device=self.device
                    )
                    valid_mask = torch.ones((1,), dtype=torch.bool, device=self.device)
                    outputs, hidden = self.model.forward_step(
                        features, feature_mask, source_id, event_type_id, role_id,
                        quality, time_features, valid_mask, state=working_hidden,
                    )
                    intent_scores = torch.softmax(outputs["intent_logits"][0], dim=-1).cpu().tolist()
                    target_scores = torch.softmax(outputs["target_logits"][0], dim=-1).cpu().tolist()
                    state_scores = torch.softmax(outputs["state_logits"][0], dim=-1).cpu().tolist()
                    abstain_score = float(torch.sigmoid(outputs["abstain_logits"][0]).cpu())

                    working_assessment_sequence += 1
                    current_evidence_refs = (
                        event.event_id,
                        event.provenance_ref,
                        event.calibration_ref,
                        event.clock_mapping_ref,
                        "quality_schema:" + event.quality_schema_id,
                    )
                    working_evidence_history.append((
                        event.candidate_id,
                        current_evidence_refs,
                        event.expires_at_ns,
                    ))
                    if len(working_evidence_history) > self.max_evidence_history:
                        working_evidence_history = working_evidence_history[-self.max_evidence_history:]
                    evidence_refs = tuple(dict.fromkeys(
                        reference
                        for candidate, references, expiry in working_evidence_history
                        if candidate == event.candidate_id and expiry > watermark_ns
                        for reference in references
                    ))
                    assessment = IIPEEventAssessment(
                        assessment_id=f"iipe:{session_id}:{working_assessment_sequence}",
                        event_id=event.event_id,
                        session_id=session_id,
                        candidate_id=event.candidate_id,
                        model_id=self.model_id,
                        model_version=self.model_version,
                        checkpoint_sha256=self.checkpoint_sha256,
                        intent_scores_uncalibrated=tuple(float(x) for x in intent_scores),
                        target_scores_uncalibrated=tuple(float(x) for x in target_scores),
                        state_scores_uncalibrated=tuple(float(x) for x in state_scores),
                        abstain_score_uncalibrated=abstain_score,
                        top_intent_label=self.vocabularies["intent"][int(torch.argmax(outputs["intent_logits"][0]).item())],
                        top_target_label=self.vocabularies["target"][int(torch.argmax(outputs["target_logits"][0]).item())],
                        top_state_label=self.vocabularies["interaction_state"][int(torch.argmax(outputs["state_logits"][0]).item())],
                        evidence_refs=evidence_refs,
                        calibration_ref=event.calibration_ref,
                        created_at_ns=watermark_ns,
                        expires_at_ns=min(event.expires_at_ns, watermark_ns + self.max_event_age_ns),
                    )
                    assessments.append(assessment)
                    working_hidden = hidden.detach()
                    working_last_event_time = event.event_time_ns
                    working_sequences[sequence_key] = event.sequence


            except Exception:
                # No model/session state is committed. Restore selected events
                # so the caller can diagnose or retry without silent evidence loss.
                with self._lock:
                    self._pending[session_id].extend(selected)
                    self._pending[session_id].sort(key=lambda event: (
                        event.event_time_ns, event.stream_id, event.sequence, event.event_id
                    ))
                raise

            session.hidden = working_hidden
            session.last_event_time_ns = working_last_event_time
            session.last_processed_sequence = working_sequences
            session.recent_evidence = working_evidence_history
            session.assessment_sequence = working_assessment_sequence
            self.expired_count += expired_delta
            self.stale_count += stale_delta
            self.invalid_count += invalid_delta
            session.last_watermark_ns = watermark_ns
        with self._lock:
            remaining = len(self._pending[session_id])
        return IIPEAdvanceResult(
            assessments=tuple(assessments),
            rejected=tuple(rejected),
            pending_count=remaining,
            watermark_ns=watermark_ns,
        )

    def close_session(self, session_id: str) -> None:
        """Remove session state and bounded replay records after caller teardown."""
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"unknown IIPE session: {session_id}")
        with session.lock:
            with self._lock:
                if self._sessions.get(session_id) is not session:
                    raise RuntimeError("IIPE session changed during close")
                del self._sessions[session_id]
                self._pending.pop(session_id, None)
                self._seen_event_ids.pop(session_id, None)
                self._seen_sequences.pop(session_id, None)

    def reset_session(self, session_id: str, *, reason: str, now_ns: int) -> None:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reset reason is required")
        if isinstance(now_ns, bool) or not isinstance(now_ns, int) or now_ns < 0:
            raise ValueError("now_ns must be non-negative")
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"unknown IIPE session: {session_id}")
        with session.lock:
            with self._lock:
                self._pending[session_id].clear()
                self._seen_event_ids[session_id].clear()
                self._seen_sequences[session_id].clear()
            session.hidden = self.model.initial_state(1, device=self.device)
            session.last_event_time_ns = -1
            session.last_watermark_ns = -1
            session.last_processed_sequence.clear()
            session.recent_evidence.clear()
            session.quality_schema_by_source.clear()
            session.assessment_sequence = 0
            session.started_at_ns = now_ns


__all__ = [
    "IIPEInputEvent",
    "IIPEEventAssessment",
    "IIPERejectedEvent",
    "IIPEInferenceSession",
    "IIPEAdvanceResult",
    "IIPEStreamingService",
]
