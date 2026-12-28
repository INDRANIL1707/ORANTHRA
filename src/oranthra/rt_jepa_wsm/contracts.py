"""Typed, causal contracts for the ORANTHRA RT-JEPA–WSM predictive subsystem.

Canonical observations, executed actions, model predictions and evaluator truth
are different objects. Predictions are immutable speculative records and cannot
be applied to the canonical world-state store.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import math
import threading
from typing import Iterable


def _text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _uint(value: int, name: str, *, positive: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < (1 if positive else 0):
        raise ValueError(f"{name} must be a valid non-negative integer")


def _finite_tuple(values: Iterable[float], name: str, *, allow_empty: bool = False) -> tuple[float, ...]:
    result = tuple(float(x) for x in values)
    if not allow_empty and not result:
        raise ValueError(f"{name} must be non-empty")
    if any(not math.isfinite(x) for x in result):
        raise ValueError(f"{name} must contain finite values")
    return result


class Modality(str, Enum):
    VISION="vision"
    GAZE="gaze"
    NEURAL="neural"
    SOMATIC="somatic"
    GESTURE="gesture"
    AUDIO="audio"
    IMU="imu"
    OPTICAL="optical"
    SPATIAL="spatial"
    MACHINE="machine"
    ENVIRONMENT="environment"


class ObservationKind(str, Enum):
    MEASURED="measured"
    DERIVED_FROM_MEASUREMENT="derived_from_measurement"
    EXTERNAL_REFERENCE="external_reference"


class ActionKind(str, Enum):
    EXECUTED="executed"
    CANDIDATE_COUNTERFACTUAL="candidate_counterfactual"
    CANCELLED="cancelled"


class CanonicalSourceKind(str, Enum):
    DIRECT_OBSERVATION="direct_observation"
    MEASURED_STATE_ESTIMATE="measured_state_estimate"
    VERIFIED_OUTCOME="verified_outcome"


class PredictionKind(str, Enum):
    LATENT_FORECAST="latent_forecast"
    JOINT_OUTCOME="joint_outcome"
    TASK_EVENT="task_event"


@dataclass(frozen=True)
class QualityValue:
    name: str
    value: float
    unit: str

    def __post_init__(self) -> None:
        _text(self.name, "quality metric name")
        _text(self.unit, "quality metric unit")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)) or not math.isfinite(float(self.value)):
            raise ValueError("quality metric value must be finite and numeric")


@dataclass(frozen=True)
class ObservationPacket:
    event_id: str
    episode_id: str
    stream_id: str
    source_id: str
    sequence: int
    modality: Modality
    source_clock_domain: str
    source_epoch: str
    event_time_ns: int
    timestamp_uncertainty_ns: int
    arrival_time_ns: int
    observation_kind: ObservationKind
    feature_schema_id: str
    feature_values: tuple[float, ...]
    feature_mask: tuple[bool, ...]
    quality_metrics: tuple[QualityValue, ...]
    calibration_ref: str
    provenance_ref: str
    payload_ref: str
    privacy_class: str = "personal"
    expires_at_ns: int | None = None

    def __post_init__(self) -> None:
        for field in ("event_id","episode_id","stream_id","source_id","source_clock_domain",
                      "source_epoch","feature_schema_id","calibration_ref","provenance_ref",
                      "payload_ref","privacy_class"):
            _text(getattr(self, field), field)
        _uint(self.sequence, "sequence")
        for field in ("event_time_ns","timestamp_uncertainty_ns","arrival_time_ns"):
            _uint(getattr(self, field), field)
        if self.event_time_ns > self.arrival_time_ns + self.timestamp_uncertainty_ns:
            raise ValueError("event time is ahead of arrival beyond clock uncertainty")
        if not isinstance(self.modality, Modality) or not isinstance(self.observation_kind, ObservationKind):
            raise ValueError("modality and observation_kind must use declared enums")
        values = _finite_tuple(self.feature_values, "feature_values")
        mask = tuple(self.feature_mask)
        if len(values) != len(mask) or any(not isinstance(x, bool) for x in mask) or not any(mask):
            raise ValueError("feature_mask must match values and include valid features")
        metrics = tuple(self.quality_metrics)
        if any(not isinstance(x, QualityValue) for x in metrics) or len({x.name for x in metrics}) != len(metrics):
            raise ValueError("quality metrics must be unique QualityValue records")
        if self.expires_at_ns is not None:
            _uint(self.expires_at_ns, "expires_at_ns", positive=True)
            if self.expires_at_ns <= self.event_time_ns:
                raise ValueError("expiry must follow event time")
        object.__setattr__(self, "feature_values", values)
        object.__setattr__(self, "feature_mask", mask)
        object.__setattr__(self, "quality_metrics", metrics)


@dataclass(frozen=True)
class ActionRecord:
    action_id: str
    episode_id: str
    sequence: int
    action_kind: ActionKind
    action_schema_id: str
    action_values: tuple[float, ...]
    created_at_ns: int
    valid_until_ns: int
    target_ref: str | None = None
    execution_receipt_ref: str | None = None
    executed_at_ns: int | None = None
    intent_ref: str | None = None

    def __post_init__(self) -> None:
        for field in ("action_id","episode_id","action_schema_id"):
            _text(getattr(self, field), field)
        _uint(self.sequence, "sequence")
        _uint(self.created_at_ns, "created_at_ns")
        _uint(self.valid_until_ns, "valid_until_ns", positive=True)
        if self.valid_until_ns <= self.created_at_ns:
            raise ValueError("action validity interval is invalid")
        if not isinstance(self.action_kind, ActionKind):
            raise ValueError("action_kind must use ActionKind")
        object.__setattr__(self, "action_values", _finite_tuple(self.action_values, "action_values"))
        for field in ("target_ref","execution_receipt_ref","intent_ref"):
            value = getattr(self, field)
            if value is not None:
                _text(value, field)
        if self.action_kind is ActionKind.EXECUTED:
            _text(self.execution_receipt_ref or "", "execution_receipt_ref")
            if self.executed_at_ns is None:
                raise ValueError("executed action requires executed_at_ns")
            _uint(self.executed_at_ns, "executed_at_ns")
            if self.executed_at_ns < self.created_at_ns:
                raise ValueError("executed_at_ns cannot precede action creation")
        elif self.execution_receipt_ref is not None or self.executed_at_ns is not None:
            raise ValueError("only executed action may carry execution receipt/time")


@dataclass(frozen=True)
class CanonicalWorldUpdate:
    update_id: str
    subject_id: str
    state_vector: tuple[float, ...]
    event_time_ns: int
    source_kind: CanonicalSourceKind
    evidence_refs: tuple[str, ...]
    calibration_refs: tuple[str, ...]
    topology_epoch: int
    relation_refs: tuple[str, ...] = ()
    verified_outcome_ref: str | None = None

    def __post_init__(self) -> None:
        _text(self.update_id, "update_id")
        _text(self.subject_id, "subject_id")
        object.__setattr__(self, "state_vector", _finite_tuple(self.state_vector, "state_vector"))
        _uint(self.event_time_ns, "event_time_ns")
        _uint(self.topology_epoch, "topology_epoch")
        if not isinstance(self.source_kind, CanonicalSourceKind):
            raise ValueError("source_kind must be an admitted canonical source")
        for field in ("evidence_refs","calibration_refs","relation_refs"):
            values = tuple(getattr(self, field))
            if len(set(values)) != len(values) or any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{field} must contain unique non-empty references")
            object.__setattr__(self, field, values)
        if not self.evidence_refs:
            raise ValueError("canonical updates require evidence references")
        if self.source_kind is CanonicalSourceKind.VERIFIED_OUTCOME:
            _text(self.verified_outcome_ref or "", "verified_outcome_ref")
        elif self.verified_outcome_ref is not None:
            raise ValueError("verified_outcome_ref only applies to verified outcomes")


@dataclass(frozen=True)
class CanonicalWorldSnapshot:
    subject_id: str
    version: int
    state_vector: tuple[float, ...]
    last_event_time_ns: int
    topology_epoch: int
    evidence_refs: tuple[str, ...]
    calibration_refs: tuple[str, ...]
    relation_refs: tuple[str, ...]
    last_update_id: str


class CanonicalWorldStateStore:
    """Versioned canonical store. PredictionRecord is not an admissible input."""

    def __init__(self, *, max_history_per_subject: int = 4096) -> None:
        _uint(max_history_per_subject, "max_history_per_subject", positive=True)
        self.max_history_per_subject = max_history_per_subject
        self._state: dict[str, CanonicalWorldSnapshot] = {}
        self._history: dict[str, list[CanonicalWorldUpdate]] = {}
        self._update_ids: dict[str, str] = {}
        self._applied_snapshots: dict[str, CanonicalWorldSnapshot] = {}
        self._lock = threading.RLock()

    def snapshot(self, subject_id: str) -> CanonicalWorldSnapshot | None:
        _text(subject_id, "subject_id")
        with self._lock:
            return self._state.get(subject_id)

    def apply(self, update: CanonicalWorldUpdate, *, expected_version: int) -> CanonicalWorldSnapshot:
        if not isinstance(update, CanonicalWorldUpdate):
            raise ValueError("only CanonicalWorldUpdate may be applied")
        _uint(expected_version, "expected_version")
        with self._lock:
            prior = self._update_ids.get(update.update_id)
            digest = repr(update)
            if prior is not None:
                if prior != digest:
                    raise ValueError("update_id reused with different content")
                snapshot = self._applied_snapshots.get(update.update_id)
                if snapshot is None:
                    raise RuntimeError("idempotent update history is inconsistent")
                return snapshot
            current = self._state.get(update.subject_id)
            version = current.version if current else 0
            if expected_version != version:
                raise RuntimeError(f"canonical state version conflict: expected {expected_version}, current {version}")
            if current is not None:
                if update.event_time_ns < current.last_event_time_ns:
                    raise ValueError("canonical event time cannot move backwards")
                if update.topology_epoch < current.topology_epoch:
                    raise ValueError("topology epoch cannot move backwards")
                if len(update.state_vector) != len(current.state_vector):
                    raise ValueError("state dimension change requires explicit schema migration")
            history = self._history.setdefault(update.subject_id, [])
            if len(history) >= self.max_history_per_subject:
                raise OverflowError("canonical state history is full")
            snapshot = CanonicalWorldSnapshot(
                update.subject_id, version + 1, update.state_vector, update.event_time_ns,
                update.topology_epoch,
                tuple(sorted(set((current.evidence_refs if current else ()) + update.evidence_refs))),
                tuple(sorted(set((current.calibration_refs if current else ()) + update.calibration_refs))),
                tuple(sorted(set((current.relation_refs if current else ()) + update.relation_refs))),
                update.update_id,
            )
            history.append(update)
            self._state[update.subject_id] = snapshot
            self._update_ids[update.update_id] = digest
            self._applied_snapshots[update.update_id] = snapshot
            return snapshot

    def history(self, subject_id: str) -> tuple[CanonicalWorldUpdate, ...]:
        _text(subject_id, "subject_id")
        with self._lock:
            return tuple(self._history.get(subject_id, ()))


@dataclass(frozen=True)
class JointCategoricalLaw:
    """Task-specific joint law over (next observation class, successor-state class)."""

    observation_classes: tuple[str, ...]
    successor_state_classes: tuple[str, ...]
    probabilities: tuple[float, ...]

    def __post_init__(self) -> None:
        obs, state = tuple(self.observation_classes), tuple(self.successor_state_classes)
        if not obs or not state or any(not isinstance(x, str) or not x.strip() for x in obs + state):
            raise ValueError("joint outcome classes must be non-empty")
        if len(set(obs)) != len(obs) or len(set(state)) != len(state):
            raise ValueError("joint outcome classes must be unique")
        probs = _finite_tuple(self.probabilities, "probabilities")
        if len(probs) != len(obs) * len(state) or any(x < 0 for x in probs):
            raise ValueError("joint probability table has invalid dimensions or values")
        if not math.isclose(sum(probs), 1.0, rel_tol=1e-6, abs_tol=1e-6):
            raise ValueError("joint probabilities must sum to one")
        object.__setattr__(self, "observation_classes", obs)
        object.__setattr__(self, "successor_state_classes", state)
        object.__setattr__(self, "probabilities", probs)

    def probability(self, observation_class: str, successor_state_class: str) -> float:
        i, j = self.observation_classes.index(observation_class), self.successor_state_classes.index(successor_state_class)
        return self.probabilities[i * len(self.successor_state_classes) + j]

    def observation_marginal(self) -> tuple[float, ...]:
        n = len(self.successor_state_classes)
        return tuple(sum(self.probabilities[i*n:(i+1)*n]) for i in range(len(self.observation_classes)))

    def successor_marginal(self) -> tuple[float, ...]:
        n, m = len(self.successor_state_classes), len(self.observation_classes)
        return tuple(sum(self.probabilities[i*n+j] for i in range(m)) for j in range(n))

    def negative_log_likelihood(self, observation_class: str, successor_state_class: str) -> float:
        return -math.log(max(self.probability(observation_class, successor_state_class), 1e-15))

    def product_of_marginals_probability(self, observation_class: str, successor_state_class: str) -> float:
        i = self.observation_classes.index(observation_class)
        j = self.successor_state_classes.index(successor_state_class)
        return self.observation_marginal()[i] * self.successor_marginal()[j]


@dataclass(frozen=True)
class HorizonForecast:
    horizon_ns: int
    predicted_latent: tuple[float, ...]
    latent_scale: tuple[float, ...]
    joint_outcome: JointCategoricalLaw | None = None

    def __post_init__(self) -> None:
        _uint(self.horizon_ns, "horizon_ns", positive=True)
        latent = _finite_tuple(self.predicted_latent, "predicted_latent")
        scale = _finite_tuple(self.latent_scale, "latent_scale")
        if len(scale) != len(latent) or any(x <= 0 for x in scale):
            raise ValueError("latent_scale must be positive and match predicted_latent")
        object.__setattr__(self, "predicted_latent", latent)
        object.__setattr__(self, "latent_scale", scale)
        if self.joint_outcome is not None and not isinstance(self.joint_outcome, JointCategoricalLaw):
            raise ValueError("joint_outcome must be JointCategoricalLaw or None")


@dataclass(frozen=True)
class PredictionRecord:
    """Immutable speculative forecast; never a canonical world-state update."""

    prediction_id: str
    model_id: str
    model_version: str
    checkpoint_sha256: str
    episode_id: str
    subject_id: str
    canonical_state_version: int
    topology_epoch: int
    generated_at_ns: int
    valid_until_ns: int
    context_evidence_refs: tuple[str, ...]
    action_condition_refs: tuple[str, ...]
    horizons: tuple[HorizonForecast, ...]
    prediction_kind: PredictionKind = PredictionKind.JOINT_OUTCOME

    def __post_init__(self) -> None:
        for field in ("prediction_id","model_id","model_version","episode_id","subject_id"):
            _text(getattr(self, field), field)
        if len(self.checkpoint_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.checkpoint_sha256):
            raise ValueError("checkpoint_sha256 must be lowercase SHA-256")
        for field in ("canonical_state_version","topology_epoch","generated_at_ns"):
            _uint(getattr(self, field), field)
        _uint(self.valid_until_ns, "valid_until_ns", positive=True)
        if self.valid_until_ns <= self.generated_at_ns:
            raise ValueError("prediction validity interval is invalid")
        for field in ("context_evidence_refs","action_condition_refs"):
            values = tuple(getattr(self, field))
            if (field == "context_evidence_refs" and not values) or len(set(values)) != len(values) or any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{field} must contain unique non-empty references")
            object.__setattr__(self, field, values)
        horizons = tuple(self.horizons)
        if not horizons or any(not isinstance(x, HorizonForecast) for x in horizons):
            raise ValueError("horizons must contain HorizonForecast records")
        values = [x.horizon_ns for x in horizons]
        if values != sorted(set(values)):
            raise ValueError("forecast horizons must be strictly increasing")
        object.__setattr__(self, "horizons", horizons)
        if not isinstance(self.prediction_kind, PredictionKind):
            raise ValueError("prediction_kind must use PredictionKind")


@dataclass(frozen=True)
class ObservedOutcome:
    outcome_id: str
    prediction_id: str
    horizon_ns: int
    observation_class: str
    successor_state_class: str
    observed_at_ns: int
    evidence_refs: tuple[str, ...]
    source_kind: CanonicalSourceKind

    def __post_init__(self) -> None:
        for field in ("outcome_id","prediction_id","observation_class","successor_state_class"):
            _text(getattr(self, field), field)
        _uint(self.horizon_ns, "horizon_ns", positive=True)
        _uint(self.observed_at_ns, "observed_at_ns")
        refs = tuple(self.evidence_refs)
        if not refs or len(set(refs)) != len(refs) or any(not x.strip() for x in refs):
            raise ValueError("observed outcome requires unique evidence references")
        if not isinstance(self.source_kind, CanonicalSourceKind):
            raise ValueError("source_kind must be canonical evidence")
        object.__setattr__(self, "evidence_refs", refs)


@dataclass(frozen=True)
class JointOutcomeScore:
    prediction_id: str
    outcome_id: str
    horizon_ns: int
    joint_nll: float
    factorized_null_nll: float
    joint_brier: float
    log_score_gain_over_factorized: float


def score_joint_outcome(prediction: PredictionRecord, outcome: ObservedOutcome) -> JointOutcomeScore:
    if prediction.prediction_id != outcome.prediction_id:
        raise ValueError("prediction/outcome identity mismatch")
    forecast = next((x for x in prediction.horizons if x.horizon_ns == outcome.horizon_ns), None)
    if forecast is None or forecast.joint_outcome is None:
        raise ValueError("prediction has no joint outcome law at requested horizon")
    law = forecast.joint_outcome
    p_joint = law.probability(outcome.observation_class, outcome.successor_state_class)
    p_null = law.product_of_marginals_probability(outcome.observation_class, outcome.successor_state_class)
    i = law.observation_classes.index(outcome.observation_class)
    j = law.successor_state_classes.index(outcome.successor_state_class)
    n_state = len(law.successor_state_classes)
    brier = sum(
        (p - (1.0 if k == i and l == j else 0.0)) ** 2
        for k in range(len(law.observation_classes))
        for l in range(n_state)
        for p in (law.probabilities[k*n_state+l],)
    )
    nll = -math.log(max(p_joint, 1e-15))
    null_nll = -math.log(max(p_null, 1e-15))
    return JointOutcomeScore(prediction.prediction_id, outcome.outcome_id, outcome.horizon_ns,
                             nll, null_nll, brier, null_nll - nll)


class PredictionLedger:
    """Append-only predictive store, strictly separate from canonical state."""

    def __init__(self, *, max_predictions: int = 100_000) -> None:
        _uint(max_predictions, "max_predictions", positive=True)
        self.max_predictions = max_predictions
        self._predictions: dict[str, PredictionRecord] = {}
        self._scores: dict[str, JointOutcomeScore] = {}
        self._outcomes: dict[str, ObservedOutcome] = {}
        self._lock = threading.RLock()

    def append(self, prediction: PredictionRecord) -> bool:
        if not isinstance(prediction, PredictionRecord):
            raise ValueError("prediction must be PredictionRecord")
        with self._lock:
            prior = self._predictions.get(prediction.prediction_id)
            if prior is not None:
                if prior != prediction:
                    raise ValueError("prediction_id reused with different content")
                return False
            if len(self._predictions) >= self.max_predictions:
                raise OverflowError("predictive ledger is full")
            self._predictions[prediction.prediction_id] = prediction
            return True

    def get(self, prediction_id: str) -> PredictionRecord:
        with self._lock:
            return self._predictions[prediction_id]

    def score(self, outcome: ObservedOutcome) -> JointOutcomeScore:
        with self._lock:
            prediction = self._predictions[outcome.prediction_id]
            prior_outcome = self._outcomes.get(outcome.outcome_id)
            if prior_outcome is not None:
                if prior_outcome != outcome:
                    raise ValueError("outcome_id reused with different content")
                return self._scores[outcome.outcome_id]
            if outcome.observed_at_ns < prediction.generated_at_ns + outcome.horizon_ns:
                raise ValueError("observed outcome precedes the requested forecast horizon")
            result = score_joint_outcome(prediction, outcome)
            self._scores[outcome.outcome_id] = result
            self._outcomes[outcome.outcome_id] = outcome
            return result


__all__ = [
    "Modality","ObservationKind","ActionKind","CanonicalSourceKind","PredictionKind",
    "QualityValue","ObservationPacket","ActionRecord","CanonicalWorldUpdate",
    "CanonicalWorldSnapshot","CanonicalWorldStateStore","JointCategoricalLaw",
    "HorizonForecast","PredictionRecord","ObservedOutcome","JointOutcomeScore",
    "score_joint_outcome","PredictionLedger",
]
