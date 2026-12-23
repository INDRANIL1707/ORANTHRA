"""Evidence-first intent assessment and interaction-state reference for ORANTHRA.

This module is deliberately side-effect free. It converts time-bounded, provenance-
carrying evidence into an assessment for the OS authority boundary; it does not
create permits, perform provider calls, infer consent, or execute device actions.
The default posture is to preserve ambiguity and require a later policy decision.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
import threading
from types import MappingProxyType
from typing import Iterable, Mapping


def _required_text(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


def _non_negative_int(value: int, field_name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{field_name} must be a non-negative integer")


class EvidenceRole(str, Enum):
    COMMAND = "command"
    TARGET = "target"
    ACTIVATION = "activation"
    CONTEXT = "context"
    NEURAL_EVIDENCE = "neural_evidence"


class EvidenceQuality(str, Enum):
    VALID = "valid"
    DEGRADED = "degraded"
    INVALID = "invalid"


class AssessmentStatus(str, Enum):
    READY_FOR_AUTHORITY = "ready_for_authority"
    NEEDS_DISAMBIGUATION = "needs_disambiguation"
    INCOMPLETE = "incomplete"
    ABSTAIN = "abstain"


@dataclass(frozen=True)
class IntentEvidence:
    """One attributed evidence item; it is not an intent or permission by itself.

    observed_at_ns is in the host-monotonic domain. timestamp_uncertainty_ns
    widens its event-time interval, so temporal gates account for clock uncertainty.
    A target's frame and calibration epoch must be treated as a pair: this module
    never invents a transform or fuses mismatched frames.
    """

    evidence_id: str
    event_id: str
    source_id: str
    channel: str
    candidate_id: str
    role: EvidenceRole
    observed_at_ns: int
    timestamp_uncertainty_ns: int
    valid_for_ns: int
    quality: EvidenceQuality
    confidence: float
    provenance_ref: str
    action: str | None = None
    target_id: str | None = None
    frame_id: str | None = None
    calibration_epoch: str | None = None
    is_direct_user_input: bool = False

    def __post_init__(self) -> None:
        for name in ("evidence_id", "event_id", "source_id", "channel", "candidate_id", "provenance_ref"):
            _required_text(getattr(self, name), name)
        _non_negative_int(self.observed_at_ns, "observed_at_ns")
        _non_negative_int(self.timestamp_uncertainty_ns, "timestamp_uncertainty_ns")
        if isinstance(self.valid_for_ns, bool) or not isinstance(self.valid_for_ns, int) or self.valid_for_ns <= 0:
            raise ValueError("valid_for_ns must be a positive integer")
        if not isinstance(self.role, EvidenceRole) or not isinstance(self.quality, EvidenceQuality):
            raise ValueError("role and quality must use declared enum values")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)):
            raise ValueError("confidence must be numeric")
        if not math.isfinite(float(self.confidence)) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be finite and in [0, 1]")
        if not isinstance(self.is_direct_user_input, bool):
            raise ValueError("is_direct_user_input must be boolean")
        if self.action is not None:
            _required_text(self.action, "action")
        if self.target_id is not None:
            _required_text(self.target_id, "target_id")
        if self.frame_id is not None:
            _required_text(self.frame_id, "frame_id")
        if self.calibration_epoch is not None:
            _required_text(self.calibration_epoch, "calibration_epoch")
        if (self.frame_id is None) != (self.calibration_epoch is None):
            raise ValueError("frame_id and calibration_epoch must be supplied together")
        if self.role is EvidenceRole.COMMAND and self.action is None:
            raise ValueError("command evidence requires an action")
        if self.role is EvidenceRole.TARGET and self.target_id is None:
            raise ValueError("target evidence requires a stable target_id")
        if self.role is EvidenceRole.ACTIVATION and not self.is_direct_user_input:
            raise ValueError("activation evidence must be attributed to direct user input")

    @property
    def interval_start_ns(self) -> int:
        return max(0, self.observed_at_ns - self.timestamp_uncertainty_ns)

    @property
    def interval_end_ns(self) -> int:
        return self.observed_at_ns + self.timestamp_uncertainty_ns

    @property
    def fingerprint(self) -> tuple[object, ...]:
        """Stable in-process identity tuple used to detect event-ID reuse conflicts."""
        return tuple(getattr(self, field) for field in self.__dataclass_fields__)

    def to_dict(self) -> dict[str, object]:
        """Serialize to the language-neutral v1 contract, including explicit nulls."""
        return {
            "schema_version": "os.intent-evidence.v1",
            "evidence_id": self.evidence_id,
            "event_id": self.event_id,
            "source_id": self.source_id,
            "channel": self.channel,
            "candidate_id": self.candidate_id,
            "role": self.role.value,
            "observed_at_ns": self.observed_at_ns,
            "timestamp_uncertainty_ns": self.timestamp_uncertainty_ns,
            "valid_for_ns": self.valid_for_ns,
            "quality": self.quality.value,
            "confidence": float(self.confidence),
            "provenance_ref": self.provenance_ref,
            "action": self.action,
            "target_id": self.target_id,
            "frame_id": self.frame_id,
            "calibration_epoch": self.calibration_epoch,
            "is_direct_user_input": self.is_direct_user_input,
        }


@dataclass(frozen=True)
class IntentPolicy:
    """Deployment-owned evidence gates, not universal product defaults."""

    required_roles: frozenset[EvidenceRole]
    max_temporal_skew_ns: int
    max_evidence_age_ns: int
    min_confidence_by_role: Mapping[EvidenceRole, float]
    min_independent_channels: int
    allow_degraded_evidence: bool = False

    def __post_init__(self) -> None:
        if not self.required_roles or any(not isinstance(r, EvidenceRole) for r in self.required_roles):
            raise ValueError("required_roles must be a non-empty set of EvidenceRole values")
        if EvidenceRole.COMMAND not in self.required_roles:
            raise ValueError("command evidence must be a required role for intent assessment")
        _non_negative_int(self.max_temporal_skew_ns, "max_temporal_skew_ns")
        if isinstance(self.max_evidence_age_ns, bool) or not isinstance(self.max_evidence_age_ns, int) or self.max_evidence_age_ns <= 0:
            raise ValueError("max_evidence_age_ns must be a positive integer")
        if isinstance(self.min_independent_channels, bool) or not isinstance(self.min_independent_channels, int) or self.min_independent_channels < 1:
            raise ValueError("min_independent_channels must be a positive integer")
        if not isinstance(self.allow_degraded_evidence, bool):
            raise ValueError("allow_degraded_evidence must be boolean")
        thresholds = dict(self.min_confidence_by_role)
        if any(not isinstance(role, EvidenceRole) for role in thresholds):
            raise ValueError("confidence thresholds must be keyed by EvidenceRole")
        missing = self.required_roles.difference(thresholds)
        if missing:
            raise ValueError("each required role needs an explicit confidence threshold")
        for role, value in thresholds.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or not 0.0 <= value <= 1.0:
                raise ValueError(f"confidence threshold for {role.value} must be finite and in [0, 1]")
        object.__setattr__(self, "min_confidence_by_role", MappingProxyType(thresholds))


@dataclass(frozen=True)
class IntentAssessment:
    candidate_id: str
    status: AssessmentStatus
    action: str | None
    target_id: str | None
    supporting_event_ids: tuple[str, ...]
    supporting_channels: tuple[str, ...]
    reasons: tuple[str, ...]
    event_interval_ns: tuple[int, int] | None
    supporting_evidence_ids: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        """Serialize an assessment; readiness is explicitly not execution authority."""
        return {
            "schema_version": "os.intent-assessment.v1",
            "candidate_id": self.candidate_id,
            "assessment_status": self.status.value,
            "action": self.action,
            "target_id": self.target_id,
            "supporting_event_ids": list(self.supporting_event_ids),
            "supporting_evidence_ids": list(self.supporting_evidence_ids),
            "supporting_channels": list(self.supporting_channels),
            "reason_codes": list(self.reasons),
            "event_interval_ns": list(self.event_interval_ns) if self.event_interval_ns is not None else None,
        }


class IntentArbiter:
    """Deterministic evidence gate with explicit abstention and competition handling."""

    _ACTION_ROLES = frozenset({EvidenceRole.COMMAND, EvidenceRole.TARGET, EvidenceRole.ACTIVATION})

    @staticmethod
    def _usable(e: IntentEvidence, *, now_ns: int, policy: IntentPolicy) -> tuple[bool, str | None]:
        if e.quality is EvidenceQuality.INVALID:
            return False, "invalid_quality"
        if e.quality is EvidenceQuality.DEGRADED and not policy.allow_degraded_evidence:
            return False, "degraded_quality_not_allowed"
        if e.interval_start_ns > now_ns:
            return False, "future_evidence"
        if now_ns - e.interval_start_ns >= policy.max_evidence_age_ns:
            return False, "stale_evidence"
        if now_ns >= e.observed_at_ns + e.valid_for_ns:
            return False, "expired_evidence"
        threshold = policy.min_confidence_by_role.get(e.role, 0.0)
        if e.confidence < threshold:
            return False, "below_role_confidence_threshold"
        return True, None

    @classmethod
    def _assess_candidate(cls, candidate_id: str, evidence: list[IntentEvidence], *, now_ns: int,
                          policy: IntentPolicy) -> IntentAssessment:
        reason_set: set[str] = set()
        usable: list[IntentEvidence] = []
        for item in evidence:
            ok, reason = cls._usable(item, now_ns=now_ns, policy=policy)
            if ok:
                usable.append(item)
            elif reason:
                reason_set.add(reason)
        if not usable:
            reason_set.add("no_usable_evidence")
            return IntentAssessment(candidate_id, AssessmentStatus.ABSTAIN, None, None, (), (),
                                    tuple(sorted(reason_set)), None)

        command_items = [e for e in usable if e.role is EvidenceRole.COMMAND]
        target_items = [e for e in usable if e.role is EvidenceRole.TARGET]
        actions = {e.action for e in command_items if e.action is not None}
        targets = {e.target_id for e in target_items if e.target_id is not None}
        frame_bindings = {
            (e.frame_id, e.calibration_epoch)
            for e in target_items
            if e.frame_id is not None and e.calibration_epoch is not None
        }
        if len(actions) > 1:
            reason_set.add("conflicting_actions")
        if len(targets) > 1:
            reason_set.add("conflicting_targets")
        if len(frame_bindings) > 1:
            # A changed calibration epoch may change the meaning of a frame label.
            reason_set.add("unmapped_target_frame_mismatch")
        if reason_set.intersection({"conflicting_actions", "conflicting_targets", "unmapped_target_frame_mismatch"}):
            status = AssessmentStatus.NEEDS_DISAMBIGUATION
        else:
            status = AssessmentStatus.READY_FOR_AUTHORITY

        causal_items = [e for e in usable if e.role in cls._ACTION_ROLES or e.role in policy.required_roles]
        if causal_items:
            interval = (min(e.interval_start_ns for e in causal_items), max(e.interval_end_ns for e in causal_items))
            if interval[1] - interval[0] > policy.max_temporal_skew_ns:
                reason_set.add("temporal_skew_exceeded")
                status = AssessmentStatus.ABSTAIN
        else:
            interval = (min(e.interval_start_ns for e in usable), max(e.interval_end_ns for e in usable))

        available_roles = {e.role for e in usable}
        missing = policy.required_roles.difference(available_roles)
        if missing and status not in {AssessmentStatus.NEEDS_DISAMBIGUATION, AssessmentStatus.ABSTAIN}:
            reason_set.add("missing_required_roles:" + ",".join(sorted(r.value for r in missing)))
            status = AssessmentStatus.INCOMPLETE

        qualifying_channels = {e.channel for e in usable if e.role in policy.required_roles}
        if len(qualifying_channels) < policy.min_independent_channels and status not in {AssessmentStatus.NEEDS_DISAMBIGUATION, AssessmentStatus.ABSTAIN}:
            reason_set.add("insufficient_independent_channels")
            status = AssessmentStatus.INCOMPLETE

        if status is AssessmentStatus.READY_FOR_AUTHORITY:
            reason_set.add("authority_gate_required")
        action = next(iter(actions)) if len(actions) == 1 else None
        target = next(iter(targets)) if len(targets) == 1 else None
        return IntentAssessment(
            candidate_id=candidate_id,
            status=status,
            action=action,
            target_id=target,
            supporting_event_ids=tuple(sorted({e.event_id for e in usable})),
            supporting_channels=tuple(sorted({e.channel for e in usable})),
            reasons=tuple(sorted(reason_set)),
            event_interval_ns=interval,
            supporting_evidence_ids=tuple(sorted({e.evidence_id for e in usable})),
        )

    @classmethod
    def assess_many(cls, evidence: Iterable[IntentEvidence], *, now_ns: int,
                    policy: IntentPolicy) -> tuple[IntentAssessment, ...]:
        _non_negative_int(now_ns, "now_ns")
        unique: dict[str, IntentEvidence] = {}
        for item in evidence:
            if not isinstance(item, IntentEvidence):
                raise ValueError("evidence items must be IntentEvidence instances")
            previous = unique.get(item.evidence_id)
            if previous is not None and previous.fingerprint != item.fingerprint:
                return (IntentAssessment("__evidence_conflict__", AssessmentStatus.ABSTAIN, None, None, (), (),
                                         ("evidence_id_reused_with_different_content",), None),)
            unique[item.evidence_id] = item
        if not unique:
            return (IntentAssessment("__empty__", AssessmentStatus.ABSTAIN, None, None, (), (),
                                     ("no_evidence",), None),)
        grouped: dict[str, list[IntentEvidence]] = {}
        for item in unique.values():
            grouped.setdefault(item.candidate_id, []).append(item)
        assessments = [cls._assess_candidate(cid, items, now_ns=now_ns, policy=policy)
                       for cid, items in sorted(grouped.items())]
        ready = [a for a in assessments if a.status is AssessmentStatus.READY_FOR_AUTHORITY]
        semantic_pairs = {(a.action, a.target_id) for a in ready}
        if len(ready) > 1 and len(semantic_pairs) > 1:
            contested = {a.candidate_id for a in ready}
            assessments = [
                IntentAssessment(a.candidate_id, AssessmentStatus.NEEDS_DISAMBIGUATION, a.action, a.target_id,
                                 a.supporting_event_ids, a.supporting_channels,
                                 tuple(sorted(set(a.reasons).union({"multiple_competing_hypotheses"}))),
                                 a.event_interval_ns, a.supporting_evidence_ids)
                if a.candidate_id in contested else a for a in assessments
            ]
        return tuple(assessments)

    @classmethod
    def assess(cls, evidence: Iterable[IntentEvidence], *, now_ns: int,
               policy: IntentPolicy) -> IntentAssessment:
        items = list(evidence)
        if any(not isinstance(item, IntentEvidence) for item in items):
            raise ValueError("evidence items must be IntentEvidence instances")
        candidate_ids = {item.candidate_id for item in items}
        if len(candidate_ids) > 1:
            raise ValueError("assess accepts a single candidate; use assess_many for competing hypotheses")
        results = cls.assess_many(items, now_ns=now_ns, policy=policy)
        return results[0]


class ExperienceState(str, Enum):
    IDLE = "idle"
    ATTENTION_CANDIDATE = "attention_candidate"
    INTENT_CANDIDATE = "intent_candidate"
    CLARIFICATION_REQUIRED = "clarification_required"
    PREVIEWED = "previewed"
    AWAITING_AUTHORITY = "awaiting_authority"
    EXECUTING = "executing"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"
    UNKNOWN = "unknown"
    CANCELLED = "cancelled"


class ConcurrentTransitionError(RuntimeError):
    """A stale writer attempted to overwrite a newer interaction state."""


@dataclass(frozen=True)
class ExperienceTransition:
    previous_state: ExperienceState
    state: ExperienceState
    version: int
    intent_id: str | None
    target_id: str | None
    updated_at_ns: int
    reason: str
    evidence_ref: str | None

    def to_dict(self) -> dict[str, object]:
        """Serialize the user-visible interaction state; providers must not infer success from it."""
        return {
            "schema_version": "os.experience-state.v1",
            "state": self.state.value,
            "previous_state": self.previous_state.value,
            "state_version": self.version,
            "intent_id": self.intent_id,
            "target_id": self.target_id,
            "updated_at_ns": self.updated_at_ns,
            "reason": self.reason,
            "evidence_ref": self.evidence_ref,
        }


class ExperienceStateMachine:
    """Versioned UX state machine; status feedback is separate from execution truth."""

    _TRANSITIONS: Mapping[ExperienceState, frozenset[ExperienceState]] = {
        ExperienceState.IDLE: frozenset({ExperienceState.ATTENTION_CANDIDATE}),
        ExperienceState.ATTENTION_CANDIDATE: frozenset({ExperienceState.INTENT_CANDIDATE, ExperienceState.IDLE, ExperienceState.CANCELLED}),
        ExperienceState.INTENT_CANDIDATE: frozenset({ExperienceState.CLARIFICATION_REQUIRED, ExperienceState.PREVIEWED, ExperienceState.CANCELLED}),
        ExperienceState.CLARIFICATION_REQUIRED: frozenset({ExperienceState.INTENT_CANDIDATE, ExperienceState.PREVIEWED, ExperienceState.CANCELLED}),
        ExperienceState.PREVIEWED: frozenset({ExperienceState.INTENT_CANDIDATE, ExperienceState.AWAITING_AUTHORITY, ExperienceState.CANCELLED}),
        ExperienceState.AWAITING_AUTHORITY: frozenset({ExperienceState.EXECUTING, ExperienceState.FAILED, ExperienceState.CANCELLED}),
        ExperienceState.EXECUTING: frozenset({ExperienceState.VERIFYING, ExperienceState.FAILED, ExperienceState.UNKNOWN}),
        ExperienceState.VERIFYING: frozenset({ExperienceState.COMPLETED, ExperienceState.FAILED, ExperienceState.UNKNOWN}),
        ExperienceState.UNKNOWN: frozenset({ExperienceState.VERIFYING, ExperienceState.IDLE}),
        ExperienceState.COMPLETED: frozenset({ExperienceState.IDLE}),
        ExperienceState.FAILED: frozenset({ExperienceState.IDLE}),
        ExperienceState.CANCELLED: frozenset({ExperienceState.IDLE}),
    }
    _INTENT_REQUIRED = frozenset({ExperienceState.INTENT_CANDIDATE, ExperienceState.CLARIFICATION_REQUIRED,
                                   ExperienceState.PREVIEWED, ExperienceState.AWAITING_AUTHORITY,
                                   ExperienceState.EXECUTING, ExperienceState.VERIFYING,
                                   ExperienceState.COMPLETED, ExperienceState.FAILED, ExperienceState.UNKNOWN})
    _TERMINAL = frozenset({ExperienceState.COMPLETED, ExperienceState.FAILED, ExperienceState.CANCELLED})

    def __init__(self) -> None:
        self._state = ExperienceState.IDLE
        self._version = 0
        self._intent_id: str | None = None
        self._target_id: str | None = None
        self._lock = threading.RLock()

    @property
    def state(self) -> ExperienceState:
        with self._lock:
            return self._state

    @property
    def version(self) -> int:
        with self._lock:
            return self._version

    def transition(self, target: ExperienceState, *, expected_version: int, now_ns: int,
                   reason: str, intent_id: str | None = None, target_id: str | None = None,
                   evidence_ref: str | None = None) -> ExperienceTransition:
        _non_negative_int(expected_version, "expected_version")
        _non_negative_int(now_ns, "now_ns")
        _required_text(reason, "reason")
        if not isinstance(target, ExperienceState):
            raise ValueError("target must be a declared ExperienceState")
        if evidence_ref is not None:
            _required_text(evidence_ref, "evidence_ref")
        if intent_id is not None:
            _required_text(intent_id, "intent_id")
        if target_id is not None:
            _required_text(target_id, "target_id")
        with self._lock:
            if expected_version != self._version:
                raise ConcurrentTransitionError(f"expected version {expected_version}, current version {self._version}")
            previous = self._state
            if target not in self._TRANSITIONS[previous]:
                raise ValueError(f"illegal interaction transition: {previous.value} -> {target.value}")
            if target in self._INTENT_REQUIRED and intent_id is None and self._intent_id is None:
                raise ValueError("this state requires a traceable intent_id")
            if previous is ExperienceState.UNKNOWN and target in {ExperienceState.VERIFYING, ExperienceState.IDLE} and evidence_ref is None:
                raise ValueError("leaving UNKNOWN requires a reconciliation evidence_ref")
            if target is ExperienceState.COMPLETED and evidence_ref is None:
                raise ValueError("COMPLETED requires independently observed outcome evidence_ref")
            if target in self._TERMINAL and target is ExperienceState.FAILED and not reason.strip():
                raise ValueError("FAILED requires a non-empty reason")
            if intent_id is not None:
                self._intent_id = intent_id
            if target_id is not None:
                self._target_id = target_id
            if target is ExperienceState.IDLE:
                self._intent_id = None
                self._target_id = None
            self._state = target
            self._version += 1
            return ExperienceTransition(previous, target, self._version, self._intent_id, self._target_id,
                                        now_ns, reason, evidence_ref)
