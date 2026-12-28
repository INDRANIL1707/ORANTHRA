"""Causal RT-JEPA–WSM orchestration with canonical/predictive state separation."""
from __future__ import annotations
from dataclasses import dataclass
from .contracts import (
    ActionRecord, CanonicalWorldSnapshot, CanonicalWorldStateStore,
    CanonicalWorldUpdate, ObservedOutcome, PredictionLedger, PredictionRecord,
    JointOutcomeScore,
)
from .epistemic import DiagnosisProposal, DiscrepancyMonitor, ResidualRecord
from .stream import CausalStreamBuffer, StreamResult


@dataclass(frozen=True)
class PredictionAdmission:
    accepted: bool
    reason: str
    prediction_id: str


class RTJEPAWSMRuntime:
    """Model-agnostic runtime. The Torch model is an injected predictor.

    This class owns data contracts and evaluation, not model training or
    physical execution. Predictions are stored separately and never mutate
    canonical world state.
    """

    def __init__(
        self,
        *,
        stream_buffer: CausalStreamBuffer | None = None,
        canonical_store: CanonicalWorldStateStore | None = None,
        prediction_ledger: PredictionLedger | None = None,
        discrepancy_monitor: DiscrepancyMonitor | None = None,
    ) -> None:
        self.stream = stream_buffer or CausalStreamBuffer()
        self.canonical = canonical_store or CanonicalWorldStateStore()
        self.predictions = prediction_ledger or PredictionLedger()
        self.discrepancies = discrepancy_monitor or DiscrepancyMonitor()

    def submit_observation(self, packet, *, now_ns: int) -> StreamResult:
        return self.stream.publish(packet, now_ns=now_ns)

    def submit_action(self, action: ActionRecord, *, now_ns: int) -> StreamResult:
        return self.stream.publish(action, now_ns=now_ns)

    def drain_causal_inputs(self, watermark_ns: int, *, max_items: int = 256):
        return self.stream.drain_until(watermark_ns, max_items=max_items)

    def apply_canonical_observation(
        self,
        update: CanonicalWorldUpdate,
        *,
        expected_version: int,
    ) -> CanonicalWorldSnapshot:
        return self.canonical.apply(update, expected_version=expected_version)

    def admit_prediction(self, prediction: PredictionRecord, *, now_ns: int) -> PredictionAdmission:
        if not isinstance(prediction, PredictionRecord):
            raise ValueError("prediction must be PredictionRecord")
        if isinstance(now_ns, bool) or not isinstance(now_ns, int) or now_ns < 0:
            raise ValueError("now_ns must be non-negative")
        if now_ns < prediction.generated_at_ns or now_ns >= prediction.valid_until_ns:
            return PredictionAdmission(False, "prediction is not currently valid", prediction.prediction_id)
        current = self.canonical.snapshot(prediction.subject_id)
        if current is None:
            return PredictionAdmission(False, "canonical world state must be seeded before prediction", prediction.prediction_id)
        current_version = current.version
        current_topology = current.topology_epoch
        if prediction.generated_at_ns < current.last_event_time_ns:
            return PredictionAdmission(False, "prediction predates the current canonical state", prediction.prediction_id)
        if not set(prediction.context_evidence_refs).issubset(set(current.evidence_refs)):
            return PredictionAdmission(False, "prediction references evidence not present in canonical snapshot", prediction.prediction_id)
        if prediction.canonical_state_version != current_version:
            return PredictionAdmission(False, "prediction references stale canonical state version", prediction.prediction_id)
        if prediction.topology_epoch != current_topology:
            return PredictionAdmission(False, "prediction topology epoch does not match canonical state", prediction.prediction_id)
        inserted = self.predictions.append(prediction)
        return PredictionAdmission(True, "prediction recorded in predictive ledger only" if inserted else
                                   "identical prediction replay ignored", prediction.prediction_id)

    def predict_and_admit(
        self,
        adapter,
        *,
        subject_id: str,
        now_ns: int,
        **predictor_inputs,
    ):
        """Run a compatible model adapter against one current canonical snapshot."""
        snapshot = self.canonical.snapshot(subject_id)
        if snapshot is None:
            raise RuntimeError("canonical world state must be seeded before RT-JEPA prediction")
        prediction = adapter.predict_from_snapshot(snapshot, generated_at_ns=now_ns, **predictor_inputs)
        admission = self.admit_prediction(prediction, now_ns=now_ns)
        return prediction, admission

    def score_observed_outcome(
        self,
        outcome: ObservedOutcome,
        *,
        model_id: str,
        residual_metric_name: str,
        calibration_limit: float,
        sensor_quality_valid: bool,
        timing_valid: bool,
        action_execution_verified: bool,
        topology_epoch_matches: bool,
    ) -> tuple[JointOutcomeScore, DiagnosisProposal]:
        score = self.predictions.score(outcome)
        residual = ResidualRecord(
            residual_id="residual:" + outcome.outcome_id,
            prediction_id=outcome.prediction_id,
            episode_id=self.predictions.get(outcome.prediction_id).episode_id,
            horizon_ns=outcome.horizon_ns,
            event_time_ns=outcome.observed_at_ns,
            metric_name=residual_metric_name,
            metric_value=score.joint_nll,
            calibration_limit=calibration_limit,
            sensor_quality_valid=sensor_quality_valid,
            timing_valid=timing_valid,
            action_execution_verified=action_execution_verified,
            topology_epoch_matches=topology_epoch_matches,
            evidence_refs=outcome.evidence_refs,
        )
        diagnosis = self.discrepancies.observe(model_id=model_id, residual=residual)
        return score, diagnosis
