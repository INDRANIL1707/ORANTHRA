from __future__ import annotations

import csv
import numpy as np
import pytest

pytest.importorskip("torch")

from training.iipe.train import load_archive, validate_split_manifest


def make_npz(path, *, mixed_candidate=False):
    sequence_ids = np.asarray(["seq-a", "seq-b", "seq-c"])
    candidate_ids = np.asarray(["candidate-a", "candidate-b", "candidate-c"])
    candidate_trace = np.repeat(candidate_ids[:, None], 3, axis=1)
    if mixed_candidate:
        candidate_trace[0, 1] = "candidate-other"

    event_ids = np.asarray([
        ["event-a0", "event-a1", "event-a2"],
        ["event-b0", "event-b1", "event-b2"],
        ["event-c0", "event-c1", "event-c2"],
    ])
    valid_mask = np.ones((3, 3), dtype=np.bool_)
    # An invalid measurement remains an actual event and retains candidate ID.
    valid_mask[0, 1] = False

    feature_mask = np.ones((3, 3, 4), dtype=np.bool_)
    features = np.ones((3, 3, 4), dtype=np.float32)
    np.savez_compressed(
        path,
        sequence_id=sequence_ids,
        participant_id=np.asarray(["p-a", "p-b", "p-c"]),
        session_id=np.asarray(["s-a", "s-b", "s-c"]),
        task_id=np.asarray(["task", "task", "task"]),
        candidate_id=candidate_ids,
        stimulus_id=np.asarray(["x", "y", "z"]),
        candidate_ids=candidate_trace,
        event_ids=event_ids,
        features=features,
        feature_mask=feature_mask,
        source_ids=np.ones((3, 3), dtype=np.int64),
        event_type_ids=np.ones((3, 3), dtype=np.int64),
        role_ids=np.ones((3, 3), dtype=np.int64),
        quality=np.ones((3, 3, 5), dtype=np.float32),
        time_features=np.zeros((3, 3, 3), dtype=np.float32),
        valid_mask=valid_mask,
        intent_labels=np.asarray([
            [0, 1, 1],
            [0, 1, 0],
            [0, 1, 0],
        ], dtype=np.int64),
        target_labels=np.zeros((3, 3), dtype=np.int64),
        state_labels=np.zeros((3, 3), dtype=np.int64),
        abstain_labels=np.zeros((3, 3), dtype=np.int64),
    )


def make_split_manifest(path, *, candidate_override=None):
    rows = [
        ("seq-a", "train", "p-a", "s-a", "task", "candidate-a", "x"),
        ("seq-b", "validation", "p-b", "s-b", "task",
         candidate_override or "candidate-b", "y"),
        ("seq-c", "test", "p-c", "s-c", "task", "candidate-c", "z"),
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow([
            "sequence_id", "split", "participant_id", "session_id",
            "task_id", "candidate_id", "stimulus_id",
        ])
        writer.writerows(rows)


def test_iipe_archive_loader_accepts_candidate_isolated_sequences(tmp_path):
    archive = tmp_path / "iipe.npz"
    make_npz(archive)
    data = load_archive(archive)
    assert data["candidate_id"].tolist() == [
        "candidate-a", "candidate-b", "candidate-c"
    ]
    assert data["candidate_ids"][0, 1] == "candidate-a"
    assert not data["valid_mask"][0, 1]


def test_iipe_archive_loader_rejects_candidate_cross_contamination(tmp_path):
    archive = tmp_path / "iipe.npz"
    make_npz(archive, mixed_candidate=True)
    with pytest.raises(ValueError, match="multiple candidate IDs"):
        load_archive(archive)


def test_iipe_split_manifest_must_bind_candidate_identity(tmp_path):
    archive = tmp_path / "iipe.npz"
    split_path = tmp_path / "splits.tsv"
    make_npz(archive)
    make_split_manifest(split_path, candidate_override="wrong-candidate")
    data = load_archive(archive)
    with pytest.raises(ValueError, match="candidate_id mismatch"):
        validate_split_manifest(
            data,
            split_path,
            mode="participant_disjoint",
            stimulus_disjoint=False,
        )


def test_iipe_split_manifest_passes_when_candidate_and_sequence_identity_match(tmp_path):
    archive = tmp_path / "iipe.npz"
    split_path = tmp_path / "splits.tsv"
    make_npz(archive)
    make_split_manifest(split_path)
    data = load_archive(archive)
    report = validate_split_manifest(
        data,
        split_path,
        mode="participant_disjoint",
        stimulus_disjoint=False,
    )
    assert report["status"] == "PASS"


def test_iipe_training_archive_rejects_candidate_reused_across_sequences(tmp_path):
    archive = tmp_path / "iipe.npz"
    make_npz(archive)
    with np.load(archive, allow_pickle=False) as loaded:
        arrays = {key: np.array(loaded[key], copy=True) for key in loaded.files}
    arrays["candidate_id"][1] = arrays["candidate_id"][0]
    arrays["candidate_ids"][1, :] = arrays["candidate_id"][1]
    np.savez_compressed(archive, **arrays)
    with pytest.raises(ValueError, match="unique across training sequences"):
        load_archive(archive)
