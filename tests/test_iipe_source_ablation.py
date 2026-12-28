from __future__ import annotations

import numpy as np
import pytest

from training.iipe.ablate_sources import create_non_neural_pack, load_npz


VOCAB = ["UNKNOWN", "gaze", "voice", "nira_eeg"]


def archive():
    count, steps, features = 2, 4, 3
    event_ids = np.asarray([
        ["gaze-0", "nira-1", "voice-2", ""],
        ["gaze-3", "nira-4", "voice-5", "nira-6"],
    ])
    candidate_ids = np.asarray([
        ["cand-a", "cand-a", "cand-a", ""],
        ["cand-b", "cand-b", "cand-b", "cand-b"],
    ])
    return {
        "sequence_id": np.asarray(["seq-a", "seq-b"]),
        "participant_id": np.asarray(["p-a", "p-b"]),
        "session_id": np.asarray(["s-a", "s-b"]),
        "task_id": np.asarray(["task", "task"]),
        "candidate_id": np.asarray(["cand-a", "cand-b"]),
        "stimulus_id": np.asarray(["x", "y"]),
        "features": np.ones((count, steps, features), dtype=np.float32),
        "feature_mask": np.ones((count, steps, features), dtype=np.bool_),
        "event_ids": event_ids,
        "candidate_ids": candidate_ids,
        "clock_domains": np.full((count, steps), "clock", dtype="<U8"),
        "clock_epochs": np.full((count, steps), "epoch", dtype="<U8"),
        "calibration_refs": np.full((count, steps), "cal", dtype="<U4"),
        "provenance_refs": np.full((count, steps), "prov", dtype="<U8"),
        "feature_schema_ids": np.full((count, steps), "schema", dtype="<U8"),
        "annotation_refs": np.full((count, steps), "ann", dtype="<U8"),
        "privacy_classes": np.full((count, steps), "biometric", dtype="<U16"),
        "event_time_ns": np.asarray([[100, 110, 130, 0], [200, 210, 240, 260]], dtype=np.int64),
        "timestamp_uncertainty_ns": np.asarray([[1, 1, 1, 0], [1, 1, 1, 1]], dtype=np.int64),
        "valid_until_ns": np.full((count, steps), 1_000_000, dtype=np.int64),
        "source_ids": np.asarray([[1, 3, 2, 0], [1, 3, 2, 3]], dtype=np.int64),
        "event_type_ids": np.ones((count, steps), dtype=np.int64),
        "role_ids": np.ones((count, steps), dtype=np.int64),
        "quality": np.ones((count, steps, 5), dtype=np.float32),
        "time_features": np.zeros((count, steps, 3), dtype=np.float32),
        "valid_mask": np.asarray([[True, True, True, False], [True, True, True, True]], dtype=np.bool_),
        "intent_labels": np.zeros((count, steps), dtype=np.int64),
        "target_labels": np.zeros((count, steps), dtype=np.int64),
        "state_labels": np.zeros((count, steps), dtype=np.int64),
        "abstain_labels": np.zeros((count, steps), dtype=np.int64),
    }


def test_non_neural_ablation_keeps_same_candidates_and_recomputes_time():
    result, report = create_non_neural_pack(
        archive(), VOCAB, drop_sources=("nira_eeg",)
    )
    assert result["sequence_id"].tolist() == ["seq-a", "seq-b"]
    assert result["candidate_id"].tolist() == ["cand-a", "cand-b"]
    assert result["event_ids"].shape == (2, 2)
    assert result["event_ids"].tolist() == [
        ["gaze-0", "voice-2"],
        ["gaze-3", "voice-5"],
    ]
    assert result["candidate_ids"][0].tolist() == ["cand-a", "cand-a"]
    assert result["time_features"][0, 1, 0] > 0
    assert report["dropped_event_count"] == 3
    assert report["same_sequence_and_candidate_set"] is True


def test_non_neural_ablation_preserves_invalid_events_as_events():
    data = archive()
    data["valid_mask"][0, 0] = False
    result, _ = create_non_neural_pack(
        data, VOCAB, drop_sources=("nira_eeg",)
    )
    assert result["event_ids"][0, 0] == "gaze-0"
    assert not result["valid_mask"][0, 0]
    assert result["candidate_ids"][0, 0] == "cand-a"


def test_non_neural_ablation_rejects_sequence_without_any_non_neural_event():
    data = archive()
    data["source_ids"][0, 0] = 3
    data["source_ids"][0, 2] = 3
    with pytest.raises(ValueError, match="remove every event"):
        create_non_neural_pack(data, VOCAB, drop_sources=("nira_eeg",))


def test_non_neural_ablation_rejects_unknown_source_or_absent_modality():
    with pytest.raises(ValueError, match="absent from source vocabulary"):
        create_non_neural_pack(
            archive(), VOCAB, drop_sources=("nira_semg",)
        )
    with pytest.raises(ValueError, match="none of the declared"):
        create_non_neural_pack(
            archive(), VOCAB, drop_sources=("voice",)
        )
