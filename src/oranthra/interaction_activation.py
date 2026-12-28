"""Independent intent/target/activation gate for ORANTHRA spatial interactions.

Returns READY_FOR_CFR only. It cannot grant provider authority, create a
confirmation receipt or execute a device operation.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum,IntEnum
import math
from types import MappingProxyType
from typing import Mapping, Sequence


class ConsequenceTier(IntEnum):
    LOW=0
    MEDIUM=1
    HIGH=2


class ActivationChannel(str,Enum):
    GESTURE="gesture"
    VOICE_CONFIRMATION="voice_confirmation"
    TOUCH="touch"
    NEURAL_EXPLICIT="neural_explicit"
    GAZE="gaze"
    CONTEXT_PREDICTION="context_prediction"


class ActivationStatus(str,Enum):
    READY_FOR_CFR="ready_for_cfr"
    TARGET_REQUIRED="target_required"
    TARGET_INVALID="target_invalid"
    TARGET_STALE="target_stale"
    ACTIVATION_MISSING="activation_missing"
    NON_ACTIVATING_CHANNEL="non_activating_channel"
    NEURAL_CALIBRATION_REQUIRED="neural_calibration_required"
    NEURAL_CONSENT_REQUIRED="neural_consent_required"
    NEURAL_FALSE_ACTIVATION_BUDGET_EXCEEDED="neural_false_activation_budget_exceeded"
    SECOND_CHANNEL_REQUIRED="second_channel_required"
    EVIDENCE_STALE="evidence_stale"
    EVIDENCE_TIME_MISMATCH="evidence_time_mismatch"
    PRINCIPAL_MISMATCH="principal_mismatch"
    INTENT_MISMATCH="intent_mismatch"
    CANDIDATE_EXPIRED="candidate_expired"
    OPERATION_RISK_MISMATCH="operation_risk_mismatch"


@dataclass(frozen=True)
class InteractionCandidate:
    candidate_id: str
    intent_id: str
    principal_id: str
    operation: str
    consequence: ConsequenceTier
    created_at_ns: int
    expires_at_ns: int
    target_ref: str|None=None
    evidence_refs: tuple[str,...]=()

    def __post_init__(self):
        for name in ("candidate_id","intent_id","principal_id","operation"):
            if not isinstance(getattr(self,name),str) or not getattr(self,name).strip():
                raise ValueError(f"{name} required")
        if not isinstance(self.consequence,ConsequenceTier):
            raise ValueError("consequence must be ConsequenceTier")
        for name in ("created_at_ns","expires_at_ns"):
            value=getattr(self,name)
            if isinstance(value,bool) or not isinstance(value,int) or value<0:
                raise ValueError(f"{name} must be non-negative")
        if self.expires_at_ns<=self.created_at_ns:
            raise ValueError("candidate expiry must follow creation")
        if self.target_ref is not None and not self.target_ref.strip():
            raise ValueError("target_ref must be non-empty or None")
        refs=tuple(self.evidence_refs)
        if len(refs)!=len(set(refs)) or any(not isinstance(x,str) or not x.strip() for x in refs):
            raise ValueError("evidence_refs must be unique non-empty references")
        object.__setattr__(self,"evidence_refs",refs)


@dataclass(frozen=True)
class TargetEvidence:
    target_ref: str
    associated_intent_id: str
    event_time_ns: int
    timestamp_uncertainty_ns: int
    valid_until_ns: int
    frame_ref: str
    calibration_ref: str
    upper_position_error_m: float
    provenance_ref: str

    def __post_init__(self):
        for name in ("target_ref","associated_intent_id","frame_ref","calibration_ref","provenance_ref"):
            if not isinstance(getattr(self,name),str) or not getattr(self,name).strip():
                raise ValueError(f"{name} required")
        for name in ("event_time_ns","timestamp_uncertainty_ns","valid_until_ns"):
            value=getattr(self,name)
            if isinstance(value,bool) or not isinstance(value,int) or value<0:
                raise ValueError(f"{name} must be non-negative")
        if self.valid_until_ns<=self.event_time_ns:
            raise ValueError("target validity must follow event time")
        if isinstance(self.upper_position_error_m,bool) or not isinstance(self.upper_position_error_m,(int,float)) or not math.isfinite(float(self.upper_position_error_m)) or self.upper_position_error_m<0:
            raise ValueError("target position error must be finite and non-negative")


@dataclass(frozen=True)
class ActivationEvidence:
    activation_id: str
    intent_id: str
    principal_id: str
    channel: ActivationChannel
    event_time_ns: int
    timestamp_uncertainty_ns: int
    valid_until_ns: int
    direct_user_input: bool
    provenance_ref: str
    neural_explicit_trigger: bool=False
    neural_calibrated: bool=False
    neural_false_activation_upper_per_hour: float|None=None
    neural_calibration_ref: str|None=None
    neural_consent_ref: str|None=None

    def __post_init__(self):
        for name in ("activation_id","intent_id","principal_id","provenance_ref"):
            if not isinstance(getattr(self,name),str) or not getattr(self,name).strip():
                raise ValueError(f"{name} required")
        if not isinstance(self.channel,ActivationChannel) or not isinstance(self.direct_user_input,bool):
            raise ValueError("channel and direct_user_input must be valid")
        for name in ("event_time_ns","timestamp_uncertainty_ns","valid_until_ns"):
            value=getattr(self,name)
            if isinstance(value,bool) or not isinstance(value,int) or value<0:
                raise ValueError(f"{name} must be non-negative")
        if self.valid_until_ns<=self.event_time_ns:
            raise ValueError("activation validity must follow event time")
        for name in ("neural_explicit_trigger","neural_calibrated"):
            if not isinstance(getattr(self,name),bool):
                raise ValueError(f"{name} must be boolean")
        if self.neural_false_activation_upper_per_hour is not None:
            value=self.neural_false_activation_upper_per_hour
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(float(value)) or value<0:
                raise ValueError("neural false-activation bound must be finite and non-negative")
        for name in ("neural_calibration_ref","neural_consent_ref"):
            value=getattr(self,name)
            if value is not None and (not isinstance(value,str) or not value.strip()):
                raise ValueError(f"{name} must be non-empty or None")


@dataclass(frozen=True)
class ActivationPolicy:
    max_event_age_ns: int=500_000_000
    max_event_skew_ns: int=80_000_000
    max_target_error_m: float=0.05
    allow_neural_low_risk: bool=False
    max_neural_false_activation_upper_per_hour: float=0.05
    require_two_physical_channels_for_high_risk: bool=True

    def __post_init__(self):
        for name in ("max_event_age_ns","max_event_skew_ns"):
            value=getattr(self,name)
            if isinstance(value,bool) or not isinstance(value,int) or value<0:
                raise ValueError(f"{name} must be non-negative")
        if not math.isfinite(self.max_target_error_m) or self.max_target_error_m<0:
            raise ValueError("max_target_error_m must be finite and non-negative")
        if not math.isfinite(self.max_neural_false_activation_upper_per_hour) or self.max_neural_false_activation_upper_per_hour<0:
            raise ValueError("neural false activation bound must be finite and non-negative")


@dataclass(frozen=True)
class OperationRiskPolicy:
    """OS-owned operation classification; unknown operations default to HIGH."""

    operation_tiers: Mapping[str, ConsequenceTier]
    unknown_operation_tier: ConsequenceTier = ConsequenceTier.HIGH

    def __post_init__(self):
        if not isinstance(self.unknown_operation_tier, ConsequenceTier):
            raise ValueError("unknown_operation_tier must use ConsequenceTier")
        copied = dict(self.operation_tiers)
        if any(not isinstance(k, str) or not k.strip() or not isinstance(v, ConsequenceTier)
               for k, v in copied.items()):
            raise ValueError("operation_tiers must map non-empty operation IDs to ConsequenceTier")
        object.__setattr__(self, "operation_tiers", MappingProxyType(copied))

    def classify(self, operation: str) -> ConsequenceTier:
        return self.operation_tiers.get(operation, self.unknown_operation_tier)


@dataclass(frozen=True)
class ActivationDecision:
    status: ActivationStatus
    candidate_id: str
    accepted_activation_ids: tuple[str,...]
    requires_cfr_confirmation: bool
    reason: str


class InteractionActivationGate:
    PHYSICAL=frozenset({
        ActivationChannel.GESTURE,ActivationChannel.VOICE_CONFIRMATION,ActivationChannel.TOUCH,
    })

    def __init__(
        self,
        policy: ActivationPolicy | None = None,
        risk_policy: OperationRiskPolicy | None = None,
    ):
        self.policy=policy or ActivationPolicy()
        self.risk_policy=risk_policy or OperationRiskPolicy({})

    def evaluate(self,candidate: InteractionCandidate,activations: Sequence[ActivationEvidence],
                 *,now_ns: int,target: TargetEvidence|None=None) -> ActivationDecision:
        if not isinstance(candidate,InteractionCandidate):
            raise ValueError("candidate must be InteractionCandidate")
        if isinstance(now_ns,bool) or not isinstance(now_ns,int) or now_ns<0:
            raise ValueError("now_ns must be non-negative")
        def deny(status,reason):
            return ActivationDecision(status,candidate.candidate_id,(),False,reason)
        if now_ns<candidate.created_at_ns or now_ns>=candidate.expires_at_ns:
            return deny(ActivationStatus.CANDIDATE_EXPIRED,"candidate outside validity interval")
        classified_risk = self.risk_policy.classify(candidate.operation)
        if candidate.consequence is not classified_risk:
            return deny(
                ActivationStatus.OPERATION_RISK_MISMATCH,
                "candidate consequence tier disagrees with the OS-owned operation risk registry",
            )
        needs_target=candidate.target_ref is not None
        if needs_target:
            if target is None:
                return deny(ActivationStatus.TARGET_REQUIRED,"gaze/SIE target evidence required")
            if target.target_ref!=candidate.target_ref or target.associated_intent_id!=candidate.intent_id:
                return deny(ActivationStatus.TARGET_INVALID,"target does not match intent/selection")
            if target.event_time_ns+target.timestamp_uncertainty_ns>now_ns or now_ns>=target.valid_until_ns:
                return deny(ActivationStatus.TARGET_STALE,"target evidence future-dated or expired")
            if now_ns-target.event_time_ns>self.policy.max_event_age_ns:
                return deny(ActivationStatus.TARGET_STALE,"target evidence too old")
            if target.upper_position_error_m>self.policy.max_target_error_m:
                return deny(ActivationStatus.TARGET_INVALID,"target position uncertainty exceeds policy")
        if not activations:
            return deny(ActivationStatus.ACTIVATION_MISSING,"no direct activation evidence")
        for item in activations:
            if not isinstance(item,ActivationEvidence):
                raise ValueError("activations must contain ActivationEvidence")
            if item.intent_id!=candidate.intent_id:
                return deny(ActivationStatus.INTENT_MISMATCH,"activation belongs to another intent")
            if item.principal_id!=candidate.principal_id:
                return deny(ActivationStatus.PRINCIPAL_MISMATCH,"activation belongs to another principal")
            if item.event_time_ns+item.timestamp_uncertainty_ns>now_ns or now_ns>=item.valid_until_ns:
                return deny(ActivationStatus.EVIDENCE_STALE,"activation is future-dated or expired")
            if now_ns-item.event_time_ns>self.policy.max_event_age_ns:
                return deny(ActivationStatus.EVIDENCE_STALE,"activation evidence is stale")
            if target is not None:
                skew=abs(target.event_time_ns-item.event_time_ns)+target.timestamp_uncertainty_ns+item.timestamp_uncertainty_ns
                if skew>self.policy.max_event_skew_ns:
                    return deny(ActivationStatus.EVIDENCE_TIME_MISMATCH,"target and activation are not synchronized")
        physical=[x for x in activations if x.channel in self.PHYSICAL and x.direct_user_input]
        neural=[x for x in activations if x.channel is ActivationChannel.NEURAL_EXPLICIT]
        valid_neural=[]
        for item in neural:
            if not item.direct_user_input or not item.neural_explicit_trigger:
                return deny(ActivationStatus.NON_ACTIVATING_CHANNEL,"generic neural inference is not a deliberate activation")
            if not item.neural_calibrated or item.neural_calibration_ref is None:
                return deny(ActivationStatus.NEURAL_CALIBRATION_REQUIRED,"neural trigger requires current calibration")
            if item.neural_consent_ref is None:
                return deny(ActivationStatus.NEURAL_CONSENT_REQUIRED,"neural trigger requires explicit user consent")
            far=item.neural_false_activation_upper_per_hour
            if far is None or far>self.policy.max_neural_false_activation_upper_per_hour:
                return deny(ActivationStatus.NEURAL_FALSE_ACTIVATION_BUDGET_EXCEEDED,"neural false-activation upper bound exceeds policy")
            valid_neural.append(item)
        if classified_risk is ConsequenceTier.LOW:
            if not physical and not (self.policy.allow_neural_low_risk and valid_neural):
                return deny(ActivationStatus.NON_ACTIVATING_CHANNEL,"low-risk command needs deliberate activation")
        elif classified_risk is ConsequenceTier.MEDIUM:
            if not physical:
                return deny(ActivationStatus.SECOND_CHANNEL_REQUIRED,"medium-consequence command needs physical confirmation")
        else:
            distinct={x.channel for x in physical}
            if not physical or (self.policy.require_two_physical_channels_for_high_risk and len(distinct)<2):
                return deny(ActivationStatus.SECOND_CHANNEL_REQUIRED,"high-consequence command needs two physical activation channels")
        accepted=tuple(sorted({x.activation_id for x in physical+valid_neural}))
        if not accepted:
            return deny(ActivationStatus.NON_ACTIVATING_CHANNEL,"gaze and contextual predictions cannot activate commands")
        return ActivationDecision(
            ActivationStatus.READY_FOR_CFR,candidate.candidate_id,accepted,
            classified_risk is ConsequenceTier.HIGH,
            "activation policy passed; CFR must still evaluate authority and confirmation",
        )


__all__=["ConsequenceTier","ActivationChannel","ActivationStatus","InteractionCandidate",
         "TargetEvidence","ActivationEvidence","ActivationPolicy","OperationRiskPolicy",
         "ActivationDecision","InteractionActivationGate"]
