import pytest

from oranthra.intent_command_bridge import (
    CommandBuildStatus,
    IntentCommandBridge,
    OperationBinding,
)
from oranthra.intent_runtime import (
    AssessmentStatus,
    EvidenceQuality,
    EvidenceRole,
    IntentArbiter,
    IntentEvidence,
    IntentPolicy,
)
from oranthra.os_layer import CommandRisk, CommandRequest


NOW = 1_000_000_000


def policy(*, require_target=True):
    required = {EvidenceRole.COMMAND, EvidenceRole.ACTIVATION}
    thresholds = {EvidenceRole.COMMAND: 0.7, EvidenceRole.ACTIVATION: 0.75}
    if require_target:
        required.add(EvidenceRole.TARGET)
        thresholds[EvidenceRole.TARGET] = 0.6
    return IntentPolicy(
        required_roles=frozenset(required),
        max_temporal_skew_ns=250_000_000,
        max_evidence_age_ns=1_000_000_000,
        min_confidence_by_role=thresholds,
        min_independent_channels=2,
    )


def evidence(evidence_id, role, *, action=None, target=None, at=920_000_000,
             uncertainty=2_000_000, valid_for=500_000_000, quality=EvidenceQuality.VALID,
             confidence=None, candidate="c1", event_id=None):
    channel = {
        EvidenceRole.COMMAND: "voice",
        EvidenceRole.TARGET: "gaze",
        EvidenceRole.ACTIVATION: "gesture",
    }[role]
    default_confidence = {
        EvidenceRole.COMMAND: 0.9,
        EvidenceRole.TARGET: 0.85,
        EvidenceRole.ACTIVATION: 0.9,
    }[role]
    return IntentEvidence(
        evidence_id=evidence_id,
        event_id=event_id or f"event:{evidence_id}",
        source_id=f"source:{channel}",
        channel=channel,
        candidate_id=candidate,
        role=role,
        observed_at_ns=at,
        timestamp_uncertainty_ns=uncertainty,
        valid_for_ns=valid_for,
        quality=quality,
        confidence=default_confidence if confidence is None else confidence,
        provenance_ref=f"trace:{evidence_id}",
        action=action if action is not None else ("document.open" if role is EvidenceRole.COMMAND else None),
        target_id=target if target is not None else ("spatial:document:q4" if role is EvidenceRole.TARGET else None),
        frame_id="world:session-1" if role is EvidenceRole.TARGET else None,
        calibration_epoch="cal-4" if role is EvidenceRole.TARGET else None,
        is_direct_user_input=(role is EvidenceRole.ACTIVATION),
    )


def complete_evidence():
    return [
        evidence("ev-voice", EvidenceRole.COMMAND, at=900_000_000),
        evidence("ev-gaze", EvidenceRole.TARGET, at=910_000_000),
        evidence("ev-gesture", EvidenceRole.ACTIVATION, at=925_000_000),
    ]


def ready_assessment(items=None, *, now=NOW, p=None):
    return IntentArbiter.assess(items or complete_evidence(), now_ns=now, policy=p or policy())


def bridge(*, risk=CommandRisk.LOW, requires_target=True, max_ttl=2_000_000_000):
    binding = OperationBinding("document.open", "document.open", risk, requires_target)
    return IntentCommandBridge({"document.open": binding}, max_request_ttl_ns=max_ttl)


def build(b, assessment=None, items=None, *, now=NOW, ttl=100_000_000, params=None, p=None):
    items = complete_evidence() if items is None else items
    assessment = ready_assessment(items, now=now, p=p) if assessment is None else assessment
    return b.prepare(
        assessment, items, evidence_policy=p or policy(), principal_id="user-1",
        target_device_id="desktop-local", request_id="request-1", idempotency_key="idem-1",
        parameters={} if params is None else params, now_ns=now,
        request_ttl_ns=ttl, local_only=True,
    )


def test_ready_assessment_builds_only_a_command_request_not_a_permit():
    items = complete_evidence()
    assessment = ready_assessment(items)
    result = build(bridge(risk=CommandRisk.MEDIUM), assessment, items)
    assert result.status is CommandBuildStatus.READY
    assert isinstance(result.request, CommandRequest)
    assert result.request.operation == "document.open"
    assert result.request.required_capability == "document.open"
    assert result.request.risk is CommandRisk.MEDIUM
    assert result.request.origin.value == "model_hypothesis"
    assert result.request.target_device_id == "desktop-local"
    assert result.request.local_only is True
    assert result.request.parameters["target_ref"] == "spatial:document:q4"
    assert "evidence:ev-voice" in result.request.evidence_refs
    assert "event:event:ev-gaze" in result.request.evidence_refs
    assert result.request.expires_at_ns < NOW + 100_000_000 + 1
    assert not hasattr(result.request, "permit")
    assert result.refreshed_assessment.status is AssessmentStatus.READY_FOR_AUTHORITY


def test_not_ready_assessment_never_creates_request():
    items = [evidence("only-voice", EvidenceRole.COMMAND)]
    p = policy(require_target=False)
    assessment = ready_assessment(items, p=p)
    result = build(bridge(requires_target=False), assessment, items, p=p)
    assert assessment.status is AssessmentStatus.INCOMPLETE
    assert result.status is CommandBuildStatus.ASSESSMENT_NOT_READY
    assert result.request is None


def test_unbound_action_is_rejected_instead_of_inventing_capability():
    items = complete_evidence()
    items[0] = evidence("ev-voice", EvidenceRole.COMMAND, action="device.wipe", at=900_000_000)
    assessment = ready_assessment(items)
    result = build(bridge(), assessment, items)
    assert result.status is CommandBuildStatus.UNBOUND_OPERATION
    assert result.request is None


def test_missing_supporting_evidence_is_rejected():
    items = complete_evidence()
    assessment = ready_assessment(items)
    result = build(bridge(), assessment, items[:2])
    assert result.status is CommandBuildStatus.EVIDENCE_MISMATCH
    assert result.request is None


def test_duplicate_evidence_identity_in_handoff_is_rejected():
    items = complete_evidence()
    assessment = ready_assessment(items)
    result = build(bridge(), assessment, items + [items[0]])
    assert result.status is CommandBuildStatus.EVIDENCE_MISMATCH


def test_evidence_expiry_is_rechecked_at_handoff_time():
    items = complete_evidence()
    assessment = ready_assessment(items, now=950_000_000)
    result = build(bridge(), assessment, items, now=1_500_000_000)
    assert result.status is CommandBuildStatus.EVIDENCE_NO_LONGER_READY
    assert result.request is None


def test_changed_spatial_target_between_assessment_and_handoff_is_rejected():
    original = complete_evidence()
    assessment = ready_assessment(original)
    changed = list(original)
    changed[1] = evidence("ev-gaze", EvidenceRole.TARGET, target="spatial:document:q5", at=910_000_000)
    result = build(bridge(), assessment, changed)
    assert result.status is CommandBuildStatus.EVIDENCE_NO_LONGER_READY
    assert result.request is None


def test_semantic_target_ref_cannot_be_overwritten_by_parameters():
    items = complete_evidence()
    assessment = ready_assessment(items)
    result = build(bridge(), assessment, items, params={"target_ref": "spatial:document:q5"})
    assert result.status is CommandBuildStatus.TARGET_CONFLICT
    assert result.request is None


def test_operation_binding_can_require_a_target():
    p = policy(require_target=False)
    items = [
        evidence("ev-voice", EvidenceRole.COMMAND, at=900_000_000),
        evidence("ev-gesture", EvidenceRole.ACTIVATION, at=925_000_000),
    ]
    assessment = ready_assessment(items, p=p)
    assert assessment.status is AssessmentStatus.READY_FOR_AUTHORITY
    result = build(bridge(requires_target=True), assessment, items, p=p)
    assert result.status is CommandBuildStatus.TARGET_REQUIRED
    assert result.request is None


def test_request_ttl_must_be_positive_and_bounded():
    b = bridge(max_ttl=50_000_000)
    assert build(b, ttl=0).status is CommandBuildStatus.INVALID_REQUEST_TTL
    assert build(b, ttl=-1).status is CommandBuildStatus.INVALID_REQUEST_TTL
    assert build(b, ttl=50_000_001).status is CommandBuildStatus.INVALID_REQUEST_TTL


def test_request_expiry_never_exceeds_supporting_evidence_validity():
    items = [
        evidence("ev-voice", EvidenceRole.COMMAND, at=900_000_000, valid_for=130_000_000),
        evidence("ev-gaze", EvidenceRole.TARGET, at=910_000_000, valid_for=150_000_000),
        evidence("ev-gesture", EvidenceRole.ACTIVATION, at=925_000_000, valid_for=200_000_000),
    ]
    assessment = ready_assessment(items)
    result = build(bridge(), assessment, items, ttl=500_000_000)
    assert result.status is CommandBuildStatus.READY
    assert result.request.expires_at_ns == 1_030_000_000


def test_json_nonfinite_parameters_are_rejected_by_the_os_command_contract():
    items = complete_evidence()
    assessment = ready_assessment(items)
    result = build(bridge(), assessment, items, params={"gain": float("nan")})
    assert result.status is CommandBuildStatus.INVALID_PARAMETERS
    assert result.request is None


def test_operation_capability_and_risk_come_from_local_binding_not_model_evidence():
    items = complete_evidence()
    assessment = ready_assessment(items)
    binding = OperationBinding("document.open", "document.open", CommandRisk.HIGH)
    result = build(IntentCommandBridge({"document.open": binding}), assessment, items)
    assert result.request.required_capability == "document.open"
    assert result.request.risk is CommandRisk.HIGH


def test_invalid_bindings_fail_at_construction():
    with pytest.raises(ValueError, match="key must equal"):
        IntentCommandBridge({"different.key": OperationBinding("document.open", "document.open", CommandRisk.LOW)})
    with pytest.raises(ValueError, match="explicit CommandRisk"):
        OperationBinding("document.open", "document.open", 3)


def test_new_competing_candidate_arriving_before_handoff_blocks_request():
    original = complete_evidence()
    assessment = ready_assessment(original)
    competitor = [
        evidence("other-voice", EvidenceRole.COMMAND, action="document.open", candidate="c2", at=902_000_000),
        evidence("other-gaze", EvidenceRole.TARGET, target="spatial:document:q5", candidate="c2", at=912_000_000),
        evidence("other-gesture", EvidenceRole.ACTIVATION, candidate="c2", at=925_000_000),
    ]
    result = build(bridge(), assessment, original + competitor)
    assert result.status is CommandBuildStatus.EVIDENCE_NO_LONGER_READY
    assert result.request is None
    assert result.refreshed_assessment.status is AssessmentStatus.NEEDS_DISAMBIGUATION
