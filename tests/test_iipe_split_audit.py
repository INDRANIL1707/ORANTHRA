import pytest

from training.iipe.split_audit import audit_sequence_records


def row(sequence, split, participant, session, order=None):
    value = {
        "sequence_id": sequence,
        "split": split,
        "participant_id": participant,
        "session_id": session,
        "task_id": "task-navigation",
        "stimulus_id": "stimulus-a",
    }
    if order is not None:
        value["session_order"] = order
    return value


def test_participant_disjoint_audit_passes():
    records = [
        row("s1", "train", "p1", "p1-s1"),
        row("s2", "validation", "p2", "p2-s1"),
        row("s3", "test", "p3", "p3-s1"),
    ]
    report = audit_sequence_records(records)
    assert report["status"] == "PASS"
    assert report["sequence_count"] == 3


def test_participant_leakage_is_rejected():
    records = [
        row("s1", "train", "p1", "p1-s1"),
        row("s2", "test", "p1", "p1-s2"),
    ]
    with pytest.raises(ValueError, match="participant leakage"):
        audit_sequence_records(records)


def test_session_forward_allows_same_participant_only_in_forward_order():
    records = [
        row("s1", "train", "p1", "p1-s1", 1),
        row("s2", "validation", "p1", "p1-s2", 2),
        row("s3", "test", "p1", "p1-s3", 3),
    ]
    report = audit_sequence_records(records, mode="session_forward")
    assert report["status"] == "PASS"


def test_session_forward_rejects_future_session_in_train():
    records = [
        row("s1", "train", "p1", "p1-s3", 3),
        row("s2", "validation", "p1", "p1-s2", 2),
    ]
    with pytest.raises(ValueError, match="non-forward session order"):
        audit_sequence_records(records, mode="session_forward")


def test_sequence_duplicate_and_session_identity_are_rejected():
    with pytest.raises(ValueError, match="duplicate sequence_id"):
        audit_sequence_records([
            row("same", "train", "p1", "p1-s1"),
            row("same", "train", "p1", "p1-s1"),
        ])
    with pytest.raises(ValueError, match="multiple participants"):
        audit_sequence_records([
            row("s1", "train", "p1", "same-session"),
            row("s2", "validation", "p2", "same-session"),
        ])


def test_stimulus_holdout_is_optional_and_explicit():
    records = [
        row("s1", "train", "p1", "p1-s1"),
        row("s2", "test", "p2", "p2-s1"),
    ]
    assert audit_sequence_records(records)["status"] == "PASS"
    with pytest.raises(ValueError, match="stimulus leakage"):
        audit_sequence_records(records, stimulus_disjoint=True)
