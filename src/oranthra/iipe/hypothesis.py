"""Non-authoritative IIPE to OS intent-hypothesis adapter.

This adapter serializes a shadow interaction hypothesis to the language-neutral
os.intent-hypothesis.v1 contract. It cannot create OS evidence, command requests,
capabilities, permits or provider operations. The OS must independently evaluate
current command/target/activation evidence through IntentArbiter and its authority
pipeline.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from .streaming import IIPEEventAssessment


class HypothesisStatus(str, Enum):
    NEEDS_DISAMBIGUATION = "needs_disambiguation"
    ABSTAINED = "abstained"
    EXPIRED = "expired"


@dataclass(frozen=True)
class IIPEIntentBinding:
    """Reviewed semantic label mapping, not a capability or execution binding."""

    label: str
    goal: str
    action: str

    def __post_init__(self) -> None:
        for name in ("label", "goal", "action"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")


@dataclass(frozen=True)
class IIPEIntentHypothesis:
    intent_id: str
    candidate_id: str
    goal: str
    action: str | None
    target_ref: str | None
    evidence_refs: tuple[str, ...]
    component_id: str
    model_version: str
    run_id: str
    created_at_ns: int
    expires_at_ns: int
    status: HypothesisStatus
    reason_codes: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in (
            "intent_id", "candidate_id", "goal", "component_id",
            "model_version", "run_id",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        for name in ("created_at_ns", "expires_at_ns"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.expires_at_ns <= 0:
            raise ValueError("expires_at_ns must be positive")
        if self.action is not None and (not isinstance(self.action, str) or not self.action.strip()):
            raise ValueError("action must be non-empty or None")
        if self.target_ref is not None and (
            not isinstance(self.target_ref, str) or not self.target_ref.strip()
        ):
            raise ValueError("target_ref must be non-empty or None")
        if not isinstance(self.status, HypothesisStatus):
            raise ValueError("status must be HypothesisStatus")
        if not self.evidence_refs or len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("evidence_refs must be non-empty and unique")
        if any(not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs):
            raise ValueError("evidence_refs must contain non-empty strings")
        if len(set(self.reason_codes)) != len(self.reason_codes):
            raise ValueError("reason_codes must be unique")
        if any(not isinstance(code, str) or not code.strip() for code in self.reason_codes):
            raise ValueError("reason_codes must contain non-empty strings")

    def to_dict(self) -> dict[str, object]:
        """Serialize exactly the OS intent-hypothesis v1 fields.

        risk is deliberately unclassified and parameters are empty. A hypothesis
        is not an authorization decision or a command request.
        """
        return {
            "schema_version": "os.intent-hypothesis.v1",
            "intent_id": self.intent_id,
            "candidate_id": self.candidate_id,
            "parent_intent_id": None,
            "goal": self.goal,
            "action": self.action,
            "target_ref": self.target_ref,
            "parameters": {},
            "evidence_refs": list(self.evidence_refs),
            "producer": {
                "layer": "interaction_model",
                "component_id": self.component_id,
                "version": self.model_version,
                "run_id": self.run_id,
            },
            "created_at_ns": self.created_at_ns,
            "expires_at_ns": self.expires_at_ns,
            "risk": "unclassified",
            "status": self.status.value,
            "reason_codes": list(self.reason_codes),
        }


class IIPEIntentHypothesisAdapter:
    """Maps model labels to semantic proposal labels without setting authority."""

    COMPONENT_ID = "oranthra.iipe"

    def __init__(
        self,
        intent_bindings: Mapping[str, IIPEIntentBinding],
        *,
        target_refs: Mapping[str, str],
        no_intent_label: str = "NO_INTENT",
        no_target_label: str = "NO_TARGET",
    ) -> None:
        if not isinstance(intent_bindings, Mapping):
            raise ValueError("intent_bindings must be a mapping")
        copied: dict[str, IIPEIntentBinding] = {}
        for label, binding in intent_bindings.items():
            if not isinstance(label, str) or not label.strip():
                raise ValueError("intent binding keys must be non-empty strings")
            if not isinstance(binding, IIPEIntentBinding) or binding.label != label:
                raise ValueError("intent binding keys must match IIPEIntentBinding.label")
            copied[label] = binding
        if not isinstance(target_refs, Mapping):
            raise ValueError("target_refs must be a mapping")
        targets: dict[str, str] = {}
        for label, target_ref in target_refs.items():
            if (
                not isinstance(label, str) or not label.strip()
                or not isinstance(target_ref, str) or not target_ref.strip()
            ):
                raise ValueError("target_refs must map non-empty labels to semantic target references")
            targets[label] = target_ref
        if no_intent_label in copied:
            raise ValueError("NO_INTENT must not be bound to an action")
        if no_target_label in targets:
            raise ValueError("NO_TARGET must not be bound to a semantic target")
        self._intent_bindings = MappingProxyType(copied)
        self._target_refs = MappingProxyType(targets)
        self.no_intent_label = no_intent_label
        self.no_target_label = no_target_label

    def adapt(
        self,
        assessment: IIPEEventAssessment,
        *,
        run_id: str,
        now_ns: int,
    ) -> IIPEIntentHypothesis:
        if not isinstance(assessment, IIPEEventAssessment):
            raise ValueError("assessment must be IIPEEventAssessment")
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("run_id must be non-empty")
        if isinstance(now_ns, bool) or not isinstance(now_ns, int) or now_ns < 0:
            raise ValueError("now_ns must be a non-negative integer")
        reasons = [
            "model_scores_uncalibrated",
            "shadow_only_no_authority",
            "independent_os_evidence_and_authorization_required",
        ]
        binding = self._intent_bindings.get(assessment.top_intent_label)
        target_ref = None
        if assessment.top_target_label != self.no_target_label:
            target_ref = self._target_refs.get(assessment.top_target_label)
            if target_ref is None:
                reasons.append("target_label_unmapped")

        if now_ns >= assessment.expires_at_ns:
            status = HypothesisStatus.EXPIRED
            goal = "Expired interaction hypothesis"
            action = None
            target_ref = None
            reasons = ["assessment_expired", "no_authority"]
        elif assessment.top_intent_label == self.no_intent_label:
            status = HypothesisStatus.ABSTAINED
            goal = "No interaction command proposed"
            action = None
            target_ref = None
            reasons.append("model_top_label_is_no_intent")
        elif binding is None:
            status = HypothesisStatus.ABSTAINED
            goal = "Unmapped interaction label"
            action = None
            target_ref = None
            reasons.append("intent_label_unmapped")
        else:
            status = HypothesisStatus.NEEDS_DISAMBIGUATION
            goal = binding.goal
            action = binding.action
            reasons.append("clarification_required_before_os_assessment")

        return IIPEIntentHypothesis(
            intent_id=assessment.assessment_id,
            candidate_id=assessment.candidate_id,
            goal=goal,
            action=action,
            target_ref=target_ref,
            evidence_refs=assessment.evidence_refs,
            component_id=self.COMPONENT_ID,
            model_version=assessment.model_version,
            run_id=run_id,
            created_at_ns=assessment.created_at_ns,
            expires_at_ns=assessment.expires_at_ns,
            status=status,
            reason_codes=tuple(dict.fromkeys(reasons)),
        )


__all__ = [
    "HypothesisStatus",
    "IIPEIntentBinding",
    "IIPEIntentHypothesis",
    "IIPEIntentHypothesisAdapter",
]
