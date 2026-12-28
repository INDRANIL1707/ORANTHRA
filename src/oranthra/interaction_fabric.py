"""Typed multimodal interaction fabric for ORANTHRA.

NIRA/voice/gesture may propose a command; OIS/SIE may identify a target;
gesture/somatic/conventional input may provide an activation event. These
roles are deliberately separate. The coordinator returns a hypothesis
assessment only: it does not commit user intent, authorize, present photons,
or execute a provider operation.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
import threading
from typing import Iterable, Mapping

from .intent_runtime import (
    AssessmentStatus,
    EvidenceQuality,
    EvidenceRole,
    IntentArbiter,
    IntentAssessment,
    IntentEvidence,
    IntentPolicy,
)


class EngineFamily(str, Enum):
    NIRA = "nira"
    NEURAL_ACQUISITION = "neural_acquisition"
    SOMATIC = "somatic"
    OIS = "ois"
    SIE = "sie"
    AIE = "aie"
    GIE = "gie"
    CIE = "cie"
    IIPE = "iipe"
    KEI = "kei"
    MACHINE = "machine"


class AcquisitionState(str, Enum):
    VALID = "valid"
    DEGRADED = "degraded"
    INVALID = "invalid"


_ROLE_FAMILIES = {
    EvidenceRole.COMMAND: frozenset({
        EngineFamily.NIRA, EngineFamily.AIE, EngineFamily.GIE,
        EngineFamily.CIE, EngineFamily.IIPE,
    }),
    EvidenceRole.TARGET: frozenset({EngineFamily.OIS, EngineFamily.SIE}),
    EvidenceRole.ACTIVATION: frozenset({
        EngineFamily.GIE, EngineFamily.SOMATIC, EngineFamily.CIE,
        EngineFamily.AIE,
    }),
    EvidenceRole.CONTEXT: frozenset({
        EngineFamily.OIS, EngineFamily.SIE, EngineFamily.IIPE,
        EngineFamily.KEI, EngineFamily.MACHINE,
    }),
    EvidenceRole.NEURAL_EVIDENCE: frozenset({
        EngineFamily.NIRA, EngineFamily.NEURAL_ACQUISITION,
        EngineFamily.SOMATIC,
    }),
}


def _text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _uint(value: int, name: str, *, positive: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < (1 if positive else 0):
        raise ValueError(f"{name} must be a {'positive' if positive else 'non-negative'} integer")


@dataclass(frozen=True)
class QualityMetric:
    """One source-native acquisition metric; its unit and meaning are retained."""

    name: str
    value: float
    unit: str

    def __post_init__(self) -> None:
        _text(self.name, "quality metric name")
        _text(self.unit, "quality metric unit")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
            raise ValueError("quality metric value must be numeric")
        if not math.isfinite(float(self.value)):
            raise ValueError("quality metric value must be finite")


@dataclass(frozen=True)
class AcquisitionQuality:
    """Physical/acquisition quality is separate from semantic model confidence."""

    state: AcquisitionState
    metrics: tuple[QualityMetric, ...]
    profile_id: str
    calibration_ref: str

    def __post_init__(self) -> None:
        if not isinstance(self.state, AcquisitionState):
            raise ValueError("state must be AcquisitionState")
        _text(self.profile_id, "profile_id")
        _text(self.calibration_ref, "calibration_ref")
        if not isinstance(self.metrics, tuple) or any(not isinstance(x, QualityMetric) for x in self.metrics):
            raise ValueError("metrics must be a tuple of QualityMetric")
        names = [x.name for x in self.metrics]
        if len(names) != len(set(names)):
            raise ValueError("quality metric names must be unique")

    def as_intent_quality(self) -> EvidenceQuality:
        return {
            AcquisitionState.VALID: EvidenceQuality.VALID,
            AcquisitionState.DEGRADED: EvidenceQuality.DEGRADED,
            AcquisitionState.INVALID: EvidenceQuality.INVALID,
        }[self.state]


@dataclass(frozen=True)
class EngineOutput:
    """One engine result normalized for the cross-modal intent boundary.

    confidence is a calibrated semantic probability/score for the declared
    candidate and role. AcquisitionQuality is a different object and is never
    folded into confidence. Payload bytes stay in a protected source store;
    provenance_ref/payload_ref identify them without copying them into the OS.
    """

    evidence_id: str
    event_id: str
    candidate_id: str
    source_id: str
    family: EngineFamily
    role: EvidenceRole
    event_time_ns: int
    timestamp_uncertainty_ns: int
    valid_for_ns: int
    confidence: float
    quality: AcquisitionQuality
    provenance_ref: str
    payload_ref: str
    model_version: str
    action: str | None = None
    target_id: str | None = None
    frame_id: str | None = None
    calibration_epoch: str | None = None
    direct_user_input: bool = False

    def __post_init__(self) -> None:
        for name in (
            "evidence_id", "event_id", "candidate_id", "source_id",
            "provenance_ref", "payload_ref", "model_version",
        ):
            _text(getattr(self, name), name)
        if not isinstance(self.family, EngineFamily) or not isinstance(self.role, EvidenceRole):
            raise ValueError("family and role must use declared enum values")
        _uint(self.event_time_ns, "event_time_ns")
        _uint(self.timestamp_uncertainty_ns, "timestamp_uncertainty_ns")
        _uint(self.valid_for_ns, "valid_for_ns", positive=True)
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)):
            raise ValueError("semantic confidence must be numeric")
        if not math.isfinite(float(self.confidence)) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("semantic confidence must be finite and in [0,1]")
        if not isinstance(self.quality, AcquisitionQuality):
            raise ValueError("quality must be an AcquisitionQuality object")
        if self.family not in _ROLE_FAMILIES[self.role]:
            raise ValueError(f"{self.family.value} cannot publish role {self.role.value}")
        if self.role is EvidenceRole.COMMAND:
            _text(self.action or "", "command action")
        elif self.action is not None:
            _text(self.action, "action")
        if self.role is EvidenceRole.TARGET:
            _text(self.target_id or "", "target_id")
            if not self.frame_id or not self.calibration_epoch:
                raise ValueError("target evidence requires frame_id and calibration_epoch")
        if (self.frame_id is None) != (self.calibration_epoch is None):
            raise ValueError("frame_id and calibration_epoch must be supplied together")
        if not isinstance(self.direct_user_input, bool):
            raise ValueError("direct_user_input must be boolean")
        if self.role is EvidenceRole.ACTIVATION and not self.direct_user_input:
            raise ValueError("activation must be attributed to direct user input")
        if self.role is not EvidenceRole.ACTIVATION and self.direct_user_input:
            raise ValueError("direct_user_input is reserved for activation evidence")

    def to_intent_evidence(self) -> IntentEvidence:
        return IntentEvidence(
            evidence_id=self.evidence_id,
            event_id=self.event_id,
            source_id=self.source_id,
            channel=self.family.value,
            candidate_id=self.candidate_id,
            role=self.role,
            observed_at_ns=self.event_time_ns,
            timestamp_uncertainty_ns=self.timestamp_uncertainty_ns,
            valid_for_ns=self.valid_for_ns,
            quality=self.quality.as_intent_quality(),
            confidence=float(self.confidence),
            provenance_ref=self.provenance_ref,
            action=self.action,
            target_id=self.target_id,
            frame_id=self.frame_id,
            calibration_epoch=self.calibration_epoch,
            is_direct_user_input=self.direct_user_input,
        )


@dataclass(frozen=True)
class InteractionProfile:
    """Task-specific evidence policy; there is no universal modality requirement."""

    profile_id: str
    policy: IntentPolicy
    description: str

    def __post_init__(self) -> None:
        _text(self.profile_id, "profile_id")
        _text(self.description, "description")
        if not isinstance(self.policy, IntentPolicy):
            raise ValueError("policy must be IntentPolicy")


@dataclass(frozen=True)
class InteractionAssessment:
    assessment: IntentAssessment
    profile_id: str
    evidence: tuple[EngineOutput, ...]
    assessed_at_ns: int
    authority_requested: bool = False
    execution_started: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.assessment, IntentAssessment):
            raise ValueError("assessment must be IntentAssessment")
        _text(self.profile_id, "profile_id")
        _uint(self.assessed_at_ns, "assessed_at_ns")
        if self.authority_requested or self.execution_started:
            raise ValueError("multimodal interaction assessment cannot request authority or execute")


class MultimodalInteractionCoordinator:
    """Bounded evidence registry and role-aware interaction hypothesis arbiter."""

    def __init__(self, *, max_evidence: int = 16_384) -> None:
        _uint(max_evidence, "max_evidence", positive=True)
        self.max_evidence = max_evidence
        self._outputs: dict[str, EngineOutput] = {}
        self._lock = threading.RLock()

    @property
    def evidence_count(self) -> int:
        with self._lock:
            return len(self._outputs)

    def submit(self, output: EngineOutput) -> bool:
        """Add a result; exact replay is idempotent, identity reuse conflicts."""
        if not isinstance(output, EngineOutput):
            raise ValueError("output must be EngineOutput")
        with self._lock:
            previous = self._outputs.get(output.evidence_id)
            if previous is not None:
                if previous != output:
                    raise ValueError("evidence_id reused with different engine output")
                return False
            if len(self._outputs) >= self.max_evidence:
                raise OverflowError("multimodal evidence registry is full")
            self._outputs[output.evidence_id] = output
            return True

    def get_candidate(self, candidate_id: str) -> tuple[EngineOutput, ...]:
        _text(candidate_id, "candidate_id")
        with self._lock:
            return tuple(sorted(
                (x for x in self._outputs.values() if x.candidate_id == candidate_id),
                key=lambda x: (x.event_time_ns, x.evidence_id),
            ))

    def assess(
        self,
        candidate_id: str,
        profile: InteractionProfile,
        *,
        now_ns: int,
    ) -> InteractionAssessment:
        _text(candidate_id, "candidate_id")
        if not isinstance(profile, InteractionProfile):
            raise ValueError("profile must be InteractionProfile")
        _uint(now_ns, "now_ns")
        outputs = self.get_candidate(candidate_id)
        evidence = tuple(x.to_intent_evidence() for x in outputs)
        assessment = IntentArbiter.assess(evidence, now_ns=now_ns, policy=profile.policy)
        # READY_FOR_AUTHORITY means only that this profile's evidence gate passed.
        # CFR must still verify commitment, grants, request expiry and target scope.
        return InteractionAssessment(
            assessment=assessment,
            profile_id=profile.profile_id,
            evidence=outputs,
            assessed_at_ns=now_ns,
        )

    def assess_all(
        self,
        profile: InteractionProfile,
        *,
        now_ns: int,
    ) -> tuple[InteractionAssessment, ...]:
        if not isinstance(profile, InteractionProfile):
            raise ValueError("profile must be InteractionProfile")
        _uint(now_ns, "now_ns")
        with self._lock:
            candidate_ids = sorted({x.candidate_id for x in self._outputs.values()})
        return tuple(self.assess(candidate_id, profile, now_ns=now_ns) for candidate_id in candidate_ids)

    def expire(self, *, now_ns: int) -> tuple[str, ...]:
        """Remove outputs whose explicit source validity window has elapsed."""
        _uint(now_ns, "now_ns")
        with self._lock:
            expired = tuple(sorted(
                evidence_id
                for evidence_id, item in self._outputs.items()
                if now_ns >= item.event_time_ns + item.valid_for_ns
            ))
            for evidence_id in expired:
                del self._outputs[evidence_id]
            return expired

    def evidence_refs(self, candidate_id: str) -> tuple[str, ...]:
        return tuple(x.evidence_id for x in self.get_candidate(candidate_id))
