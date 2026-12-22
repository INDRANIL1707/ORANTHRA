import json
from pathlib import Path

import pytest

from oranthra.calibration_graph import (
    CalibrationGraph,
    CalibrationLevel,
    CalibrationRecord,
    CalibrationStatus,
    EvidenceClass,
)


ROOT = Path(__file__).resolve().parents[1]


def record(
    record_id,
    level,
    *,
    parents=(),
    fingerprints=None,
    triggers=("configuration_changed",),
    valid_from=0,
    valid_until=10_000,
):
    return CalibrationRecord(
        record_id=record_id,
        level=level,
        kind=f"{record_id}-kind",
        parent_ids=tuple(parents),
        fingerprints=tuple(sorted((fingerprints or {"device": "rev-A"}).items())),
        invalidation_triggers=tuple(triggers),
        created_at_ns=0,
        valid_from_ns=valid_from,
        valid_until_ns=valid_until,
        evidence_class=EvidenceClass.MEASURED_BENCH,
        source_sha256=("a" * 64,),
        units=(("temperature", "K"),),
    )


def current(**overrides):
    values = {
        "device": "rev-A",
        "instrument": "cert-1",
        "afe": "afe-1",
        "camera": "cam-1",
        "clock": "epoch-1",
        "model": "model-1",
    }
    values.update(overrides)
    return values


def build_graph():
    c0 = record(
        "cal-c0",
        CalibrationLevel.C0_REFERENCE,
        fingerprints={"instrument": "cert-1"},
        triggers=("instrument_recalibrated", "reference_replaced"),
    )
    audio = record(
        "cal-c1-audio",
        CalibrationLevel.C1_CHANNEL_TRANSFER,
        parents=("cal-c0",),
        fingerprints={"afe": "afe-1", "device": "rev-A"},
        triggers=("afe_replaced", "gain_changed", "firmware_changed"),
    )
    spatial = record(
        "cal-c2-spatial",
        CalibrationLevel.C2_TIME_GEOMETRY,
        parents=("cal-c0",),
        fingerprints={"camera": "cam-1", "clock": "epoch-1"},
        triggers=("frame_remount", "camera_moved", "clock_reset", "hinge_flex"),
    )
    model = record(
        "cal-c3-model",
        CalibrationLevel.C3_MODEL_UNCERTAINTY,
        parents=("cal-c1-audio",),
        fingerprints={"model": "model-1"},
        triggers=("model_updated", "preprocess_changed", "label_changed", "split_changed"),
    )
    return CalibrationGraph((model, spatial, audio, c0))


def test_record_mapping_round_trip_and_hash_are_stable():
    source = record("cal-1", CalibrationLevel.C0_REFERENCE)
    rebuilt = CalibrationRecord.from_mapping(source.to_mapping())
    assert rebuilt == source
    assert rebuilt.record_sha256 == source.record_sha256


def test_graph_accepts_out_of_order_records_and_is_deterministic():
    graph_a = build_graph()
    graph_b = build_graph()
    assert tuple(x.record_id for x in graph_a.records) == tuple(x.record_id for x in graph_b.records)
    assert graph_a.graph_sha256 == graph_b.graph_sha256


def test_missing_parent_is_rejected():
    orphan = record("orphan", CalibrationLevel.C1_CHANNEL_TRANSFER, parents=("missing",))
    with pytest.raises(ValueError, match="missing parents"):
        CalibrationGraph((orphan,))


def test_dependency_cycle_is_rejected():
    a = record("a", CalibrationLevel.C0_REFERENCE, parents=("b",))
    b = record("b", CalibrationLevel.C1_CHANNEL_TRANSFER, parents=("a",))
    with pytest.raises(ValueError, match="cycle"):
        CalibrationGraph((a, b))


def test_duplicate_record_ids_are_rejected():
    a = record("same", CalibrationLevel.C0_REFERENCE)
    with pytest.raises(ValueError, match="duplicate"):
        CalibrationGraph((a, a))


def test_valid_graph_is_usable_but_never_authorizes_execution():
    report = build_graph().assess(current_fingerprints=current(), now_ns=100)
    assert report.is_usable("cal-c0")
    assert report.is_usable("cal-c1-audio")
    assert report.is_usable("cal-c2-spatial")
    assert report.is_usable("cal-c3-model")
    assert report.authorizes_execution is False


def test_frame_remount_invalidates_spatial_branch_only():
    report = build_graph().assess(
        current_fingerprints=current(),
        changed_triggers=("frame_remount",),
        now_ns=100,
    )
    assert report.status_for("cal-c2-spatial") is CalibrationStatus.STALE
    assert report.status_for("cal-c3-model") is CalibrationStatus.VALID
    assert report.status_for("cal-c1-audio") is CalibrationStatus.VALID


def test_afe_change_invalidates_channel_and_dependent_model_only():
    report = build_graph().assess(
        current_fingerprints=current(),
        changed_triggers=("afe_replaced",),
        now_ns=100,
    )
    assert report.status_for("cal-c1-audio") is CalibrationStatus.STALE
    assert report.status_for("cal-c3-model") is CalibrationStatus.DEPENDENCY_INVALID
    assert report.status_for("cal-c2-spatial") is CalibrationStatus.VALID


def test_reference_instrument_change_invalidates_all_dependent_records():
    report = build_graph().assess(
        current_fingerprints=current(instrument="cert-2"),
        now_ns=100,
    )
    assert report.status_for("cal-c0") is CalibrationStatus.STALE
    assert report.status_for("cal-c1-audio") is CalibrationStatus.DEPENDENCY_INVALID
    assert report.status_for("cal-c2-spatial") is CalibrationStatus.DEPENDENCY_INVALID
    assert report.status_for("cal-c3-model") is CalibrationStatus.DEPENDENCY_INVALID


def test_missing_current_fingerprint_is_unverified_and_fails_closed():
    fingerprints = current()
    del fingerprints["camera"]
    report = build_graph().assess(current_fingerprints=fingerprints, now_ns=100)
    assert report.status_for("cal-c2-spatial") is CalibrationStatus.UNVERIFIED
    assert report.status_for("cal-c1-audio") is CalibrationStatus.VALID


def test_expired_and_not_yet_valid_records_are_distinguished():
    expired = record("expired", CalibrationLevel.C0_REFERENCE, valid_from=0, valid_until=10)
    future = record("future", CalibrationLevel.C0_REFERENCE, valid_from=200, valid_until=300)
    graph = CalibrationGraph((expired, future))
    report = graph.assess(current_fingerprints=current(), now_ns=100)
    assert report.status_for("expired") is CalibrationStatus.EXPIRED
    assert report.status_for("future") is CalibrationStatus.NOT_YET_VALID


def test_fingerprint_mismatch_stales_record_without_global_invalidation():
    report = build_graph().assess(current_fingerprints=current(camera="cam-2"), now_ns=100)
    assert report.status_for("cal-c2-spatial") is CalibrationStatus.STALE
    assert report.status_for("cal-c1-audio") is CalibrationStatus.VALID


def test_record_rejects_bad_hash_and_empty_invalidation_contract():
    with pytest.raises(ValueError, match="SHA-256"):
        CalibrationRecord(
            record_id="bad-hash", level=CalibrationLevel.C0_REFERENCE, kind="instrument",
            parent_ids=(), fingerprints=(("instrument", "cert"),),
            invalidation_triggers=("instrument_replaced",), created_at_ns=0,
            valid_from_ns=0, valid_until_ns=None, evidence_class=EvidenceClass.MEASURED_BENCH,
            source_sha256=("not-a-hash",), units=(),
        )
    with pytest.raises(ValueError, match="invalidation trigger"):
        CalibrationRecord(
            record_id="no-trigger", level=CalibrationLevel.C0_REFERENCE, kind="instrument",
            parent_ids=(), fingerprints=(("instrument", "cert"),),
            invalidation_triggers=(), created_at_ns=0, valid_from_ns=0,
            valid_until_ns=None, evidence_class=EvidenceClass.MEASURED_BENCH,
            source_sha256=(), units=(),
        )


def test_schema_is_closed_and_contains_no_authority_fields():
    schema = json.loads((ROOT / "schemas" / "calibration_record_v1.schema.json").read_text())
    assert schema["additionalProperties"] is False
    assert "authorization" not in schema["properties"]
    assert "execution_command" not in schema["properties"]


def test_bad_timestamp_and_empty_current_fingerprint_fail_closed():
    record_obj = record("record", CalibrationLevel.C0_REFERENCE)
    with pytest.raises(ValueError):
        CalibrationGraph((record_obj,)).assess(current_fingerprints=current(), now_ns=-1)
    with pytest.raises(ValueError):
        CalibrationGraph((record_obj,)).assess(current_fingerprints={"device": ""}, now_ns=100)
