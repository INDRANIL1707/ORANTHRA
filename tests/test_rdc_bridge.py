import copy
import json
from pathlib import Path

import pytest

from oranthra.rdc_bridge import (
    OrganisationProposal,
    ProposalLimits,
    ProposalStatus,
    RejectionCode,
    precheck_organisation_proposal,
    validate_bridge_snapshot,
)


ROOT = Path(__file__).resolve().parents[1]
DIGEST = "a" * 64
RHWCC = {name: [f"evidence:{name}:1"] for name in ("body", "world", "task", "machine", "uncertainty", "policy")}
RDC = {
    name: f"rdc:{name}:epoch-4" for name in (
        "process_state", "relational_topology", "physical_embedding", "active_coupling_configuration",
        "mediator_state", "persistent_device_parameters", "parameter_belief", "predictive_state",
        "calibration_state", "event_history", "canonical_memory", "resource_fault_state",
        "authority_state", "current_organisation", "constitution",
    )
}


def snapshot():
    return {
        "schema_version": "1.0", "snapshot_id": "snapshot-1", "created_at_ns": 100,
        "event_time_ns": 90, "event_time_uncertainty_ns": 5, "clock_domain": "host-monotonic",
        "rhwcc_component_refs": copy.deepcopy(RHWCC), "rdc_state_refs": dict(RDC),
        "constitution_digest": DIGEST, "organisation_epoch": 4,
        "calibration_epoch": "cal-9", "source_state_sha256": "b" * 64,
    }


def proposal_mapping(**overrides):
    values = dict(
        proposal_id="org-proposal-1", source_model_invocation_receipt="receipt-17",
        base_organisation_epoch=4, constitution_digest=DIGEST, target_scope="tile-group-2",
        candidate_configuration_id="cfg-safe-1", expected_benefit=0.12, uncertainty_radius=0.03,
        predicted_joint_trace_ref="trace:sha256:123",
        resource_estimates={"energy_j": 0.8, "peak_temperature_k": 318.0, "memory_bytes": 4096, "latency_ns": 2_000_000},
        calibration_epoch="cal-9", rollback_ref="organisation:epoch-4", expires_at_ns=10_000,
    )
    values.update(overrides)
    return values


def proposal(**overrides):
    return OrganisationProposal.from_mapping(proposal_mapping(**overrides))


def limits(**overrides):
    values = dict(
        max_energy_j=1.0, max_peak_temperature_k=325.0, max_memory_bytes=8192,
        max_latency_ns=5_000_000, allowed_configuration_ids=frozenset({"cfg-safe-1", "cfg-safe-2"}),
    )
    values.update(overrides)
    return ProposalLimits(**values)


def check(item, **overrides):
    values = dict(
        current_organisation_epoch=4, current_constitution_digest=DIGEST,
        current_calibration_epoch="cal-9",
        available_model_invocation_receipts=frozenset({"receipt-17"}),
        available_joint_trace_refs=frozenset({"trace:sha256:123"}),
        available_rollback_refs=frozenset({"organisation:epoch-4"}),
        limits=limits(), now_ns=100,
    )
    values.update(overrides)
    return precheck_organisation_proposal(item, **values)


def test_bridge_snapshot_requires_six_rhwcc_groups_and_all_rdc_roles():
    assert validate_bridge_snapshot(snapshot()).accepted
    assert not validate_bridge_snapshot({}).accepted


def test_bridge_snapshot_rejects_missing_rhwcc_component():
    item = snapshot()
    del item["rhwcc_component_refs"]["policy"]
    result = validate_bridge_snapshot(item)
    assert not result.accepted and any("RHWCC" in error for error in result.errors)


def test_bridge_snapshot_rejects_lost_rdc_organisation_or_constitution_state():
    item = snapshot()
    del item["rdc_state_refs"]["current_organisation"]
    result = validate_bridge_snapshot(item)
    assert not result.accepted and any("RDC state roles" in error for error in result.errors)


def test_bridge_snapshot_preserves_clock_uncertainty_and_digest_contract():
    item = snapshot()
    item["event_time_uncertainty_ns"] = -1
    result = validate_bridge_snapshot(item)
    assert not result.accepted and any("event_time_uncertainty_ns" in error for error in result.errors)


def test_bridge_snapshot_rejects_unknown_fields_and_raw_payload_injection():
    item = snapshot()
    item["raw_eeg_samples"] = [1, 2, 3]
    result = validate_bridge_snapshot(item)
    assert not result.accepted and any("unsupported fields" in error for error in result.errors)


def test_bridge_snapshot_handles_unhashable_bad_reference_without_crashing():
    item = snapshot()
    item["rhwcc_component_refs"]["body"] = [[]]
    result = validate_bridge_snapshot(item)
    assert not result.accepted


def test_proposal_schema_shape_maps_to_typed_proposal():
    item = proposal()
    assert item.energy_j == pytest.approx(0.8)
    assert item.peak_temperature_k == pytest.approx(318.0)
    assert item.memory_bytes == 4096


def test_proposal_rejects_authority_fields_and_unknown_resource_fields():
    data = proposal_mapping()
    data["authorization"] = "self-granted"
    with pytest.raises(ValueError):
        OrganisationProposal.from_mapping(data)
    data = proposal_mapping()
    data["resource_estimates"]["thermal_margin"] = 4.0
    with pytest.raises(ValueError):
        OrganisationProposal.from_mapping(data)


def test_proposal_is_admitted_for_supervisor_review_but_never_authorizes_execution():
    result = check(proposal())
    assert result.status is ProposalStatus.ADMITTED_FOR_SUPERVISOR_REVIEW
    assert result.rejection_codes == ()
    assert result.authorizes_execution is False


def test_proposal_rejects_stale_organisation_epoch_and_constitution_mismatch():
    stale = check(proposal(), current_organisation_epoch=5)
    wrong = check(proposal(), current_constitution_digest="c" * 64)
    assert RejectionCode.STALE_ORGANISATION_EPOCH in stale.rejection_codes
    assert RejectionCode.CONSTITUTION_MISMATCH in wrong.rejection_codes


def test_proposal_rejects_stale_calibration_and_expiry():
    stale = check(proposal(), current_calibration_epoch="cal-10")
    expired = check(proposal(expires_at_ns=100), now_ns=100)
    assert RejectionCode.CALIBRATION_EPOCH_MISMATCH in stale.rejection_codes
    assert RejectionCode.EXPIRED in expired.rejection_codes


def test_proposal_requires_resolvable_invocation_trace_and_rollback_references():
    result = check(
        proposal(),
        available_model_invocation_receipts=frozenset(),
        available_joint_trace_refs=frozenset(),
        available_rollback_refs=frozenset(),
    )
    assert RejectionCode.MODEL_RECEIPT_UNRESOLVED in result.rejection_codes
    assert RejectionCode.JOINT_TRACE_UNRESOLVED in result.rejection_codes
    assert RejectionCode.ROLLBACK_UNAVAILABLE in result.rejection_codes


def test_proposal_rejects_unadmitted_configuration_and_resource_envelope_violations():
    item = proposal(candidate_configuration_id="cfg-unknown", resource_estimates={
        "energy_j": 2.0, "peak_temperature_k": 330.0, "memory_bytes": 9000, "latency_ns": 6_000_000
    })
    result = check(item)
    assert set(result.rejection_codes) == {
        RejectionCode.CONFIGURATION_NOT_ADMITTED, RejectionCode.ENERGY_LIMIT,
        RejectionCode.TEMPERATURE_LIMIT, RejectionCode.MEMORY_LIMIT, RejectionCode.LATENCY_LIMIT,
    }


def test_proposal_rejects_nonfinite_and_negative_uncertainty():
    data = proposal_mapping()
    data["expected_benefit"] = float("nan")
    with pytest.raises(ValueError):
        OrganisationProposal.from_mapping(data)
    data = proposal_mapping()
    data["uncertainty_radius"] = -0.1
    with pytest.raises(ValueError):
        OrganisationProposal.from_mapping(data)


def test_schema_forbids_authorization_and_execution_fields():
    schema = json.loads((ROOT / "schemas" / "organisation_proposal_v0.1.schema.json").read_text())
    properties = schema["properties"]
    assert schema["additionalProperties"] is False
    assert "authorization" not in properties
    assert "execution_command" not in properties
