"""Prediction residual monitoring and bounded epistemic diagnosis proposals.

Discrepancy means a forecast failed. It is not proof that the model family or
representation is defective. This module proposes checks; it never rewrites
models or selects/executes physical actions.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import math
import threading


class DiagnosisKind(str, Enum):
    SENSOR_OR_TIMING="sensor_or_timing"
    PARAMETER_MISMATCH="parameter_mismatch"
    DYNAMICS_MODEL_MISMATCH="dynamics_model_mismatch"
    ABSTRACTION_MISMATCH="abstraction_mismatch"
    REPRESENTATION_MISMATCH="representation_mismatch"
    INSUFFICIENT_OBSERVATION="insufficient_observation"
    QUESTION_OR_INTERVENTION_MISMATCH="question_or_intervention_mismatch"
    UNKNOWN="unknown"


@dataclass(frozen=True)
class ResidualRecord:
    residual_id: str
    prediction_id: str
    episode_id: str
    horizon_ns: int
    event_time_ns: int
    metric_name: str
    metric_value: float
    calibration_limit: float
    sensor_quality_valid: bool
    timing_valid: bool
    action_execution_verified: bool
    topology_epoch_matches: bool
    evidence_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("residual_id","prediction_id","episode_id","metric_name"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        for name in ("horizon_ns","event_time_ns"):
            if isinstance(getattr(self, name), bool) or getattr(self, name) < 0:
                raise ValueError(f"{name} must be non-negative")
        for name in ("metric_value","calibration_limit"):
            value=getattr(self,name)
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and non-negative")
        if not self.evidence_refs or len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("residual requires unique evidence references")


@dataclass(frozen=True)
class DiagnosisProposal:
    residual_id: str
    diagnoses: tuple[tuple[DiagnosisKind, float], ...]
    recommended_checks: tuple[str, ...]
    structural_revision_allowed: bool
    reason: str

    def __post_init__(self) -> None:
        if not self.residual_id.strip() or not self.reason.strip() or not self.diagnoses:
            raise ValueError("diagnosis requires residual, hypotheses and reason")
        if any(not isinstance(k, DiagnosisKind) or not math.isfinite(p) or p < 0 for k,p in self.diagnoses):
            raise ValueError("invalid diagnosis weights")
        if not math.isclose(sum(p for _,p in self.diagnoses),1.0,rel_tol=1e-6,abs_tol=1e-6):
            raise ValueError("diagnosis weights must sum to one")
        if self.structural_revision_allowed:
            raise ValueError("a diagnosis proposal cannot authorize structural revision")


class DiscrepancyMonitor:
    """Persistence monitor keyed by model and horizon, with conservative diagnosis."""

    def __init__(self, *, min_samples: int = 8, persistence_ratio: float = 0.6) -> None:
        if min_samples < 1 or not 0.0 < persistence_ratio <= 1.0:
            raise ValueError("invalid persistence gate")
        self.min_samples, self.persistence_ratio = min_samples, persistence_ratio
        self._residuals: dict[tuple[str,int], list[float]] = {}
        self._lock = threading.RLock()

    def observe(self, *, model_id: str, residual: ResidualRecord) -> DiagnosisProposal:
        if not model_id.strip() or not isinstance(residual, ResidualRecord):
            raise ValueError("model_id and ResidualRecord are required")
        key=(model_id,residual.horizon_ns)
        with self._lock:
            values=self._residuals.setdefault(key,[])
            values.append(residual.metric_value)
            if len(values)>512:
                del values[:-512]
            recent=values[-self.min_samples:]
            persistent=(len(recent)>=self.min_samples and
                        sum(v>residual.calibration_limit for v in recent)/len(recent)>=self.persistence_ratio)
        if not residual.sensor_quality_valid or not residual.timing_valid:
            diagnoses=((DiagnosisKind.SENSOR_OR_TIMING,0.8),(DiagnosisKind.INSUFFICIENT_OBSERVATION,0.15),(DiagnosisKind.UNKNOWN,0.05))
            checks=("inspect_source_quality_and_clock_mapping","check_calibration_epoch_and_sensor_dropout")
            reason="sensor/timing quality prevents a model-family conclusion"
        elif not residual.action_execution_verified:
            diagnoses=((DiagnosisKind.QUESTION_OR_INTERVENTION_MISMATCH,0.65),(DiagnosisKind.UNKNOWN,0.35))
            checks=("reconcile_action_request_and_execution_receipt","verify action event-time alignment")
            reason="candidate action was not verified as the action that occurred"
        elif not residual.topology_epoch_matches:
            diagnoses=((DiagnosisKind.ABSTRACTION_MISMATCH,0.55),(DiagnosisKind.DYNAMICS_MODEL_MISMATCH,0.25),(DiagnosisKind.UNKNOWN,0.20))
            checks=("inspect_relation_topology_epoch","rebuild state with current relation dependencies")
            reason="prediction and observation use different topology epochs"
        elif persistent:
            diagnoses=((DiagnosisKind.DYNAMICS_MODEL_MISMATCH,0.50),(DiagnosisKind.PARAMETER_MISMATCH,0.30),(DiagnosisKind.UNKNOWN,0.20))
            checks=("run_parameter_identification_probe","compare action-conditioned and passive baselines","evaluate a shadow dynamics component")
            reason="persistent residual supports further tests, not automatic model replacement"
        elif residual.metric_value > residual.calibration_limit:
            diagnoses=((DiagnosisKind.INSUFFICIENT_OBSERVATION,0.55),(DiagnosisKind.UNKNOWN,0.45))
            checks=("collect_a_discriminating_observation","check_occlusion_and_missing_modalities")
            reason="one residual is insufficient to classify structural failure"
        else:
            diagnoses=((DiagnosisKind.UNKNOWN,0.7),(DiagnosisKind.PARAMETER_MISMATCH,0.3))
            checks=("continue_monitoring_under_held_out_conditions",)
            reason="residual is within the registered calibration envelope"
        return DiagnosisProposal(residual.residual_id,diagnoses,checks,False,reason)


__all__=["DiagnosisKind","ResidualRecord","DiagnosisProposal","DiscrepancyMonitor"]
