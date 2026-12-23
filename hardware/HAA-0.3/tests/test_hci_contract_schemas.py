import json
from pathlib import Path

from jsonschema import Draft202012Validator


SCHEMA_DIR = Path(__file__).parents[1] / "schemas"


def load_schema(name):
    schema = json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def test_optical_state_report_schema_is_valid_2020_12():
    load_schema("optical_state_report.v0.7.schema.json")


def test_presentation_plan_schema_is_valid_2020_12():
    load_schema("presentation_plan.v0.7.schema.json")


def test_neural_evidence_window_schema_is_valid_2020_12():
    load_schema("neural_evidence_window.v0.7.schema.json")


def test_presentation_plan_cannot_expose_low_level_source_control_fields():
    schema = load_schema("presentation_plan.v0.7.schema.json")
    validator = Draft202012Validator(schema)
    invalid = {
        "plan_id":"p1","intent_id":"i1","intent_version":1,"content_ref":"content:1",
        "anchor_mode":"WORLD_LOCKED","target_frame_id":"world","created_at_ns":1,"expires_at_ns":2,
        "max_optical_state_age_ns":1,"max_pose_age_ns":1,"max_clock_uncertainty_ns":1,
        "max_pose_error_bound_m":0.01,"allowed_fallbacks":["AUDIO"],"source_enable":True
    }
    assert list(validator.iter_errors(invalid))


def test_neural_window_requires_quality_and_clock_lineage_fields():
    schema = load_schema("neural_evidence_window.v0.7.schema.json")
    validator = Draft202012Validator(schema)
    invalid = {"window_id":"w1","sensor_id":"afe1"}
    assert list(validator.iter_errors(invalid))
