import csv
import numpy as np
import pytest

torch = pytest.importorskip("torch")

from training.nira.train import load_archive, validate_splits


def write_archive(path):
    np.savez_compressed(
        path,
        window_id=np.asarray(["w1", "w2", "w3"]),
        participant_id=np.asarray(["p1", "p2", "p3"]),
        session_id=np.asarray(["p1-s1", "p2-s1", "p3-s1"]),
        task_id=np.asarray(["motor", "motor", "motor"]),
        stimulus_id=np.asarray(["left", "right", "left"]),
        recording_ref=np.asarray(["rec1", "rec2", "rec3"]),
        window_start_sample=np.asarray([0, 100, 200], dtype=np.int64),
        window_end_sample=np.asarray([100, 200, 300], dtype=np.int64),
        signal=np.random.default_rng(1).normal(size=(3, 2, 100)).astype(np.float32),
        channel_mask=np.ones((3, 2), dtype=np.bool_),
        sample_mask=np.ones((3, 100), dtype=np.bool_),
        quality=np.ones((3, 4), dtype=np.float32),
        class_labels=np.asarray([1, 2, 1], dtype=np.int64),
        abstain_labels=np.asarray([0, 0, 0], dtype=np.int64),
    )


def write_splits(path, participant_override=None):
    rows = [
        ("w1", "train", "p1", "p1-s1", "motor", "left"),
        ("w2", "validation", participant_override or "p2", "p2-s1", "motor", "right"),
        ("w3", "test", "p3", "p3-s1", "motor", "left"),
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow(["sequence_id", "split", "participant_id", "session_id",
                         "task_id", "stimulus_id"])
        writer.writerows(rows)


def test_nira_archive_loader_accepts_valid_preprocessed_windows(tmp_path):
    path = tmp_path / "windows.npz"
    write_archive(path)
    data = load_archive(path)
    assert data["signal"].shape == (3, 2, 100)
    assert data["channel_mask"].dtype == np.bool_


def test_nira_split_manifest_is_audited_and_bound_to_window_metadata(tmp_path):
    archive = tmp_path / "windows.npz"
    splits = tmp_path / "splits.tsv"
    write_archive(archive)
    write_splits(splits)
    data = load_archive(archive)
    indices, report = validate_splits(
        data, splits, mode="participant_disjoint", stimulus_disjoint=False
    )
    assert all(len(indices[key]) == 1 for key in ("train", "validation", "test"))
    assert report["status"] == "PASS"


def test_nira_participant_leakage_is_rejected(tmp_path):
    archive = tmp_path / "windows.npz"
    splits = tmp_path / "splits.tsv"
    write_archive(archive)
    write_splits(splits, participant_override="p1")
    data = load_archive(archive)
    with pytest.raises(ValueError, match="participant leakage"):
        validate_splits(
            data, splits, mode="participant_disjoint", stimulus_disjoint=False
        )
