"""Stateful real-time inference service for RT-JEPA–WSM.

The assembler aligns the most recent causally available modality features under
event-time/skew/freshness constraints. The session stores recurrent predictive
memory. Forecasts are appended to the predictive ledger only; canonical world
state is read-only in this service.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import threading
from typing import Mapping, Sequence

import torch

from .contracts import (
    ActionKind, ActionRecord, CanonicalWorldSnapshot, HorizonForecast,
    JointCategoricalLaw, Modality, ObservationPacket, PredictionKind,
    PredictionRecord,
)
from .runtime import RTJEPAWSMRuntime


_MODALITY_MAP = {
    Modality.VISION: "vision",
    Modality.GAZE: "gaze",
    Modality.NEURAL: "neural",
    Modality.SOMATIC: "somatic",
    Modality.GESTURE: "gesture",
    Modality.AUDIO: "audio",
    Modality.IMU: "imu",
    Modality.OPTICAL: "optical",
    Modality.SPATIAL: "spatial",
    Modality.MACHINE: "machine",
    Modality.ENVIRONMENT: "environment",
}


class TickStatus(str, Enum):
    PREDICTED = "predicted"
    NO_FRESH_MODALITY = "no_fresh_modality"
    NO_CANONICAL_STATE = "no_canonical_state"
    NO_CANONICAL_EVIDENCE = "no_canonical_evidence"
    STALE_TICK = "stale_tick"
    PREDICTION_REJECTED = "prediction_rejected"


@dataclass(frozen=True)
class AssembledFeatureFrame:
    episode_id: str
    anchor_time_ns: int
    modalities: Mapping[str, torch.Tensor]
    valid_masks: Mapping[str, torch.Tensor]
    quality_features: Mapping[str, torch.Tensor]
    time_features: Mapping[str, torch.Tensor]
    evidence_refs: tuple[str, ...]
    event_ids: tuple[str, ...]
    event_times_ns: Mapping[str, tuple[int, ...]]
    event_uncertainties_ns: Mapping[str, tuple[int, ...]]
    latest_action: ActionRecord | None

    @property
    def has_any_modality(self) -> bool:
        return any(bool(mask.any().item()) for mask in self.valid_masks.values())


class StreamWindowAssembler:
    """One-tick causal feature assembler with explicit modality schemas."""

    _QUALITY_NAMES = ("valid_fraction", "snr_normalized", "artifact_fraction")
    _QUALITY_DIM = 4

    def __init__(
        self,
        modality_dims: Mapping[str, int],
        feature_schema_ids: Mapping[str, str],
        *,
        max_modality_age_ns: int = 150_000_000,
        max_cross_modal_skew_ns: int = 30_000_000,
        action_schema_id: str = "interaction.action.v1",
        action_dim: int = 2,
    ) -> None:
        if not modality_dims or set(modality_dims) != set(feature_schema_ids):
            raise ValueError("modality_dims and feature_schema_ids must have identical non-empty keys")
        if any(not isinstance(k, str) or not k.strip() or isinstance(v, bool) or not isinstance(v, int) or v < 1
               for k, v in modality_dims.items()):
            raise ValueError("modality dimensions must be positive integers")
        if max_modality_age_ns < 1 or max_cross_modal_skew_ns < 0:
            raise ValueError("invalid modality age/skew limits")
        if not action_schema_id.strip() or isinstance(action_dim, bool) or not isinstance(action_dim, int) or action_dim < 1:
            raise ValueError("action_schema_id and positive action_dim are required")
        self.modality_dims = dict(modality_dims)
        self.feature_schema_ids = dict(feature_schema_ids)
        self.max_modality_age_ns = max_modality_age_ns
        self.max_cross_modal_skew_ns = max_cross_modal_skew_ns
        self.action_schema_id = action_schema_id
        self._action_dim = action_dim
        # Keep independent latest-sample state per episode/session. A single
        # process may serve multiple sessions; sharing one "latest per
        # modality" map would silently fuse observations from different users.
        self._latest: dict[str, dict[str, ObservationPacket]] = {}
        self._latest_action: dict[str, ActionRecord] = {}
        self._lock = threading.RLock()

    def validate_record(self, record: ObservationPacket | ActionRecord) -> bool:
        if isinstance(record, ObservationPacket):
            modality_name = _MODALITY_MAP[record.modality]
            if modality_name not in self.modality_dims:
                return False
            if record.feature_schema_id != self.feature_schema_ids[modality_name]:
                raise ValueError(f"{modality_name} feature schema mismatch")
            if len(record.feature_values) != self.modality_dims[modality_name]:
                raise ValueError(f"{modality_name} feature dimension mismatch")
            return True
        if isinstance(record, ActionRecord):
            if record.action_kind is not ActionKind.EXECUTED:
                return False
            if record.action_schema_id != self.action_schema_id:
                raise ValueError("executed action schema mismatch")
            if len(record.action_values) != self._action_dim:
                raise ValueError("executed action dimension mismatch")
            return True
        raise ValueError("record must be ObservationPacket or ActionRecord")

    def ingest(self, record: ObservationPacket | ActionRecord) -> bool:
        if not self.validate_record(record):
            return False
        if isinstance(record, ObservationPacket):
            modality_name = _MODALITY_MAP[record.modality]
            with self._lock:
                episode_latest = self._latest.setdefault(record.episode_id, {})
                previous = episode_latest.get(modality_name)
                if previous is not None:
                    if record.event_time_ns < previous.event_time_ns:
                        return False
                    if record.event_time_ns == previous.event_time_ns and record.sequence <= previous.sequence:
                        return False
                episode_latest[modality_name] = record
                return True
        if isinstance(record, ActionRecord):
            if record.action_kind is not ActionKind.EXECUTED:
                return False
            if record.action_schema_id != self.action_schema_id:
                raise ValueError("executed action schema mismatch")
            with self._lock:
                previous = self._latest_action.get(record.episode_id)
                if previous is not None and record.executed_at_ns <= previous.executed_at_ns:
                    return False
                self._latest_action[record.episode_id] = record
                return True
        raise ValueError("record must be ObservationPacket or ActionRecord")

    @staticmethod
    def _quality(packet: ObservationPacket, *, age_ns: int) -> tuple[float, ...]:
        values = {metric.name: float(metric.value) for metric in packet.quality_metrics}
        valid_fraction = values.get("valid_fraction", sum(packet.feature_mask) / len(packet.feature_mask))
        snr = values.get("snr_normalized", 0.0)
        artifact_fraction = values.get("artifact_fraction", 0.0)
        clock_uncertainty_s = packet.timestamp_uncertainty_ns / 1_000_000_000.0
        # Age is kept in the time embedding. Quality remains source-local.
        del age_ns
        return (valid_fraction, snr, artifact_fraction, clock_uncertainty_s)

    def assemble(
        self, *, as_of_ns: int, episode_id: str | None = None
    ) -> AssembledFeatureFrame | None:
        if isinstance(as_of_ns, bool) or not isinstance(as_of_ns, int) or as_of_ns < 0:
            raise ValueError("as_of_ns must be non-negative")
        with self._lock:
            known_episodes = set(self._latest) | set(self._latest_action)
            if episode_id is None:
                if not known_episodes:
                    return None
                if len(known_episodes) != 1:
                    raise ValueError("episode_id is required when multiple sessions are present")
                episode_id = next(iter(known_episodes))
            if not isinstance(episode_id, str) or not episode_id.strip():
                raise ValueError("episode_id must be a non-empty string")
            latest = dict(self._latest.get(episode_id, {}))
            action = self._latest_action.get(episode_id)

        eligible: dict[str, ObservationPacket] = {}
        for modality, packet in latest.items():
            upper_event_time = packet.event_time_ns + packet.timestamp_uncertainty_ns
            age = as_of_ns - packet.event_time_ns
            if upper_event_time <= as_of_ns and 0 <= age <= self.max_modality_age_ns:
                eligible[modality] = packet
        if not eligible:
            return None

        anchor = max(packet.event_time_ns for packet in eligible.values())
        selected: dict[str, ObservationPacket] = {}
        for modality, packet in eligible.items():
            skew = anchor - packet.event_time_ns
            combined_uncertainty = packet.timestamp_uncertainty_ns
            anchor_uncertainty = max(x.timestamp_uncertainty_ns for x in eligible.values())
            if skew + combined_uncertainty + anchor_uncertainty <= self.max_cross_modal_skew_ns:
                selected[modality] = packet

        if not selected:
            return None
        # All feature tensors use [B=1,T=1,D]. Missing modalities are explicitly masked.
        tensors: dict[str, torch.Tensor] = {}
        masks: dict[str, torch.Tensor] = {}
        quality: dict[str, torch.Tensor] = {}
        time: dict[str, torch.Tensor] = {}
        event_refs: set[str] = set()
        event_ids: set[str] = set()
        event_times: dict[str, tuple[int, ...]] = {}
        event_uncertainties: dict[str, tuple[int, ...]] = {}

        for modality, dim in self.modality_dims.items():
            packet = selected.get(modality)
            if packet is None:
                tensors[modality] = torch.zeros((1, 1, dim), dtype=torch.float32)
                masks[modality] = torch.zeros((1, 1), dtype=torch.bool)
                quality[modality] = torch.zeros((1, 1, self._QUALITY_DIM), dtype=torch.float32)
                time[modality] = torch.zeros((1, 1, 2), dtype=torch.float32)
                event_times[modality] = ()
                event_uncertainties[modality] = ()
                continue
            feature_values = [
                value if valid else 0.0
                for value, valid in zip(packet.feature_values, packet.feature_mask)
            ]
            tensors[modality] = torch.tensor(feature_values, dtype=torch.float32).view(1, 1, dim)
            masks[modality] = torch.tensor([[any(packet.feature_mask)]], dtype=torch.bool)
            age_s = (anchor - packet.event_time_ns) / 1_000_000_000.0
            q = self._quality(packet, age_ns=anchor - packet.event_time_ns)
            quality[modality] = torch.tensor(q, dtype=torch.float32).view(1, 1, self._QUALITY_DIM)
            time[modality] = torch.tensor(
                (age_s, packet.timestamp_uncertainty_ns / 1_000_000_000.0),
                dtype=torch.float32,
            ).view(1, 1, 2)
            event_refs.update((packet.event_id, packet.provenance_ref))
            event_ids.add(packet.event_id)
            event_times[modality] = (packet.event_time_ns,)
            event_uncertainties[modality] = (packet.timestamp_uncertainty_ns,)

        valid_action = (
            action if action is not None
            and action.executed_at_ns <= anchor
            and anchor < action.valid_until_ns
            else None
        )
        return AssembledFeatureFrame(
            episode_id=episode_id,
            anchor_time_ns=anchor,
            modalities=tensors,
            valid_masks=masks,
            quality_features=quality,
            time_features=time,
            evidence_refs=tuple(sorted(event_refs)),
            event_ids=tuple(sorted(event_ids)),
            event_times_ns=event_times,
            event_uncertainties_ns=event_uncertainties,
            latest_action=valid_action,
        )

    def reset(self, episode_id: str | None = None) -> None:
        with self._lock:
            if episode_id is None:
                self._latest.clear()
                self._latest_action.clear()
            else:
                self._latest.pop(episode_id, None)
                self._latest_action.pop(episode_id, None)


@dataclass
class StreamingInferenceSession:
    session_id: str
    subject_id: str
    hidden: torch.Tensor
    last_tick_ns: int = -1
    prediction_sequence: int = 0
    model_version: str = ""


@dataclass(frozen=True)
class StreamingTickResult:
    status: TickStatus
    prediction: PredictionRecord | None
    reason: str


class RTJEPAStreamingService:
    """Persistent recurrent inference service on top of the ORANTHRA predictive runtime."""

    def __init__(
        self,
        *,
        model,
        runtime: RTJEPAWSMRuntime,
        feature_schema_ids: Mapping[str, str],
        model_id: str,
        model_version: str,
        checkpoint_sha256: str,
        action_schema_id: str = "interaction.action.v1",
        max_modality_age_ns: int = 150_000_000,
        max_cross_modal_skew_ns: int = 30_000_000,
        device: str = "cpu",
    ) -> None:
        if not model_id.strip() or not model_version.strip():
            raise ValueError("model identity is required")
        if len(checkpoint_sha256) != 64 or any(c not in "0123456789abcdef" for c in checkpoint_sha256):
            raise ValueError("checkpoint_sha256 must be lowercase SHA-256")
        if model.config.quality_dim != StreamWindowAssembler._QUALITY_DIM or model.config.time_feature_dim != 2:
            raise ValueError("streaming assembler currently requires quality_dim=4 and time_feature_dim=2")
        self.model = model.to(device)
        self.model.eval()
        self.device = torch.device(device)
        self.runtime = runtime
        self.model_id = model_id
        self.model_version = model_version
        self.checkpoint_sha256 = checkpoint_sha256
        self.assembler = StreamWindowAssembler(
            model.config.modality_dims,
            feature_schema_ids,
            max_modality_age_ns=max_modality_age_ns,
            max_cross_modal_skew_ns=max_cross_modal_skew_ns,
            action_schema_id=action_schema_id,
            action_dim=model.config.effective_executed_action_dim,
        )
        self._sessions: dict[str, StreamingInferenceSession] = {}
        self._lock = threading.RLock()

    def create_session(self, session_id: str, subject_id: str) -> StreamingInferenceSession:
        if not session_id.strip() or not subject_id.strip():
            raise ValueError("session_id and subject_id are required")
        with self._lock:
            if session_id in self._sessions:
                raise ValueError("session already exists")
            hidden = self.model.initial_memory(1, device=self.device).unsqueeze(0)
            session = StreamingInferenceSession(
                session_id=session_id,
                subject_id=subject_id,
                hidden=hidden,
                model_version=self.model_version,
            )
            self._sessions[session_id] = session
            return session

    def submit_observation(self, packet: ObservationPacket, *, now_ns: int):
        self.assembler.validate_record(packet)
        return self.runtime.submit_observation(packet, now_ns=now_ns)

    def submit_action(self, action: ActionRecord, *, now_ns: int):
        self.assembler.validate_record(action)
        return self.runtime.submit_action(action, now_ns=now_ns)

    def _candidate_action_tensor(
        self,
        candidate_action_sequences: Sequence[Sequence[float]] | torch.Tensor | None,
    ) -> torch.Tensor:
        if candidate_action_sequences is None:
            candidate_action_sequences = torch.zeros(
                (1, self.model.config.max_horizons, self.model.config.effective_candidate_action_dim),
                dtype=torch.float32,
                device=self.device,
            )
        elif not isinstance(candidate_action_sequences, torch.Tensor):
            candidate_action_sequences = torch.tensor(
                candidate_action_sequences, dtype=torch.float32, device=self.device
            ).unsqueeze(0)
        else:
            candidate_action_sequences = candidate_action_sequences.to(
                device=self.device, dtype=torch.float32
            )
            if candidate_action_sequences.ndim == 2:
                candidate_action_sequences = candidate_action_sequences.unsqueeze(0)
        if candidate_action_sequences.shape[0] != 1:
            raise ValueError("one streaming session predicts one candidate batch at a time")
        if candidate_action_sequences.shape[2] != self.model.config.effective_candidate_action_dim:
            raise ValueError("candidate action dimension mismatch")
        if candidate_action_sequences.shape[1] < 1:
            raise ValueError("candidate action sequence cannot be empty")
        return candidate_action_sequences

    @torch.inference_mode()
    def advance(
        self,
        session_id: str,
        *,
        watermark_ns: int,
        candidate_action_sequences: Sequence[Sequence[float]] | torch.Tensor | None = None,
        candidate_action_refs: Sequence[str] = (),
        horizon_ns: Sequence[int] | None = None,
        prediction_valid_for_ns: int = 500_000_000,
    ) -> StreamingTickResult:
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                raise KeyError(f"unknown streaming session: {session_id}")
            if watermark_ns <= session.last_tick_ns:
                return StreamingTickResult(TickStatus.STALE_TICK, None, "watermark must advance beyond the last processed tick")

        records = self.runtime.drain_causal_inputs(watermark_ns, max_items=4096)
        for record in records:
            self.assembler.ingest(record)
        frame = self.assembler.assemble(
            as_of_ns=watermark_ns, episode_id=session.session_id
        )
        if frame is None or not frame.has_any_modality:
            return StreamingTickResult(TickStatus.NO_FRESH_MODALITY, None, "no aligned fresh modality evidence")
        snapshot = self.runtime.canonical.snapshot(session.subject_id)
        if snapshot is None:
            return StreamingTickResult(TickStatus.NO_CANONICAL_STATE, None, "canonical world state must be seeded first")
        canonical_evidence = set(snapshot.evidence_refs)
        context_refs = tuple(sorted(set(frame.evidence_refs) & canonical_evidence))
        if not context_refs:
            return StreamingTickResult(TickStatus.NO_CANONICAL_EVIDENCE, None, "none of the assembled modality evidence belongs to the canonical snapshot")
        if frame.anchor_time_ns < snapshot.last_event_time_ns:
            return StreamingTickResult(TickStatus.STALE_TICK, None, "assembled observations predate canonical world state")
        if watermark_ns < frame.anchor_time_ns:
            return StreamingTickResult(TickStatus.STALE_TICK, None, "watermark precedes the feature frame")

        tensors = frame.modalities
        valid = frame.valid_masks
        quality = frame.quality_features
        times = frame.time_features
        tensors = {k: v.to(self.device) for k, v in tensors.items()}
        valid = {k: v.to(self.device) for k, v in valid.items()}
        quality = {k: v.to(self.device) for k, v in quality.items()}
        times = {k: v.to(self.device) for k, v in times.items()}

        previous_action = torch.zeros((1, self.model.config.effective_executed_action_dim), device=self.device)
        action_refs: tuple[str, ...] = tuple(candidate_action_refs)
        if frame.latest_action is not None:
            if len(frame.latest_action.action_values) != self.model.config.effective_executed_action_dim:
                raise ValueError("executed action dimensions do not match model contract")
            previous_action = torch.tensor(
                frame.latest_action.action_values, dtype=torch.float32, device=self.device
            ).view(1, -1)

        if horizon_ns is None:
            horizons = tuple(40_000_000 * (i + 1) for i in range(
                min(self.model.config.max_horizons, 4)
            ))
        else:
            horizons = tuple(horizon_ns)
        if not horizons or len(horizons) > self.model.config.max_horizons:
            raise ValueError("horizon_ns count must be within configured model horizons")
        if any(isinstance(x, bool) or not isinstance(x, int) or x <= 0 for x in horizons):
            raise ValueError("horizons must be positive integer nanosecond durations")
        if horizons != tuple(sorted(set(horizons))):
            raise ValueError("horizons must be strictly increasing")
        actions = self._candidate_action_tensor(candidate_action_sequences)
        if actions.shape[1] < len(horizons):
            raise ValueError("candidate action sequence must cover every requested horizon")

        if session.model_version != self.model_version:
            return StreamingTickResult(TickStatus.STALE_TICK, None, "model version changed; session memory must be explicitly reset")
        if session.last_tick_ns >= 0 and frame.anchor_time_ns <= session.last_tick_ns:
            return StreamingTickResult(TickStatus.STALE_TICK, None, "feature event time did not advance")

        states, hidden, observed = self.model.encode_stream_step(
            tensors, valid, quality, times, previous_action, hidden=session.hidden,
        )
        if not bool(observed.any().item()):
            return StreamingTickResult(TickStatus.NO_FRESH_MODALITY, None, "all modality windows are masked")
        forecasts = self.model.predict_from_memory(hidden, actions[:, :len(horizons)])
        generated_at = frame.anchor_time_ns
        valid_until = generated_at + prediction_valid_for_ns
        if valid_until <= generated_at:
            raise ValueError("prediction validity interval must be positive")

        prediction_horizons = []
        for duration, forecast in zip(horizons, forecasts):
            probabilities = torch.softmax(
                forecast.joint_logits[0].reshape(-1).detach().cpu(), dim=-1
            ).tolist()
            law = JointCategoricalLaw(
                observation_classes=tuple(
                    f"observation:{i}" for i in range(self.model.config.observation_classes)
                ),
                successor_state_classes=tuple(
                    f"state:{i}" for i in range(self.model.config.successor_state_classes)
                ),
                probabilities=tuple(float(x) for x in probabilities),
            )
            prediction_horizons.append(HorizonForecast(
                horizon_ns=duration,
                predicted_latent=tuple(float(x) for x in forecast.predicted_latent[0].detach().cpu().tolist()),
                latent_scale=tuple(float(x) for x in forecast.latent_scale[0].detach().cpu().tolist()),
                joint_outcome=law,
            ))

        session.prediction_sequence += 1
        prediction = PredictionRecord(
            prediction_id=f"prediction:{session.session_id}:{session.prediction_sequence}",
            model_id=self.model_id,
            model_version=self.model_version,
            checkpoint_sha256=self.checkpoint_sha256,
            episode_id=session.session_id,
            subject_id=session.subject_id,
            canonical_state_version=snapshot.version,
            topology_epoch=snapshot.topology_epoch,
            generated_at_ns=generated_at,
            valid_until_ns=valid_until,
            context_evidence_refs=context_refs,
            action_condition_refs=action_refs,
            horizons=tuple(prediction_horizons),
            prediction_kind=PredictionKind.JOINT_OUTCOME,
        )
        admission = self.runtime.admit_prediction(prediction, now_ns=watermark_ns)
        if not admission.accepted:
            return StreamingTickResult(TickStatus.PREDICTION_REJECTED, None, admission.reason)

        # The recurrent memory advances only after the forecast is admitted into the predictive ledger.
        session.hidden = hidden.detach()
        session.last_tick_ns = frame.anchor_time_ns
        return StreamingTickResult(TickStatus.PREDICTED, prediction, admission.reason)


__all__ = [
    "TickStatus", "AssembledFeatureFrame", "StreamWindowAssembler",
    "StreamingInferenceSession", "StreamingTickResult", "RTJEPAStreamingService",
]
