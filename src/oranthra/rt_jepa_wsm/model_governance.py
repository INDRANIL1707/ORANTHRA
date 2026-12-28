"""Auditable shadow-model registry and explicit promotion/rollback gates."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import math
import threading
from types import MappingProxyType
from typing import Mapping


def _text(x: str, name: str) -> None:
    if not isinstance(x,str) or not x.strip():
        raise ValueError(f"{name} must be non-empty")


def _sha(x: str, name: str) -> None:
    if not isinstance(x,str) or len(x)!=64 or any(c not in "0123456789abcdef" for c in x):
        raise ValueError(f"{name} must be lowercase SHA-256")


class EvidenceLevel(str,Enum):
    SYNTHETIC_ONLY="synthetic_only"
    PUBLIC_HELD_OUT="public_held_out"
    PARTICIPANT_HELD_OUT="participant_held_out"
    HARDWARE_REPLAY="hardware_replay"
    PHYSICAL_MEASURED="physical_measured"


_RANK={EvidenceLevel.SYNTHETIC_ONLY:0,EvidenceLevel.PUBLIC_HELD_OUT:1,
       EvidenceLevel.PARTICIPANT_HELD_OUT:2,EvidenceLevel.HARDWARE_REPLAY:3,
       EvidenceLevel.PHYSICAL_MEASURED:4}


class CandidateState(str,Enum):
    REGISTERED="registered"
    SHADOW_EVALUATED="shadow_evaluated"
    ACTIVE="active"
    REJECTED="rejected"
    SUPERSEDED="superseded"
    ROLLED_BACK="rolled_back"


@dataclass(frozen=True)
class ModelArtifact:
    model_id: str
    model_version: str
    checkpoint_sha256: str
    architecture_sha256: str
    source_commit: str
    trained_at_ns: int
    dataset_permission_refs: tuple[str,...]
    training_run_manifest_sha256: str

    def __post_init__(self):
        for k in ("model_id","model_version","source_commit"):
            _text(getattr(self,k),k)
        for k in ("checkpoint_sha256","architecture_sha256","training_run_manifest_sha256"):
            _sha(getattr(self,k),k)
        if isinstance(self.trained_at_ns,bool) or not isinstance(self.trained_at_ns,int) or self.trained_at_ns<0:
            raise ValueError("trained_at_ns must be non-negative")
        refs=tuple(self.dataset_permission_refs)
        if not refs or len(set(refs))!=len(refs) or any(not isinstance(x,str) or not x.strip() for x in refs):
            raise ValueError("dataset permission references must be unique and non-empty")
        object.__setattr__(self,"dataset_permission_refs",refs)


@dataclass(frozen=True)
class EvaluationEvidence:
    evaluation_id: str
    candidate_sha256: str
    baseline_sha256: str
    evidence_level: EvidenceLevel
    split_manifest_sha256: str
    dataset_permission_refs: tuple[str,...]
    metrics: Mapping[str,float]
    baseline_metrics: Mapping[str,float]
    sample_count: int
    completed_at_ns: int
    result_manifest_sha256: str

    def __post_init__(self):
        _text(self.evaluation_id,"evaluation_id")
        for k in ("candidate_sha256","baseline_sha256","split_manifest_sha256","result_manifest_sha256"):
            _sha(getattr(self,k),k)
        if not isinstance(self.evidence_level,EvidenceLevel):
            raise ValueError("evidence_level must use EvidenceLevel")
        refs=tuple(self.dataset_permission_refs)
        if not refs or len(set(refs))!=len(refs) or any(not x.strip() for x in refs):
            raise ValueError("evaluation requires unique permission refs")
        if isinstance(self.sample_count,bool) or not isinstance(self.sample_count,int) or self.sample_count<1:
            raise ValueError("sample_count must be positive")
        if isinstance(self.completed_at_ns,bool) or not isinstance(self.completed_at_ns,int) or self.completed_at_ns<0:
            raise ValueError("completed_at_ns must be non-negative")
        for field in ("metrics","baseline_metrics"):
            values=dict(getattr(self,field))
            if not values:
                raise ValueError(f"{field} is required")
            for k,v in values.items():
                if not isinstance(k,str) or not k.strip() or isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(float(v)) or v<0:
                    raise ValueError(f"invalid {field}.{k}")
            object.__setattr__(self,field,MappingProxyType({k:float(v) for k,v in values.items()}))
        object.__setattr__(self,"dataset_permission_refs",refs)


@dataclass(frozen=True)
class PromotionPolicy:
    minimum_evidence_level: EvidenceLevel=EvidenceLevel.PARTICIPANT_HELD_OUT
    minimum_joint_nll_relative_gain: float=0.01
    maximum_latent_error_regression: float=0.02
    maximum_ece_regression: float=0.005
    maximum_latency_ratio: float=1.10
    maximum_energy_ratio: float=1.10
    maximum_false_activation_increase_per_hour: float=0.0
    minimum_sample_count: int=100

    def __post_init__(self):
        if not isinstance(self.minimum_evidence_level,EvidenceLevel):
            raise ValueError("minimum_evidence_level must use EvidenceLevel")
        vals=(self.minimum_joint_nll_relative_gain,self.maximum_latent_error_regression,
              self.maximum_ece_regression,self.maximum_latency_ratio,self.maximum_energy_ratio,
              self.maximum_false_activation_increase_per_hour)
        if any(not math.isfinite(x) or x<0 for x in vals):
            raise ValueError("promotion thresholds must be finite and non-negative")
        if self.maximum_latency_ratio<1 or self.maximum_energy_ratio<1:
            raise ValueError("latency/energy ratios must be >= 1")
        if isinstance(self.minimum_sample_count,bool) or not isinstance(self.minimum_sample_count,int) or self.minimum_sample_count<1:
            raise ValueError("minimum_sample_count must be positive")


@dataclass(frozen=True)
class PromotionDecision:
    accepted: bool
    candidate_id: str
    reason_codes: tuple[str,...]
    reviewer_acceptance_ref: str | None=None


@dataclass(frozen=True)
class ActiveModelRecord:
    artifact: ModelArtifact
    activated_at_ns: int
    promotion_evidence_id: str
    reviewer_acceptance_ref: str


class ModelGovernance:
    REQUIRED_METRICS=frozenset({
        "joint_nll","latent_error","ece","p95_latency_ms",
        "energy_mj_per_prediction","false_activation_per_hour",
    })

    def __init__(self,initial_active: ModelArtifact,*,activated_at_ns: int=0,
                 initial_acceptance_ref: str="bootstrap:reviewed-baseline"):
        if not isinstance(initial_active,ModelArtifact):
            raise ValueError("initial_active must be ModelArtifact")
        _text(initial_acceptance_ref,"initial_acceptance_ref")
        if isinstance(activated_at_ns,bool) or not isinstance(activated_at_ns,int) or activated_at_ns<0:
            raise ValueError("activated_at_ns must be non-negative")
        self._active=ActiveModelRecord(initial_active,activated_at_ns,"bootstrap",initial_acceptance_ref)
        self._candidates={}
        self._history=[]
        self._lock=threading.RLock()

    @property
    def active(self):
        with self._lock:
            return self._active

    def register_candidate(self,candidate_id: str,artifact: ModelArtifact) -> None:
        _text(candidate_id,"candidate_id")
        if not isinstance(artifact,ModelArtifact):
            raise ValueError("artifact must be ModelArtifact")
        with self._lock:
            if candidate_id in self._candidates:
                raise ValueError("candidate_id already exists")
            if artifact.model_id!=self._active.artifact.model_id:
                raise ValueError("candidate model family must match active model")
            if artifact.checkpoint_sha256==self._active.artifact.checkpoint_sha256:
                raise ValueError("candidate checkpoint must differ from active checkpoint")
            self._candidates[candidate_id]=(artifact,CandidateState.REGISTERED,None)

    def attach_evaluation(self,candidate_id: str,evidence: EvaluationEvidence) -> None:
        if not isinstance(evidence,EvaluationEvidence):
            raise ValueError("evidence must be EvaluationEvidence")
        with self._lock:
            artifact,state,_=self._candidates[candidate_id]
            if state not in {CandidateState.REGISTERED,CandidateState.SHADOW_EVALUATED}:
                raise RuntimeError("candidate cannot accept evaluation in current state")
            if evidence.candidate_sha256!=artifact.checkpoint_sha256:
                raise ValueError("evaluation checkpoint does not match candidate artifact")
            if evidence.baseline_sha256!=self._active.artifact.checkpoint_sha256:
                raise ValueError("evaluation baseline checkpoint does not match active model")
            if evidence.completed_at_ns<artifact.trained_at_ns:
                raise ValueError("evaluation cannot precede candidate training")
            if not set(artifact.dataset_permission_refs).issubset(evidence.dataset_permission_refs):
                raise ValueError("evaluation lacks candidate dataset permission lineage")
            self._candidates[candidate_id]=(artifact,CandidateState.SHADOW_EVALUATED,evidence)

    def evaluate_promotion(self,candidate_id: str,*,policy: PromotionPolicy,
                           reviewer_acceptance_ref: str | None=None) -> PromotionDecision:
        if not isinstance(policy,PromotionPolicy):
            raise ValueError("policy must be PromotionPolicy")
        with self._lock:
            artifact,state,evidence=self._candidates[candidate_id]
            reasons=[]
            if state is not CandidateState.SHADOW_EVALUATED or evidence is None:
                reasons.append("candidate_not_shadow_evaluated")
            else:
                if evidence.baseline_sha256!=self._active.artifact.checkpoint_sha256:
                    reasons.append("baseline_checkpoint_changed_after_evaluation")
                if _RANK[evidence.evidence_level]<_RANK[policy.minimum_evidence_level]:
                    reasons.append("evidence_level_below_promotion_threshold")
                if evidence.sample_count<policy.minimum_sample_count:
                    reasons.append("held_out_sample_count_too_small")
                missing=self.REQUIRED_METRICS-set(evidence.metrics)
                missing_base=self.REQUIRED_METRICS-set(evidence.baseline_metrics)
                if missing or missing_base:
                    reasons.append("required_metrics_missing")
                else:
                    m,b=evidence.metrics,evidence.baseline_metrics
                    if b["joint_nll"]<=0 or m["joint_nll"]>=b["joint_nll"]*(1-policy.minimum_joint_nll_relative_gain):
                        reasons.append("joint_nll_improvement_insufficient")
                    if m["latent_error"]>b["latent_error"]*(1+policy.maximum_latent_error_regression):
                        reasons.append("latent_error_regression_exceeded")
                    if m["ece"]>b["ece"]+policy.maximum_ece_regression:
                        reasons.append("calibration_regression_exceeded")
                    if m["p95_latency_ms"]>b["p95_latency_ms"]*policy.maximum_latency_ratio:
                        reasons.append("latency_regression_exceeded")
                    if m["energy_mj_per_prediction"]>b["energy_mj_per_prediction"]*policy.maximum_energy_ratio:
                        reasons.append("energy_regression_exceeded")
                    if m["false_activation_per_hour"]>b["false_activation_per_hour"]+policy.maximum_false_activation_increase_per_hour:
                        reasons.append("false_activation_regression_exceeded")
            if reviewer_acceptance_ref is None or not reviewer_acceptance_ref.strip():
                reasons.append("explicit_reviewer_acceptance_required")
            return PromotionDecision(not reasons,candidate_id,tuple(reasons),reviewer_acceptance_ref)

    def promote(self,candidate_id: str,*,policy: PromotionPolicy,
                reviewer_acceptance_ref: str,now_ns: int) -> ActiveModelRecord:
        _text(reviewer_acceptance_ref,"reviewer_acceptance_ref")
        if isinstance(now_ns,bool) or not isinstance(now_ns,int) or now_ns<0:
            raise ValueError("now_ns must be non-negative")
        decision=self.evaluate_promotion(candidate_id,policy=policy,
                                         reviewer_acceptance_ref=reviewer_acceptance_ref)
        if not decision.accepted:
            raise PermissionError(f"candidate promotion rejected: {decision.reason_codes}")
        with self._lock:
            artifact,_,evidence=self._candidates[candidate_id]
            assert evidence is not None
            self._history.append(self._active)
            self._active=ActiveModelRecord(artifact,now_ns,evidence.evaluation_id,reviewer_acceptance_ref)
            self._candidates[candidate_id]=(artifact,CandidateState.ACTIVE,evidence)
            return self._active

    def rollback(self,*,reviewer_acceptance_ref: str,now_ns: int) -> ActiveModelRecord:
        _text(reviewer_acceptance_ref,"reviewer_acceptance_ref")
        if isinstance(now_ns,bool) or not isinstance(now_ns,int) or now_ns<0:
            raise ValueError("now_ns must be non-negative")
        with self._lock:
            if not self._history:
                raise RuntimeError("no previous known-good model is available")
            previous=self._history.pop()
            current=self._active
            self._active=ActiveModelRecord(previous.artifact,now_ns,
                "rollback:"+current.promotion_evidence_id,reviewer_acceptance_ref)
            for key,(artifact,state,evidence) in tuple(self._candidates.items()):
                if artifact.checkpoint_sha256==current.artifact.checkpoint_sha256 and state is CandidateState.ACTIVE:
                    self._candidates[key]=(artifact,CandidateState.ROLLED_BACK,evidence)
            return self._active

    def candidate_state(self,candidate_id: str) -> CandidateState:
        with self._lock:
            return self._candidates[candidate_id][1]


__all__=["EvidenceLevel","CandidateState","ModelArtifact","EvaluationEvidence",
         "PromotionPolicy","PromotionDecision","ActiveModelRecord","ModelGovernance"]
