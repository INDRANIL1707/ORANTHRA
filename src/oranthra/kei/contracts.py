"""Typed KEI kernel contracts; logical contracts never grant external authority."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, IntEnum
import math
import re


class KernelKind(str, Enum):
    EVIDENCE = "EVIDENCE"
    CONTEXT = "CONTEXT"
    HYPOTHESIS = "HYPOTHESIS"
    PLANNING = "PLANNING"
    PRESENTATION = "PRESENTATION"
    OUTCOME = "OUTCOME"
    ADAPTATION = "ADAPTATION"


class EffectClass(IntEnum):
    PURE = 0
    PROPOSE_STATE_DELTA = 1
    PROPOSE_INTENT = 2
    REQUEST_AUTHORIZATION = 3


class PrivacyClass(IntEnum):
    PUBLIC = 0
    PERSONAL = 1
    SENSITIVE = 2
    BIOMETRIC = 3
    SAFETY_CRITICAL = 4


class CommitMode(str, Enum):
    NONE = "NONE"
    PROPOSE_DELTA = "PROPOSE_DELTA"
    APPEND_ONLY = "APPEND_ONLY"
    VERSIONED_CAS = "VERSIONED_CAS"


class StateScope(str, Enum):
    STATELESS = "STATELESS"
    INVOCATION = "INVOCATION"
    TASK = "TASK"
    USER_APPROVED_PROFILE = "USER_APPROVED_PROFILE"


class Locality(str, Enum):
    DEVICE_ONLY = "DEVICE_ONLY"
    USER_ECOSYSTEM = "USER_ECOSYSTEM"
    REMOTE_WITH_APPROVAL = "REMOTE_WITH_APPROVAL"
    REMOTE_ALLOWED = "REMOTE_ALLOWED"


class RetentionClass(str, Enum):
    EPHEMERAL = "EPHEMERAL"
    TASK_LIFETIME = "TASK_LIFETIME"
    USER_APPROVED_DURABLE = "USER_APPROVED_DURABLE"
    AUDIT_REFERENCE_ONLY = "AUDIT_REFERENCE_ONLY"


class InvalidInputPolicy(str, Enum):
    REJECT = "REJECT"
    ABSTAIN = "ABSTAIN"
    REQUEST_CLARIFICATION = "REQUEST_CLARIFICATION"


class TimeoutPolicy(str, Enum):
    ABSTAIN = "ABSTAIN"
    CANCEL = "CANCEL"
    DEFER = "DEFER"
    RECOMPUTE = "RECOMPUTE"


class MissingDependencyPolicy(str, Enum):
    FAIL = "FAIL"
    DEFER = "DEFER"
    ALTERNATIVE_KERNEL = "ALTERNATIVE_KERNEL"


class ImplementationKind(str, Enum):
    DETERMINISTIC_CODE = "DETERMINISTIC_CODE"
    MODEL = "MODEL"
    EXISTING_ENGINE_ADAPTER = "EXISTING_ENGINE_ADAPTER"
    HARDWARE_PROVIDER = "HARDWARE_PROVIDER"
    REMOTE_SERVICE = "REMOTE_SERVICE"
    COMPOSITE_GRAPH = "COMPOSITE_GRAPH"


class EvidenceClass(str, Enum):
    MEASURED = "MEASURED"
    DERIVED = "DERIVED"
    EXTERNAL = "EXTERNAL"
    SIMULATED = "SIMULATED"
    ASSUMED = "ASSUMED"


class DeadlineClass(str, Enum):
    HARD = "HARD"
    FIRM = "FIRM"
    SOFT = "SOFT"
    BACKGROUND = "BACKGROUND"
    UNSPECIFIED = "UNSPECIFIED"


@dataclass(frozen=True)
class PortContract:
    """Semantic port; units/frames/clocks are part of type identity."""
    name: str
    semantic_type: str
    unit: str | None
    time_domain: str
    privacy_class: PrivacyClass
    coordinate_frame: str | None = None
    evidence_required: bool = True

    def __post_init__(self) -> None:
        for field in ("name", "semantic_type", "time_domain"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be non-empty")
        if self.unit is not None and (not isinstance(self.unit, str) or not self.unit.strip()):
            raise ValueError("unit must be a non-empty string or None")
        if self.coordinate_frame is not None and (not isinstance(self.coordinate_frame, str) or not self.coordinate_frame.strip()):
            raise ValueError("coordinate_frame must be a non-empty string or None")
        if not isinstance(self.privacy_class, PrivacyClass):
            raise ValueError("privacy_class must be PrivacyClass")
        if not isinstance(self.evidence_required, bool):
            raise ValueError("evidence_required must be boolean")

    def accepts(self, produced: "PortContract") -> bool:
        return (
            self.semantic_type == produced.semantic_type
            and self.unit == produced.unit
            and self.time_domain == produced.time_domain
            and self.coordinate_frame == produced.coordinate_frame
            and produced.privacy_class <= self.privacy_class
            and (not self.evidence_required or produced.evidence_required)
        )


@dataclass(frozen=True)
class ResourceProfile:
    """Evidence-labelled resource estimates; these are reservations, not WCET."""
    cpu_estimate_us: int | None = None
    gpu_estimate_us: int | None = None
    npu_estimate_us: int | None = None
    dsp_estimate_us: int | None = None
    memory_bytes: int = 0
    network_bytes: int = 0
    evidence_class: EvidenceClass = EvidenceClass.ASSUMED
    operating_corner: str = "unspecified"
    power_estimate_mw: float | None = None
    placement_constraints: tuple[str, ...] = ()
    thermal_zone_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("cpu_estimate_us", "gpu_estimate_us", "npu_estimate_us", "dsp_estimate_us"):
            value = getattr(self, name)
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 0):
                raise ValueError(f"{name} must be a non-negative integer or None")
        for name in ("memory_bytes", "network_bytes"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if not isinstance(self.evidence_class, EvidenceClass):
            raise ValueError("evidence_class must be EvidenceClass")
        if not self.operating_corner.strip():
            raise ValueError("operating_corner is required")
        if self.power_estimate_mw is not None:
            if (isinstance(self.power_estimate_mw, bool)
                    or not isinstance(self.power_estimate_mw, (int, float))
                    or not math.isfinite(float(self.power_estimate_mw))
                    or self.power_estimate_mw < 0):
                raise ValueError("power_estimate_mw must be finite and non-negative or None")
        if len(self.placement_constraints) != len(set(self.placement_constraints)):
            raise ValueError("placement_constraints must be unique")
        if any(not value.strip() for value in self.placement_constraints + self.thermal_zone_refs):
            raise ValueError("placement and thermal references must be non-empty")


@dataclass(frozen=True)
class TemporalContract:
    deadline_class: DeadlineClass = DeadlineClass.UNSPECIFIED
    deadline_ns: int | None = None
    max_input_age_ns: int = 0
    max_clock_uncertainty_ns: int = 0
    output_ttl_ns: int = 1

    def __post_init__(self) -> None:
        if not isinstance(self.deadline_class, DeadlineClass):
            raise ValueError("deadline_class must be DeadlineClass")
        if self.deadline_ns is not None and (isinstance(self.deadline_ns, bool) or not isinstance(self.deadline_ns, int) or self.deadline_ns < 0):
            raise ValueError("deadline_ns must be a non-negative integer or None")
        for name in ("max_input_age_ns", "max_clock_uncertainty_ns"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if isinstance(self.output_ttl_ns, bool) or not isinstance(self.output_ttl_ns, int) or self.output_ttl_ns < 1:
            raise ValueError("output_ttl_ns must be positive")
        if self.deadline_class in {DeadlineClass.HARD, DeadlineClass.FIRM} and self.deadline_ns is None:
            raise ValueError("hard/firm deadlines require deadline_ns")


@dataclass(frozen=True)
class KernelContract:
    kernel_id: str
    version: str
    kind: KernelKind
    input_ports: tuple[PortContract, ...]
    output_ports: tuple[PortContract, ...]
    read_set: frozenset[str]
    write_set: frozenset[str]
    commit_mode: CommitMode
    effect_class: EffectClass
    privacy_ceiling: PrivacyClass
    temporal: TemporalContract
    resources: ResourceProfile
    implementation_id: str
    implementation_version: str
    provenance_ref: str
    state_scope: StateScope = StateScope.TASK
    provenance_required: bool = True
    preserve_source_evidence: bool = True
    allow_hypothesis_only: bool = False
    locality: Locality = Locality.DEVICE_ONLY
    retention_class: RetentionClass = RetentionClass.EPHEMERAL
    on_invalid_input: InvalidInputPolicy = InvalidInputPolicy.REJECT
    on_timeout: TimeoutPolicy = TimeoutPolicy.ABSTAIN
    on_missing_dependency: MissingDependencyPolicy = MissingDependencyPolicy.FAIL
    retry_limit: int = 0
    implementation_kind: ImplementationKind = ImplementationKind.DETERMINISTIC_CODE
    artifact_sha256: str | None = None
    declassification_ref: str | None = None
    cancellation_supported: bool = True
    idempotent: bool = True

    def __post_init__(self) -> None:
        for field in ("kernel_id", "version", "implementation_id", "implementation_version", "provenance_ref"):
            if not isinstance(getattr(self, field), str) or not getattr(self, field).strip():
                raise ValueError(f"{field} must be non-empty")
        if not re.fullmatch(r"\d+\.\d+\.\d+", self.version):
            raise ValueError("version must be semantic x.y.z")
        for field, enum in (("kind", KernelKind), ("commit_mode", CommitMode),
                            ("effect_class", EffectClass), ("privacy_ceiling", PrivacyClass),
                            ("state_scope", StateScope), ("locality", Locality),
                            ("retention_class", RetentionClass),
                            ("on_invalid_input", InvalidInputPolicy), ("on_timeout", TimeoutPolicy),
                            ("on_missing_dependency", MissingDependencyPolicy),
                            ("implementation_kind", ImplementationKind)):
            if not isinstance(getattr(self, field), enum):
                raise ValueError(f"{field} must be {enum.__name__}")
        for field in ("input_ports", "output_ports"):
            ports = getattr(self, field)
            if not isinstance(ports, tuple) or any(not isinstance(p, PortContract) for p in ports):
                raise ValueError(f"{field} must be a tuple of PortContract")
            names = [p.name for p in ports]
            if len(names) != len(set(names)):
                raise ValueError(f"{field} names must be unique")
        if not isinstance(self.read_set, frozenset) or not isinstance(self.write_set, frozenset):
            raise ValueError("read_set and write_set must be frozensets")
        if any(not isinstance(key, str) or not key.strip() for key in self.read_set | self.write_set):
            raise ValueError("state keys must be non-empty strings")
        if self.effect_class is EffectClass.PURE:
            if self.write_set or self.commit_mode is not CommitMode.NONE:
                raise ValueError("PURE kernels cannot declare state writes or commit mode")
        elif self.effect_class is EffectClass.PROPOSE_STATE_DELTA:
            if not self.write_set or self.commit_mode is CommitMode.NONE:
                raise ValueError("state-delta kernels require write_set and commit mode")
        elif self.commit_mode is not CommitMode.NONE:
            raise ValueError("intent/authorization proposals cannot directly commit shared state")
        if self.effect_class is EffectClass.REQUEST_AUTHORIZATION and self.write_set:
            raise ValueError("authorization requests cannot write state directly")
        if any(port.privacy_class > self.privacy_ceiling for port in self.input_ports + self.output_ports):
            raise ValueError("port privacy class exceeds kernel privacy ceiling")
        input_privacy = max((port.privacy_class for port in self.input_ports), default=PrivacyClass.PUBLIC)
        output_privacy = max((port.privacy_class for port in self.output_ports), default=PrivacyClass.PUBLIC)
        if self.output_ports and output_privacy < input_privacy and not (self.declassification_ref and self.declassification_ref.strip()):
            raise ValueError("privacy declassification requires an explicit reviewed reference")
        for field in ("provenance_required", "preserve_source_evidence", "allow_hypothesis_only", "cancellation_supported", "idempotent"):
            if not isinstance(getattr(self, field), bool):
                raise ValueError(f"{field} must be boolean")
        if self.preserve_source_evidence is not True:
            raise ValueError("source evidence preservation is mandatory")
        if isinstance(self.retry_limit, bool) or not isinstance(self.retry_limit, int) or self.retry_limit < 0:
            raise ValueError("retry_limit must be a non-negative integer")
        if self.artifact_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", self.artifact_sha256):
            raise ValueError("artifact_sha256 must be a lowercase SHA-256 digest")
        if self.declassification_ref is not None and not self.declassification_ref.strip():
            raise ValueError("declassification_ref must be non-empty or None")

    @property
    def maximum_port_privacy(self) -> PrivacyClass:
        all_ports = self.input_ports + self.output_ports
        return max((port.privacy_class for port in all_ports), default=PrivacyClass.PUBLIC)
