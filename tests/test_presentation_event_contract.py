from __future__ import annotations

import json
from pathlib import Path

import pytest

jsonschema = pytest.importorskip("jsonschema")

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "presentation_event_v1.schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
VALIDATOR = jsonschema.Draft202012Validator(SCHEMA)


def base_event(kind="PRESENTATION_PROPOSED", effect="PROPOSED", semantics="DECISION_TIME"):
    return {
        "schema_version": "oranthra.presentation.event.v1",
        "event_id": "event:proposal:1",
        "episode_id": "episode:visor:1",
        "trace_id": "trace:task:1",
        "plan_id": "plan:1",
        "event_kind": kind,
        "producer": {"producer_id": "iipe:local", "component": "IIPE"},
        "producer_sequence": 1,
        "event_time": {
            "time_ns": 1000,
            "clock_id": "puck-clock",
            "clock_epoch": "epoch-3",
            "uncertainty_ns": 100,
            "semantics": semantics
        },
        "ingest_time": {
            "time_ns": 1200,
            "clock_id": "runtime-clock",
            "clock_epoch": "runtime-epoch-1",
            "uncertainty_ns": 50
        },
        "causal_parent_ids": [],
        "effect_state": effect,
        "evidence_class": "SYSTEM_RECORDED",
        "privacy_class": "PERSONAL",
        "semantic_action": {
            "modality": "VISUAL",
            "content_ref": "content:spatial-reticle",
            "anchor_mode": "WORLD_LOCKED",
            "target_frame_id": "world",
            "region": "FOVEAL",
            "detail_class": "NORMAL",
            "focus_class": "FIXED_FOCUS",
            "priority": 4,
            "expires_at_ns": 5000,
            "explicit_fallback_refs": ["fallback:head-locked", "fallback:audio"]
        }
    }


def errors(record):
    return list(VALIDATOR.iter_errors(record))


def test_semantic_proposal_is_valid_without_hardware_fields():
    record = base_event()
    assert errors(record) == []


def test_admission_requires_optical_configuration_and_calibration():
    record = base_event("PRESENTATION_ADMITTED", "ADMITTED")
    record["admission"] = {
        "decision": "ADMITTED",
        "reason_codes": [],
        "fallback_action_ref": None,
        "optical_state_report_ref": "optical-state:1"
    }
    record["optical_configuration_sha256"] = "a" * 64
    record["calibration_refs"] = ["cal:ode:1", "cal:pose:1"]
    assert errors(record) == []


def test_scanout_receipt_has_scanout_time_not_proposal_time():
    record = base_event("SCANOUT_RECEIPT", "SCANNED_OUT", "SCANOUT_TIME")
    record["producer"]["component"] = "DISPLAY_CONTROLLER"
    record["physical_effect"] = {
        "compositor_frame_id": "frame:181",
        "scanout_sequence": 181,
        "provider_receipt_ref": "display-receipt:181",
        "output_status": "REPORTED",
        "measurement_refs": []
    }
    assert errors(record) == []


def test_optical_measurement_requires_measured_evidence_and_raw_artifact():
    record = base_event("OPTICAL_MEASUREMENT", "MEASURED", "MEASUREMENT_TIME")
    record["producer"]["component"] = "OPTICAL_METROLOGY"
    record["evidence_class"] = "MEASURED_BENCH"
    record["raw_artifact_sha256"] = "b" * 64
    record["optical_configuration_sha256"] = "a" * 64
    record["calibration_refs"] = ["cal:photometer:1", "cal:pupil-stage:1"]
    record["physical_effect"] = {
        "provider_receipt_ref": "display-receipt:181",
        "output_status": "REPORTED",
        "measurement_refs": ["measurement:eyebox-map:1"]
    }
    assert errors(record) == []


def test_optical_measurement_cannot_be_labelled_only_system_recorded():
    record = base_event("OPTICAL_MEASUREMENT", "MEASURED", "MEASUREMENT_TIME")
    record["producer"]["component"] = "OPTICAL_METROLOGY"
    record["physical_effect"] = {"output_status": "REPORTED", "measurement_refs": ["m:1"]}
    record["raw_artifact_sha256"] = "b" * 64
    record["optical_configuration_sha256"] = "a" * 64
    record["calibration_refs"] = ["cal:1"]
    assert errors(record)


def test_scanout_cannot_reuse_decision_time_semantics():
    record = base_event("SCANOUT_RECEIPT", "SCANNED_OUT", "DECISION_TIME")
    record["producer"]["component"] = "DISPLAY_CONTROLLER"
    record["physical_effect"] = {"output_status": "REPORTED"}
    assert errors(record)


def test_presentation_event_rejects_low_level_source_controls():
    record = base_event()
    record["source_enable"] = True
    assert errors(record)


def test_causal_parent_ids_are_unique():
    record = base_event()
    record["causal_parent_ids"] = ["event:1", "event:1"]
    assert errors(record)


def test_nonvisual_output_receipt_uses_provider_output_time():
    record = base_event("NONVISUAL_OUTPUT_RECEIPT", "OUTPUT_REPORTED", "OUTPUT_TIME")
    record["producer"] = {
        "producer_id": "audio-output:local",
        "component": "INTERACTION_OUTPUT_PROVIDER",
    }
    record["physical_effect"] = {
        "modality": "AUDIO",
        "provider_receipt_ref": "audio-receipt:1",
        "output_status": "REPORTED",
    }
    assert errors(record) == []


def test_nonvisual_admission_uses_provider_config_not_optical_config():
    record = base_event("PRESENTATION_ADMITTED", "ADMITTED")
    record["producer"] = {
        "producer_id": "haptic-output:local",
        "component": "INTERACTION_OUTPUT_PROVIDER",
    }
    record["admission"] = {
        "decision": "ADMITTED",
        "reason_codes": [],
        "fallback_action_ref": None,
        "optical_state_report_ref": None,
    }
    record.pop("optical_configuration_sha256")
    record.pop("calibration_refs")
    record["provider_configuration_sha256"] = "d" * 64
    record["provider_calibration_refs"] = ["cal:haptic-provider:1"]
    assert errors(record) == []


def test_nonvisual_output_receipt_requires_supported_nonvisual_modality():
    record = base_event("NONVISUAL_OUTPUT_RECEIPT", "OUTPUT_REPORTED", "OUTPUT_TIME")
    record["producer"]["component"] = "INTERACTION_OUTPUT_PROVIDER"
    record["physical_effect"] = {
        "modality": "VISUAL",
        "provider_receipt_ref": "provider-receipt:1",
        "output_status": "REPORTED",
    }
    assert errors(record)


def test_nonvisual_output_receipt_requires_provider_receipt():
    record = base_event("NONVISUAL_OUTPUT_RECEIPT", "OUTPUT_REPORTED", "OUTPUT_TIME")
    record["producer"]["component"] = "INTERACTION_OUTPUT_PROVIDER"
    record["physical_effect"] = {
        "modality": "HAPTIC",
        "output_status": "REPORTED",
    }
    assert errors(record)
