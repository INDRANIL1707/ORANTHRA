import json
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA_DIR = Path(__file__).parents[1] / "schemas"


def load(name):
    value = json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(value)
    return value


def valid_kernel():
    return {
        "kernel_id": "intent.resolve", "version": "1.0.0", "kind": "HYPOTHESIS",
        "input_ports": [{"name":"evidence","semantic_type":"IntentEvidence","unit":None,
                         "time_domain":"host-monotonic","privacy_class":"PERSONAL",
                         "coordinate_frame":None,"evidence_required":True}],
        "output_ports": [{"name":"hypothesis","semantic_type":"IntentHypothesis","unit":None,
                          "time_domain":"host-monotonic","privacy_class":"PERSONAL",
                          "coordinate_frame":None,"evidence_required":True}],
        "state_model": {"scope":"TASK","read_set":["task.context"],"write_set":[],"commit_mode":"NONE"},
        "effect_class":"PURE", "privacy_ceiling":"PERSONAL",
        "evidence_policy":{"provenance_required":True,"preserve_source_evidence":True,"allow_hypothesis_only":True},
        "temporal_contract":{"deadline_class":"SOFT","deadline_ns":None,"max_input_age_ns":100,
                             "max_clock_uncertainty_ns":10,"output_ttl_ns":1000,"late_policy":"ABSTAIN"},
        "resource_profile":{"cpu_estimate_us":100,"gpu_estimate_us":None,"npu_estimate_us":None,
                            "dsp_estimate_us":None,"memory_bytes":1024,"network_bytes":0,
                            "power_estimate_mw":None,"thermal_zone_refs":[],"placement_constraints":["DEVICE_LOCAL"],
                            "evidence_class":"ASSUMED","operating_corner":"unknown"},
        "privacy_policy":{"data_classes":["PERSONAL"],"locality":"DEVICE_ONLY","retention_class":"TASK_LIFETIME",
                           "raw_payload_export_allowed":False},
        "failure_policy":{"on_invalid_input":"ABSTAIN","on_timeout":"CANCEL","on_missing_dependency":"FAIL",
                           "cancellation_supported":True,"idempotent":True,"retry_limit":0},
        "implementation":{"implementation_id":"reference","implementation_version":"0.1",
                           "implementation_kind":"DETERMINISTIC_CODE","artifact_sha256":None,
                           "provenance_ref":"repo://src/oranthra/kei"},
        "declassification_ref":None,"cancellation_supported":True,"idempotent":True
    }


def valid_graph():
    return {
        "graph_id":"g1","graph_version":1,"intent_id":"i1","task_id":"t1","state_snapshot_id":"s1",
        "created_at_ns":10,"expires_at_ns":1000,
        "nodes":[{"invocation_id":"n1","kernel_id":"intent.resolve","kernel_version":"1.0.0",
                  "input_refs":["evidence:e1"],"depends_on":[],"state_base_version":1,
                  "optional":False,"placement_hint":"DEVICE_LOCAL"}],
        "edges":[],"effect_ceiling":"PURE","privacy_ceiling":"PERSONAL",
        "required_capabilities":[],"cancellation_token_ref":"cancel:1","provenance_ref":"repo://graph:g1"
    }


def valid_intent():
    return {
        "intent_id":"i1","version":1,"state_version":1,"principal_id":"u1","status":"CAPTURED",
        "goal":"inspect the motor","source_evidence_refs":["e1"],"modalities":["voice"],"device_history":["phone"],
        "hypothesis_refs":[],"correction_refs":[],"task_capsule_refs":[],"commitment_receipt_refs":[],
        "authorization_refs":[],"action_request_refs":[],"provider_receipt_refs":[],"provider_result_refs":[],
        "verified_outcome_refs":[],"created_at_ns":10,"updated_at_ns":10,"valid_until_ns":1000,
        "authority_state":"NO_AUTHORITY","last_event_id":"ev1","privacy_scope":"TASK_SCOPE"
    }


def test_all_kei_schemas_are_valid_2020_12_schemas():
    for name in ("intelligence_kernel_v1.schema.json", "kei_execution_graph_v1.schema.json", "persistent_intent_v1.schema.json"):
        load(name)


def test_valid_kernel_contract_passes():
    assert list(Draft202012Validator(load("intelligence_kernel_v1.schema.json")).iter_errors(valid_kernel())) == []


def test_pure_kernel_cannot_have_state_writes_in_json_contract():
    value = valid_kernel()
    value["state_model"]["write_set"] = ["task.progress"]
    errors = list(Draft202012Validator(load("intelligence_kernel_v1.schema.json")).iter_errors(value))
    assert errors


def test_hard_deadline_requires_an_explicit_deadline_value():
    value = valid_kernel()
    value["temporal_contract"].update({"deadline_class":"HARD","deadline_ns":None})
    assert list(Draft202012Validator(load("intelligence_kernel_v1.schema.json")).iter_errors(value))


def test_valid_finite_graph_contract_passes():
    assert list(Draft202012Validator(load("kei_execution_graph_v1.schema.json")).iter_errors(valid_graph())) == []


def test_data_edge_requires_typed_ports():
    value = valid_graph()
    value["edges"] = [{"from_invocation":"n1","to_invocation":"n2","kind":"DATA"}]
    assert list(Draft202012Validator(load("kei_execution_graph_v1.schema.json")).iter_errors(value))


def test_valid_persistent_intent_contract_passes():
    assert list(Draft202012Validator(load("persistent_intent_v1.schema.json")).iter_errors(valid_intent())) == []


def test_denied_authorization_is_a_first_class_intent_state():
    value = valid_intent()
    value["status"] = "DENIED"
    assert list(Draft202012Validator(load("persistent_intent_v1.schema.json")).iter_errors(value)) == []
