"""Narrow, evidence-rechecking handoff from assessed intent to OS command request.

The bridge constructs a CommandRequest for the existing authority service. It never
issues permits, resolves providers, grants capabilities, or executes side effects.
Operation/capability/risk bindings are deployment-owned, never taken from model output.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Iterable, Mapping

from oranthra.intent_runtime import (
    AssessmentStatus,
    IntentArbiter,
    IntentAssessment,
    IntentEvidence,
    IntentPolicy,
)
from oranthra.os_layer import (
    CommandOrigin,
    CommandRequest,
    CommandRisk,
)


class CommandBuildStatus(str, Enum):
    READY = "ready"
    ASSESSMENT_NOT_READY = "assessment_not_ready"
    EVIDENCE_MISMATCH = "evidence_mismatch"
    EVIDENCE_NO_LONGER_READY = "evidence_no_longer_ready"
    UNBOUND_OPERATION = "unbound_operation"
    TARGET_REQUIRED = "target_required"
    TARGET_CONFLICT = "target_conflict"
    INVALID_REQUEST_TTL = "invalid_request_ttl"
    INVALID_PARAMETERS = "invalid_parameters"


@dataclass(frozen=True)
class OperationBinding:
    """Reviewed operation mapping; model confidence cannot set capability or risk."""

    operation: str
    required_capability: str
    risk: CommandRisk
    requires_target: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.operation, str) or not self.operation.strip():
            raise ValueError("operation must be a non-empty string")
        if not isinstance(self.required_capability, str) or not self.required_capability.strip():
            raise ValueError("required_capability must be a non-empty string")
        if not isinstance(self.risk, CommandRisk):
            raise ValueError("risk must be an explicit CommandRisk catalog value")
        if not isinstance(self.requires_target, bool):
            raise ValueError("requires_target must be boolean")

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "os.operation-binding.v1",
            "operation": self.operation,
            "required_capability": self.required_capability,
            "risk": int(self.risk),
            "requires_target": self.requires_target,
        }


@dataclass(frozen=True)
class CommandBuildResult:
    status: CommandBuildStatus
    reason: str
    request: CommandRequest | None = None
    refreshed_assessment: IntentAssessment | None = None

    def __post_init__(self) -> None:
        if self.status is CommandBuildStatus.READY and self.request is None:
            raise ValueError("READY result must contain a CommandRequest")
        if self.status is not CommandBuildStatus.READY and self.request is not None:
            raise ValueError("non-ready result must not contain a CommandRequest")


def _non_negative_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


class IntentCommandBridge:
    """Build short-lived command requests only after re-assessing supporting evidence."""

    def __init__(
        self,
        bindings: Mapping[str, OperationBinding],
        *,
        max_request_ttl_ns: int = 5_000_000_000,
    ) -> None:
        if not isinstance(bindings, Mapping) or not bindings:
            raise ValueError("at least one explicit operation binding is required")
        if isinstance(max_request_ttl_ns, bool) or not isinstance(max_request_ttl_ns, int) or max_request_ttl_ns <= 0:
            raise ValueError("max_request_ttl_ns must be a positive integer")
        copied: dict[str, OperationBinding] = {}
        for name, binding in bindings.items():
            if not isinstance(name, str) or not name.strip() or not isinstance(binding, OperationBinding):
                raise ValueError("bindings must map non-empty operation names to OperationBinding values")
            if name != binding.operation:
                raise ValueError("binding key must equal its declared operation")
            copied[name] = binding
        self._bindings = copied
        self.max_request_ttl_ns = max_request_ttl_ns

    def prepare(
        self,
        assessment: IntentAssessment,
        evidence: Iterable[IntentEvidence],
        *,
        evidence_policy: IntentPolicy,
        principal_id: str,
        target_device_id: str,
        request_id: str,
        idempotency_key: str,
        parameters: Mapping[str, Any],
        now_ns: int,
        request_ttl_ns: int,
        local_only: bool,
    ) -> CommandBuildResult:
        """Return a request candidate or a typed denial; does not call authority.

        Target identity remains distinct from target_device_id. The semantic target
        is carried as parameters['target_ref'] so the provider-facing operation can
        validate that reference against its own declared schema/capabilities.
        """
        _non_negative_int(now_ns, "now_ns")
        if not isinstance(assessment, IntentAssessment):
            raise ValueError("assessment must be an IntentAssessment")
        if not isinstance(evidence_policy, IntentPolicy):
            raise ValueError("evidence_policy must be an IntentPolicy")
        if not isinstance(local_only, bool):
            raise ValueError("local_only must be boolean")
        if any(not isinstance(value, str) or not value.strip() for value in
               (principal_id, target_device_id, request_id, idempotency_key)):
            raise ValueError("principal, device, request and idempotency identities are required")
        if isinstance(request_ttl_ns, bool) or not isinstance(request_ttl_ns, int) or request_ttl_ns <= 0:
            return CommandBuildResult(CommandBuildStatus.INVALID_REQUEST_TTL, "request TTL must be positive")
        if request_ttl_ns > self.max_request_ttl_ns:
            return CommandBuildResult(CommandBuildStatus.INVALID_REQUEST_TTL, "request TTL exceeds configured maximum")
        if not isinstance(parameters, Mapping):
            return CommandBuildResult(CommandBuildStatus.INVALID_PARAMETERS, "parameters must be a JSON object")
        if assessment.status is not AssessmentStatus.READY_FOR_AUTHORITY:
            return CommandBuildResult(CommandBuildStatus.ASSESSMENT_NOT_READY,
                                      "intent assessment is not ready for authority; no request created")
        if not assessment.action:
            return CommandBuildResult(CommandBuildStatus.ASSESSMENT_NOT_READY,
                                      "ready assessment has no action; no request created")
        binding = self._bindings.get(assessment.action)
        if binding is None:
            return CommandBuildResult(CommandBuildStatus.UNBOUND_OPERATION,
                                      "operation has no explicit OS capability/risk binding")
        if binding.requires_target and not assessment.target_id:
            return CommandBuildResult(CommandBuildStatus.TARGET_REQUIRED,
                                      "operation binding requires a semantic target")
        if not isinstance(assessment.supporting_evidence_ids, tuple) or not assessment.supporting_evidence_ids:
            return CommandBuildResult(CommandBuildStatus.EVIDENCE_MISMATCH,
                                      "assessment has no supporting evidence references")
        if len(set(assessment.supporting_evidence_ids)) != len(assessment.supporting_evidence_ids):
            return CommandBuildResult(CommandBuildStatus.EVIDENCE_MISMATCH,
                                      "assessment repeats an evidence identity")
        if len(set(assessment.supporting_event_ids)) != len(assessment.supporting_event_ids):
            return CommandBuildResult(CommandBuildStatus.EVIDENCE_MISMATCH,
                                      "assessment repeats an event identity")

        provided = list(evidence)
        if any(not isinstance(item, IntentEvidence) for item in provided):
            raise ValueError("evidence must contain IntentEvidence values")
        by_id: dict[str, IntentEvidence] = {}
        for item in provided:
            if item.evidence_id in by_id:
                return CommandBuildResult(CommandBuildStatus.EVIDENCE_MISMATCH,
                                          "duplicate evidence identity in handoff")
            by_id[item.evidence_id] = item
        expected_ids = set(assessment.supporting_evidence_ids)
        if not expected_ids.issubset(by_id):
            return CommandBuildResult(CommandBuildStatus.EVIDENCE_MISMATCH,
                                      "one or more assessment evidence references are missing")
        supporting = [by_id[identity] for identity in assessment.supporting_evidence_ids]
        if any(item.candidate_id != assessment.candidate_id for item in supporting):
            return CommandBuildResult(CommandBuildStatus.EVIDENCE_MISMATCH,
                                      "evidence candidate identity differs from assessment")
        expected_events = {item.event_id for item in supporting}
        if expected_events != set(assessment.supporting_event_ids):
            return CommandBuildResult(CommandBuildStatus.EVIDENCE_MISMATCH,
                                      "supporting event IDs do not match referenced evidence")
        try:
            # Re-assess every provided candidate at the use point. Restricting the
            # check to the selected candidate could hide a newly arrived competitor.
            refreshed_candidates = IntentArbiter.assess_many(
                provided, now_ns=now_ns, policy=evidence_policy
            )
            refreshed = next(
                (candidate for candidate in refreshed_candidates
                 if candidate.candidate_id == assessment.candidate_id),
                None,
            )
        except (TypeError, ValueError):
            return CommandBuildResult(CommandBuildStatus.EVIDENCE_MISMATCH,
                                      "supporting evidence cannot be re-assessed")
        if refreshed is None:
            return CommandBuildResult(CommandBuildStatus.EVIDENCE_NO_LONGER_READY,
                                      "selected candidate is no longer present in current evidence")
        if (refreshed.status is not AssessmentStatus.READY_FOR_AUTHORITY
                or refreshed.action != assessment.action
                or refreshed.target_id != assessment.target_id
                or set(refreshed.supporting_evidence_ids) != expected_ids):
            return CommandBuildResult(
                CommandBuildStatus.EVIDENCE_NO_LONGER_READY,
                "evidence has changed, expired, degraded, or no longer supports the same unambiguous intent",
                refreshed_assessment=refreshed,
            )

        copied_parameters = dict(parameters)
        if assessment.target_id is not None:
            target_parameter = copied_parameters.get("target_ref")
            if target_parameter is not None and target_parameter != assessment.target_id:
                return CommandBuildResult(CommandBuildStatus.TARGET_CONFLICT,
                                          "parameters.target_ref conflicts with assessed semantic target")
            copied_parameters["target_ref"] = assessment.target_id

        # A request cannot live longer than any evidence that justified it, nor
        # beyond the evidence-age budget. Expiry remains exclusive at the boundary.
        requested_expiry = now_ns + request_ttl_ns
        evidence_expiries = [
            min(item.observed_at_ns + item.valid_for_ns,
                item.interval_start_ns + evidence_policy.max_evidence_age_ns)
            for item in supporting
        ]
        expires_at_ns = min([requested_expiry, *evidence_expiries])
        if expires_at_ns <= now_ns:
            return CommandBuildResult(CommandBuildStatus.EVIDENCE_NO_LONGER_READY,
                                      "supporting evidence expires before a non-empty request lifetime")

        evidence_refs: set[str] = {f"intent-candidate:{assessment.candidate_id}"}
        for item in supporting:
            evidence_refs.add(f"evidence:{item.evidence_id}")
            evidence_refs.add(f"event:{item.event_id}")
            evidence_refs.add(item.provenance_ref)
        try:
            request = CommandRequest(
                request_id=request_id,
                principal_id=principal_id,
                target_device_id=target_device_id,
                operation=binding.operation,
                required_capability=binding.required_capability,
                idempotency_key=idempotency_key,
                parameters=copied_parameters,
                evidence_refs=tuple(sorted(evidence_refs)),
                created_at_ns=now_ns,
                expires_at_ns=expires_at_ns,
                risk=binding.risk,
                origin=CommandOrigin.MODEL_HYPOTHESIS,
                schema_version="os.command.v1",
                local_only=local_only,
            )
        except (TypeError, ValueError, OverflowError) as exc:
            return CommandBuildResult(CommandBuildStatus.INVALID_PARAMETERS,
                                      f"command request rejected by OS contract: {type(exc).__name__}")
        return CommandBuildResult(CommandBuildStatus.READY, "request constructed; authority evaluation still required",
                                  request=request, refreshed_assessment=refreshed)
