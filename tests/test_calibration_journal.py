from __future__ import annotations

import pytest

from oranthra.calibration_graph import (
    CalibrationGraph,
    CalibrationLevel,
    CalibrationRecord,
    CalibrationStatus,
    EvidenceClass,
)
from oranthra.calibration_journal import CalibrationEventPublisher
from oranthra.runtime import DurableJournal


def record(record_id, level, *, parents=(), fingerprints=None, triggers=("changed",)):
    return CalibrationRecord(
        record_id=record_id,
        level=level,
        kind=record_id,
        parent_ids=tuple(parents),
        fingerprints=tuple(sorted((fingerprints or {"device": "rev-A"}).items())),
        invalidation_triggers=tuple(triggers),
        created_at_ns=0,
        valid_from_ns=0,
        valid_until_ns=None,
        evidence_class=EvidenceClass.MEASURED_BENCH,
        source_sha256=("a" * 64,),
        units=(),
    )


def graph():
    root = record("root", CalibrationLevel.C0_REFERENCE, fingerprints={"instrument": "cert-1"})
    audio = record(
        "audio", CalibrationLevel.C1_CHANNEL_TRANSFER, parents=("root",),
        fingerprints={"afe": "afe-1"}, triggers=("afe_replaced",),
    )
    spatial = record(
        "spatial", CalibrationLevel.C2_TIME_GEOMETRY, parents=("root",),
        fingerprints={"camera": "cam-1"}, triggers=("frame_remount",),
    )
    model = record(
        "model", CalibrationLevel.C3_MODEL_UNCERTAINTY, parents=("audio",),
        fingerprints={"model": "model-1"}, triggers=("model_updated",),
    )
    return CalibrationGraph((root, audio, spatial, model))


def assess(g, *, triggers=(), now=100):
    return g.assess(
        current_fingerprints={
            "instrument": "cert-1", "afe": "afe-1",
            "camera": "cam-1", "model": "model-1",
        },
        changed_triggers=triggers,
        now_ns=now,
    )


def test_initial_assessment_is_journaled_once_and_retry_is_idempotent(tmp_path):
    g = graph()
    journal = DurableJournal(tmp_path / "events.jsonl")
    publisher = CalibrationEventPublisher(g, journal)
    first = publisher.publish(assess(g))
    assert len(first) == 4
    assert journal.sequence == 4
    assert all(item.previous_status is None for item in first)
    assert all(item.current_status is CalibrationStatus.VALID for item in first)
    assert publisher.publish(assess(g)) == ()
    assert journal.sequence == 4


def test_transition_event_records_precise_reason_and_does_not_invalidate_other_branches(tmp_path):
    g = graph()
    journal = DurableJournal(tmp_path / "events.jsonl")
    publisher = CalibrationEventPublisher(g, journal)
    publisher.publish(assess(g))
    transition = publisher.publish(assess(g, triggers=("frame_remount",), now=101))
    assert len(transition) == 1
    assert transition[0].record_id == "spatial"
    assert transition[0].previous_status is CalibrationStatus.VALID
    assert transition[0].current_status is CalibrationStatus.STALE
    stored = journal.records[-1]
    assert stored.event_type == "calibration.status_changed"
    assert "frame_remount" in stored.payload["reasons"][0]
    assert journal.verify()


def test_restarted_publisher_replays_journal_and_does_not_duplicate_events(tmp_path):
    g = graph()
    path = tmp_path / "events.jsonl"
    journal = DurableJournal(path)
    publisher = CalibrationEventPublisher(g, journal)
    publisher.publish(assess(g))
    before = journal.sequence

    recovered = DurableJournal(path)
    restarted = CalibrationEventPublisher(g, recovered)
    assert restarted.publish(assess(g)) == ()
    assert recovered.sequence == before
    change = restarted.publish(assess(g, triggers=("afe_replaced",), now=105))
    assert [item.record_id for item in change] == ["audio", "model"]
    assert recovered.verify()


def test_publisher_rejects_report_from_different_graph(tmp_path):
    first = graph()
    other = CalibrationGraph((
        record("different", CalibrationLevel.C0_REFERENCE, fingerprints={"instrument": "cert-1"}),
    ))
    publisher = CalibrationEventPublisher(first, DurableJournal(tmp_path / "events.jsonl"))
    with pytest.raises(ValueError, match="different calibration graph"):
        publisher.publish(assess(other))


def test_replay_rejects_status_chain_corruption(tmp_path):
    g = graph()
    journal = DurableJournal(tmp_path / "events.jsonl")
    publisher = CalibrationEventPublisher(g, journal)
    publisher.publish(assess(g))
    # Modify in-memory payload to simulate a corrupted decoded journal record.
    journal.records[0].payload["previous_status"] = "stale"
    with pytest.raises(ValueError, match="identity hash mismatch"):
        CalibrationEventPublisher(g, journal).publish(assess(g))


def test_replay_rejects_event_identity_hash_mismatch(tmp_path):
    g = graph()
    journal = DurableJournal(tmp_path / "events.jsonl")
    CalibrationEventPublisher(g, journal).publish(assess(g))
    journal.records[0].payload["event_id"] = "0" * 64
    with pytest.raises(ValueError, match="identity hash mismatch"):
        CalibrationEventPublisher(g, journal).publish(assess(g))


def test_graph_extension_replays_status_for_unchanged_immutable_records(tmp_path):
    original = graph()
    path = tmp_path / "events.jsonl"
    journal = DurableJournal(path)
    CalibrationEventPublisher(original, journal).publish(assess(original))

    extension = record(
        "extra-optical-reference",
        CalibrationLevel.C0_REFERENCE,
        fingerprints={"optical_instrument": "optical-cert-7"},
        triggers=("reference_replaced",),
    )
    extended = CalibrationGraph((*original.records, extension))
    fingerprints = {
        "instrument": "cert-1", "afe": "afe-1", "camera": "cam-1",
        "model": "model-1", "optical_instrument": "optical-cert-7",
    }
    recovered = DurableJournal(path)
    transitions = CalibrationEventPublisher(extended, recovered).publish(
        extended.assess(current_fingerprints=fingerprints, now_ns=110)
    )
    assert [item.record_id for item in transitions] == ["extra-optical-reference"]
    assert transitions[0].current_status is CalibrationStatus.VALID
    assert recovered.verify()


def test_reusing_record_id_for_changed_calibration_is_rejected(tmp_path):
    original = graph()
    path = tmp_path / "events.jsonl"
    journal = DurableJournal(path)
    CalibrationEventPublisher(original, journal).publish(assess(original))

    changed_audio = record(
        "audio",
        CalibrationLevel.C1_CHANNEL_TRANSFER,
        parents=("root",),
        fingerprints={"afe": "afe-2"},
        triggers=("afe_replaced",),
    )
    changed_records = [item for item in original.records if item.record_id != "audio"]
    changed_graph = CalibrationGraph((*changed_records, changed_audio))
    with pytest.raises(ValueError, match="record hash mismatch"):
        CalibrationEventPublisher(changed_graph, DurableJournal(path)).publish(
            changed_graph.assess(
                current_fingerprints={
                    "instrument": "cert-1", "afe": "afe-2",
                    "camera": "cam-1", "model": "model-1",
                },
                now_ns=120,
            )
        )
