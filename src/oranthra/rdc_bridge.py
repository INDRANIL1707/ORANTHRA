"""Typed, non-authoritative bridge between RHWCC state and RDC organisation proposals.

This module validates references and checks proposals against a constitution/resource
snapshot. A passing proposal is admitted for supervisor review only; it cannot grant
permission, modify organisation, or execute a provider operation.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
import re
from typing import Any, Mapping


RHWCC_COMPONENTS = frozenset({"body", "world", "task", "machine", "uncertainty", "policy"})
RDC_STATE_ROLES = frozenset({
    "process_state", "relational_topology", "physical_embedding",
    "active_coupling_configuration", "mediator_state", "persistent_device_parameters",
    "parameter_belief", "predictive_state", "calibration_state", "event_history",
    "canonical_memory", "resource_fault_state", "authority_state",
    "current_organisation", "constitution",
})
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class BridgeValidation:
    accepted: bool
    errors: tuple[str, ...]


def validate_bridge_snapshot(value: Mapping[str, Any]) -> BridgeValidation:
    """Validate a reference-only RHWCC↔RDC snapshot envelope.

    The function does not dereference payloads, authenticate identities, verify
    cryptographic signatures, or assert that a cited state is physically true.
    """
    errors: list[str] = []
    required = {
        "schema_version", "snapshot_id", "created_at_ns", "event_time_ns",
        "event_time_uncertainty_ns", "clock_domain", "rhwcc_component_refs",
        "rdc_state_refs", "constitution_digest", "organisation_epoch",
        "calibration_epoch", "source_state_sha256",
    }
    if not isinstance(value, Mapping):
        return BridgeValidation(False, ("snapshot must be a mapping",))
    if set(value) != required:
        missing = sorted(required - set(value))
        extra = sorted(set(value) - required)
        if missing:
            errors.append("missing fields: " + ", ".join(missing))
        if extra:
            errors.append("unsupported fields: " + ", ".join(extra))
    if value.get("schema_version") != "1.0":
        errors.append("schema_version must be 1.0")
    for name in ("snapshot_id", "clock_domain", "calibration_epoch"):
        item = value.get(name)
        if not isinstance(item, str) or not item.strip():
            errors.append(f"{name} must be a non-empty string")
    for name in ("created_at_ns", "event_time_ns", "event_time_uncertainty_ns", "organisation_epoch"):
        item = value.get(name)
        if type(item) is not int or item < 0:
            errors.append(f"{name} must be a non-negative integer")
    for name in ("constitution_digest", "source_state_sha256"):
        item = value.get(name)
        if not isinstance(item, str) or not _SHA256.fullmatch(item):
            errors.append(f"{name} must be a lowercase SHA-256 digest")

    components = value.get("rhwcc_component_refs")
    if not isinstance(components, Mapping) or set(components) != RHWCC_COMPONENTS:
        errors.append("rhwcc_component_refs must contain exactly B/W/T/M/U/P reference groups")
    else:
        for component, refs in components.items():
            if not isinstance(refs, list) or not refs:
                errors.append(f"RHWCC component {component} must have at least one reference")
                continue
            if any(not isinstance(ref, str) or not ref.strip() for ref in refs):
                errors.append(f"RHWCC component {component} contains an invalid reference")
            elif len(refs) != len(set(refs)):
                errors.append(f"RHWCC component {component} contains duplicate references")

    rdc = value.get("rdc_state_refs")
    if not isinstance(rdc, Mapping) or set(rdc) != RDC_STATE_ROLES:
        errors.append("rdc_state_refs must preserve every explicit RDC state role")
    else:
        for role, ref in rdc.items():
            if not isinstance(ref, str) or not ref.strip():
                errors.append(f"RDC state role {role} must be a non-empty reference")
    return BridgeValidation(not errors, tuple(errors))


class ProposalStatus(str, Enum):
    ADMITTED_FOR_SUPERVISOR_REVIEW = "admitted_for_supervisor_review"
    REJECTED = "rejected"


class RejectionCode(str, Enum):
    STALE_ORGANISATION_EPOCH = "stale_organisation_epoch"
    CONSTITUTION_MISMATCH = "constitution_mismatch"
    CALIBRATION_EPOCH_MISMATCH = "calibration_epoch_mismatch"
    EXPIRED = "expired"
    MODEL_RECEIPT_UNRESOLVED = "model_receipt_unresolved"
    JOINT_TRACE_UNRESOLVED = "joint_trace_unresolved"
    ROLLBACK_UNAVAILABLE = "rollback_unavailable"
    CONFIGURATION_NOT_ADMITTED = "configuration_not_admitted"
    ENERGY_LIMIT = "energy_limit"
    TEMPERATURE_LIMIT = "temperature_limit"
    MEMORY_LIMIT = "memory_limit"
    LATENCY_LIMIT = "latency_limit"


@dataclass(frozen=True)
class OrganisationProposal:
    proposal_id: str
    source_model_invocation_receipt: str
    base_organisation_epoch: int
    constitution_digest: str
    target_scope: str
    candidate_configuration_id: str
    expected_benefit: float
    uncertainty_radius: float
    predicted_joint_trace_ref: str
    energy_j: float
    peak_temperature_k: float
    memory_bytes: int
    latency_ns: int
    calibration_epoch: str
    rollback_ref: str
    expires_at_ns: int

    def __post_init__(self) -> None:
        for name in (
            "proposal_id", "source_model_invocation_receipt", "target_scope",
            "candidate_configuration_id", "predicted_joint_trace_ref", "calibration_epoch", "rollback_ref",
        ):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} must be a non-empty string")
        if type(self.base_organisation_epoch) is not int or self.base_organisation_epoch < 0:
            raise ValueError("base_organisation_epoch must be a non-negative integer")
        if type(self.expires_at_ns) is not int or self.expires_at_ns < 0:
            raise ValueError("expires_at_ns must be a non-negative integer")
        if type(self.memory_bytes) is not int or self.memory_bytes < 0:
            raise ValueError("memory_bytes must be a non-negative integer")
        if type(self.latency_ns) is not int or self.latency_ns < 0:
            raise ValueError("latency_ns must be a non-negative integer")
        if not isinstance(self.constitution_digest, str) or not _SHA256.fullmatch(self.constitution_digest):
            raise ValueError("constitution_digest must be a lowercase SHA-256 digest")
        for name in ("expected_benefit", "uncertainty_radius", "energy_j", "peak_temperature_k"):
            if not math.isfinite(getattr(self, name)):
                raise ValueError(f"{name} must be finite")
        if self.uncertainty_radius < 0 or self.energy_j < 0 or self.peak_temperature_k < 0:
            raise ValueError("uncertainty and resource estimates must be non-negative")

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "OrganisationProposal":
        """Parse the public v0.1 schema shape without accepting authority fields."""
        required = {
            "proposal_id", "source_model_invocation_receipt", "base_organisation_epoch",
            "constitution_digest", "target_scope", "candidate_configuration_id",
            "expected_benefit", "uncertainty_radius", "predicted_joint_trace_ref",
            "resource_estimates", "calibration_epoch", "rollback_ref", "expires_at_ns",
        }
        if not isinstance(value, Mapping) or set(value) != required:
            raise ValueError("proposal mapping has missing or unsupported fields")
        resources = value["resource_estimates"]
        resource_fields = {"energy_j", "peak_temperature_k", "memory_bytes", "latency_ns"}
        if not isinstance(resources, Mapping) or set(resources) != resource_fields:
            raise ValueError("resource_estimates has missing or unsupported fields")
        return cls(
            proposal_id=value["proposal_id"],
            source_model_invocation_receipt=value["source_model_invocation_receipt"],
            base_organisation_epoch=value["base_organisation_epoch"],
            constitution_digest=value["constitution_digest"],
            target_scope=value["target_scope"],
            candidate_configuration_id=value["candidate_configuration_id"],
            expected_benefit=value["expected_benefit"],
            uncertainty_radius=value["uncertainty_radius"],
            predicted_joint_trace_ref=value["predicted_joint_trace_ref"],
            energy_j=resources["energy_j"],
            peak_temperature_k=resources["peak_temperature_k"],
            memory_bytes=resources["memory_bytes"],
            latency_ns=resources["latency_ns"],
            calibration_epoch=value["calibration_epoch"],
            rollback_ref=value["rollback_ref"],
            expires_at_ns=value["expires_at_ns"],
        )


@dataclass(frozen=True)
class ProposalLimits:
    max_energy_j: float
    max_peak_temperature_k: float
    max_memory_bytes: int
    max_latency_ns: int
    allowed_configuration_ids: frozenset[str]

    def __post_init__(self) -> None:
        for name in ("max_energy_j", "max_peak_temperature_k"):
            value = getattr(self, name)
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and non-negative")
        if type(self.max_memory_bytes) is not int or self.max_memory_bytes < 0:
            raise ValueError("max_memory_bytes must be a non-negative integer")
        if type(self.max_latency_ns) is not int or self.max_latency_ns < 0:
            raise ValueError("max_latency_ns must be a non-negative integer")
        if not self.allowed_configuration_ids or any(not x.strip() for x in self.allowed_configuration_ids):
            raise ValueError("at least one non-empty admitted configuration is required")


@dataclass(frozen=True)
class ProposalCheck:
    status: ProposalStatus
    rejection_codes: tuple[RejectionCode, ...]

    @property
    def authorizes_execution(self) -> bool:
        """Always false: admission is a supervisor-review boundary, not authority."""
        return False


def precheck_organisation_proposal(
    proposal: OrganisationProposal,
    *,
    current_organisation_epoch: int,
    current_constitution_digest: str,
    current_calibration_epoch: str,
    available_model_invocation_receipts: frozenset[str],
    available_joint_trace_refs: frozenset[str],
    available_rollback_refs: frozenset[str],
    limits: ProposalLimits,
    now_ns: int,
) -> ProposalCheck:
    """Check references, freshness, constitution, calibration and resource limits.

    A passing result means the proposal may be presented to an authority-owned
    supervisor. It does not alter current organisation or grant any permission.
    """
    if type(current_organisation_epoch) is not int or current_organisation_epoch < 0:
        raise ValueError("current_organisation_epoch must be a non-negative integer")
    if type(now_ns) is not int or now_ns < 0:
        raise ValueError("now_ns must be a non-negative integer")
    if not isinstance(current_constitution_digest, str) or not _SHA256.fullmatch(current_constitution_digest):
        raise ValueError("current_constitution_digest must be a lowercase SHA-256 digest")
    if not isinstance(current_calibration_epoch, str) or not current_calibration_epoch.strip():
        raise ValueError("current_calibration_epoch is required")

    reasons: list[RejectionCode] = []
    if proposal.base_organisation_epoch != current_organisation_epoch:
        reasons.append(RejectionCode.STALE_ORGANISATION_EPOCH)
    if proposal.constitution_digest != current_constitution_digest:
        reasons.append(RejectionCode.CONSTITUTION_MISMATCH)
    if proposal.calibration_epoch != current_calibration_epoch:
        reasons.append(RejectionCode.CALIBRATION_EPOCH_MISMATCH)
    if proposal.expires_at_ns <= now_ns:
        reasons.append(RejectionCode.EXPIRED)
    if proposal.source_model_invocation_receipt not in available_model_invocation_receipts:
        reasons.append(RejectionCode.MODEL_RECEIPT_UNRESOLVED)
    if proposal.predicted_joint_trace_ref not in available_joint_trace_refs:
        reasons.append(RejectionCode.JOINT_TRACE_UNRESOLVED)
    if proposal.rollback_ref not in available_rollback_refs:
        reasons.append(RejectionCode.ROLLBACK_UNAVAILABLE)
    if proposal.candidate_configuration_id not in limits.allowed_configuration_ids:
        reasons.append(RejectionCode.CONFIGURATION_NOT_ADMITTED)
    if proposal.energy_j > limits.max_energy_j:
        reasons.append(RejectionCode.ENERGY_LIMIT)
    if proposal.peak_temperature_k > limits.max_peak_temperature_k:
        reasons.append(RejectionCode.TEMPERATURE_LIMIT)
    if proposal.memory_bytes > limits.max_memory_bytes:
        reasons.append(RejectionCode.MEMORY_LIMIT)
    if proposal.latency_ns > limits.max_latency_ns:
        reasons.append(RejectionCode.LATENCY_LIMIT)
    return ProposalCheck(
        ProposalStatus.ADMITTED_FOR_SUPERVISOR_REVIEW if not reasons else ProposalStatus.REJECTED,
        tuple(reasons),
    )
