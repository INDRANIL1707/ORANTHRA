import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from oranthra.intent_runtime import (
    EvidenceQuality,
    EvidenceRole,
    ExperienceState,
    ExperienceStateMachine,
    IntentArbiter,
    IntentEvidence,
    IntentPolicy,
)
from oranthra.intent_command_bridge import OperationBinding
from oranthra.os_layer import CommandRisk

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "schemas"


def schema(name):
    document = json.loads((SCHEMAS / name).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(document)
    return Draft202012Validator(document)


def valid_evidence():
    return IntentEvidence(
        evidence_id="ev-command-1", event_id="event-1", source_id="microphone-1",
        channel="voice", candidate_id="candidate-1", role=EvidenceRole.COMMAND,
        observed_at_ns=100, timestamp_uncertainty_ns=5, valid_for_ns=500,
        quality=EvidenceQuality.VALID, confidence=0.9, provenance_ref="trace:1",
        action="document.open",
    )


def test_all_os_json_schemas_are_draft_2020_12_valid():
    for path in sorted(SCHEMAS.glob("os_*_v1.schema.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        assert document["$schema"] == "https://json-schema.org/draft/2020-12/schema"
        Draft202012Validator.check_schema(document)


def test_evidence_contract_round_trips_from_typed_runtime():
    value = valid_evidence().to_dict()
    schema("os_intent_evidence_v1.schema.json").validate(value)
    invalid = dict(value)
    invalid["timestamp_uncertainty_ns"] = -1
    with pytest.raises(Exception):
        schema("os_intent_evidence_v1.schema.json").validate(invalid)


def test_activation_evidence_contract_cannot_be_marked_indirect():
    value = valid_evidence().to_dict()
    value.update({"role": "activation", "is_direct_user_input": False})
    with pytest.raises(Exception):
        schema("os_intent_evidence_v1.schema.json").validate(value)


def test_intent_hypothesis_is_model_neutral_but_cannot_smuggle_authority():
    value = {
        "schema_version": "os.intent-hypothesis.v1",
        "intent_id": "intent-1", "candidate_id": "candidate-1",
        "parent_intent_id": None, "goal": "Open the quarterly document",
        "action": "document.open", "target_ref": "spatial:document:q4",
        "parameters": {"presentation": "world_relative"},
        "evidence_refs": ["ev-command-1", "ev-target-1"],
        "producer": {"layer": "interaction_model", "component_id": "conversation", "version": "0.1", "run_id": "run-1"},
        "created_at_ns": 100, "expires_at_ns": 1000, "risk": "low",
        "status": "proposed", "reason_codes": []
    }
    validator = schema("os_intent_hypothesis_v1.schema.json")
    validator.validate(value)
    forged = dict(value, execution_permit="grant")
    with pytest.raises(Exception):
        validator.validate(forged)
    no_action = dict(value, action=None)
    with pytest.raises(Exception):
        validator.validate(no_action)


def test_assessment_contract_preserves_provenance_and_requires_authority_gate():
    items = [
        IntentEvidence("e1", "ev1", "mic", "voice", "c1", EvidenceRole.COMMAND, 100, 1, 500,
                      EvidenceQuality.VALID, 0.9, "trace:1", action="document.open"),
        IntentEvidence("e2", "ev2", "eye", "gaze", "c1", EvidenceRole.TARGET, 105, 1, 500,
                      EvidenceQuality.VALID, 0.9, "trace:2", target_id="spatial:doc:1", frame_id="world:1", calibration_epoch="cal:1"),
        IntentEvidence("e3", "ev3", "hand", "gesture", "c1", EvidenceRole.ACTIVATION, 110, 1, 500,
                      EvidenceQuality.VALID, 0.9, "trace:3", is_direct_user_input=True),
    ]
    policy = IntentPolicy(
        required_roles=frozenset({EvidenceRole.COMMAND, EvidenceRole.TARGET, EvidenceRole.ACTIVATION}),
        max_temporal_skew_ns=100, max_evidence_age_ns=500,
        min_confidence_by_role={EvidenceRole.COMMAND: 0.7, EvidenceRole.TARGET: 0.7, EvidenceRole.ACTIVATION: 0.7},
        min_independent_channels=2,
    )
    assessment = IntentArbiter.assess(items, now_ns=120, policy=policy)
    value = assessment.to_dict()
    schema("os_intent_assessment_v1.schema.json").validate(value)
    assert value["supporting_evidence_ids"] == ["e1", "e2", "e3"]
    assert "authority_gate_required" in value["reason_codes"]
    forged = dict(value, execution_permit="permit-1")
    with pytest.raises(Exception):
        schema("os_intent_assessment_v1.schema.json").validate(forged)


def test_spatial_target_contract_requires_frame_provenance_for_tracked_pose():
    value = {
        "schema_version": "os.spatial-target.v1", "target_id": "spatial:doc:1",
        "kind": "virtual_object", "semantic_label": "Quarterly document",
        "anchor_ref": "scene-entity:18",
        "frame_binding": {"frame_id": "world:session-4", "calibration_epoch": "cal-8",
                           "observed_at_ns": 10, "timestamp_uncertainty_ns": 2,
                           "position_m": [0.1, 0.2, 0.3], "orientation_xyzw": [0, 0, 0, 1],
                           "position_uncertainty_m": 0.01, "orientation_uncertainty_rad": 0.02},
        "affordances": ["open", "move", "pin"], "source_event_refs": ["camera:4", "gaze:12"],
        "privacy": "personal", "lifecycle": "tracked", "expires_at_ns": 100
    }
    validator = schema("os_spatial_target_v1.schema.json")
    validator.validate(value)
    invalid = dict(value, frame_binding=None)
    with pytest.raises(Exception):
        validator.validate(invalid)


def test_experience_state_schema_matches_runtime_transition_and_unknown_is_explicit():
    machine = ExperienceStateMachine()
    machine.transition(ExperienceState.ATTENTION_CANDIDATE, expected_version=0, now_ns=1, reason="attention")
    machine.transition(ExperienceState.INTENT_CANDIDATE, expected_version=1, now_ns=2, reason="intent", intent_id="i-1")
    machine.transition(ExperienceState.PREVIEWED, expected_version=2, now_ns=3, reason="preview")
    machine.transition(ExperienceState.AWAITING_AUTHORITY, expected_version=3, now_ns=4, reason="policy")
    machine.transition(ExperienceState.EXECUTING, expected_version=4, now_ns=5, reason="dispatch")
    unknown = machine.transition(ExperienceState.UNKNOWN, expected_version=5, now_ns=6, reason="result-timeout")
    value = unknown.to_dict()
    schema("os_experience_state_v1.schema.json").validate(value)
    assert value["state"] == "unknown"


def test_operation_binding_contract_uses_deployment_owned_capability_and_risk():
    value = OperationBinding("document.open", "document.open", CommandRisk.MEDIUM, True).to_dict()
    schema("os_operation_binding_v1.schema.json").validate(value)
    forged = dict(value, execution_permit="permit")
    with pytest.raises(Exception):
        schema("os_operation_binding_v1.schema.json").validate(forged)
    wrong_risk = dict(value, risk=4)
    with pytest.raises(Exception):
        schema("os_operation_binding_v1.schema.json").validate(wrong_risk)
