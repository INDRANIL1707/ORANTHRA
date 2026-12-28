import json
from pathlib import Path

import numpy as np
import pytest

from training.iipe.pack_sequences import pack_sequences


def vocab():
    return {
        "feature_dim": 3,
        "quality_dim": 5,
        "time_dim": 3,
        "vocabularies": {
            "source": ["UNKNOWN", "gaze"],
            "event_type": ["UNKNOWN", "gaze_fixation"],
            "evidence_role": ["UNKNOWN", "target"],
            "intent": ["NO_INTENT", "window.open"],
            "target": ["NO_TARGET", "window-a"],
            "interaction_state": ["IDLE", "TARGETING"],
        },
    }


def event(sequence, index, time_ns, *, label=None):
    return {
        "schema_version": "oranthra.iipe-training-event.v1",
        "event_id": f"{sequence}-event-{index}",
        "sequence_id": sequence,
        "candidate_id": f"candidate-{sequence}",
        "participant_id": "participant-1" if sequence == "seq-1" else "participant-2",
        "session_id": "session-1" if sequence == "seq-1" else "session-2",
        "task_id": "task-window",
        "stimulus_id": "stimulus-a" if sequence == "seq-1" else "stimulus-b",
        "sequence_index": index,
        "source_id": "gaze",
        "event_type": "gaze_fixation",
        "evidence_role": "target",
        "event_time_ns": time_ns,
        "clock_domain": "host-monotonic",
        "clock_epoch": "epoch-1",
        "timestamp_uncertainty_ns": 1000,
        "feature_schema_id": "gaze.features.v1",
        "features": [0.1, 0.2, 0.3],
        "feature_mask": [True, True, True],
        "quality": {
            "state": "valid",
            "valid_fraction": 1.0,
            "artifact_fraction": 0.0,
            "snr_normalized": 0.8,
            "freshness": 1.0,
        },
        "calibration_ref": "cal-1",
        "provenance_ref": f"prov-{sequence}-{index}",
        "privacy_class": "biometric",
        "labels": {
            "intent_class": label,
            "target_class": "window-a",
            "interaction_state": "TARGETING",
            "abstain": False,
            "annotation_ref": "annotation-1",
        },
    }


def splits():
    return [
        {"sequence_id": "seq-1", "split": "train", "participant_id": "participant-1",
         "session_id": "session-1", "task_id": "task-window", "candidate_id": "candidate-seq-1",
         "stimulus_id": "stimulus-a"},
        {"sequence_id": "seq-2", "split": "test", "participant_id": "participant-2",
         "session_id": "session-2", "task_id": "task-window", "candidate_id": "candidate-seq-2",
         "stimulus_id": "stimulus-b"},
    ]


def test_pack_sequences_builds_fixed_shape_causal_npz_arrays():
    arrays, report = pack_sequences(
        [event("seq-1", 0, 100), event("seq-1", 1, 200, label="window.open"),
         event("seq-2", 0, 100)],
        splits(),
        vocab(),
        split_mode="participant_disjoint",
        stimulus_disjoint=False,
    )
    assert arrays["features"].shape == (2, 2, 3)
    assert arrays["feature_mask"].shape == (2, 2, 3)
    assert arrays["feature_mask"].dtype == np.bool_
    assert arrays["valid_mask"].shape == (2, 2)
    assert arrays["intent_labels"][0, 0] == -1
    assert arrays["intent_labels"][0, 1] == 1
    assert arrays["clock_domains"][0, 0] == "host-monotonic"
    assert arrays["clock_epochs"][0, 0] == "epoch-1"
    assert arrays["annotation_refs"][0, 1] == "annotation-1"
    assert arrays["provenance_refs"][0, 1] == "prov-seq-1-1"
    assert arrays["event_time_ns"][0, 1] == 200
    assert arrays["candidate_ids"][0, 1] == "candidate-seq-1"
    assert arrays["candidate_id"][0] == "candidate-seq-1"
    assert arrays["time_features"][0, 1, 0] > 0
    assert report["sequence_count"] == 2
    assert report["raw_sensor_samples_included"] is False


def test_invalid_quality_step_is_preserved_but_masked():
    item = event("seq-1", 0, 100)
    item["quality"]["state"] = "invalid"
    arrays, _ = pack_sequences(
        [item, event("seq-2", 0, 100)],
        splits(),
        vocab(),
        split_mode="participant_disjoint",
        stimulus_disjoint=False,
    )
    index = list(arrays["sequence_id"]).index("seq-1")
    assert not bool(arrays["valid_mask"][index, 0])


def test_inconsistent_sequence_identity_and_split_leakage_are_rejected():
    first = event("seq-1", 0, 100)
    second = event("seq-1", 1, 200)
    second["participant_id"] = "different-person"
    with pytest.raises(ValueError, match="metadata changes"):
        pack_sequences(
            [first, second, event("seq-2", 0, 100)],
            splits(), vocab(), split_mode="participant_disjoint", stimulus_disjoint=False,
        )


def test_non_causal_event_time_order_is_rejected():
    with pytest.raises(ValueError, match="non-causal event ordering"):
        pack_sequences(
            [event("seq-1", 0, 200), event("seq-1", 1, 100), event("seq-2", 0, 100)],
            splits(), vocab(), split_mode="participant_disjoint", stimulus_disjoint=False,
        )


def test_unknown_vocab_value_is_rejected():
    item = event("seq-1", 0, 100)
    item["source_id"] = "unregistered-source"
    with pytest.raises(ValueError, match="absent from the frozen vocabulary"):
        pack_sequences(
            [item, event("seq-2", 0, 100)],
            splits(), vocab(), split_mode="participant_disjoint", stimulus_disjoint=False,
        )


def test_sequence_cannot_merge_distinct_interaction_candidates():
    first = event("seq-1", 0, 100)
    second = event("seq-1", 1, 200)
    second["candidate_id"] = "another-candidate"
    with pytest.raises(ValueError, match="sequence metadata changes"):
        pack_sequences(
            [first, second, event("seq-2", 0, 100)],
            splits(), vocab(),
            split_mode="participant_disjoint",
            stimulus_disjoint=False,
        )


def test_one_candidate_cannot_be_split_into_two_sequence_ids():
    first = event("seq-1", 0, 100)
    second_sequence = event("seq-2", 0, 100)
    second_sequence["candidate_id"] = first["candidate_id"]
    second_sequence["participant_id"] = "participant-2"
    second_sequence["session_id"] = "session-2"
    second_sequence["stimulus_id"] = "stimulus-b"
    split_rows = [
        {"sequence_id": "seq-1", "split": "train", "participant_id": "participant-1",
         "session_id": "session-1", "task_id": "task-window",
         "candidate_id": "candidate-seq-1", "stimulus_id": "stimulus-a"},
        {"sequence_id": "seq-2", "split": "test", "participant_id": "participant-2",
         "session_id": "session-2", "task_id": "task-window",
         "candidate_id": "candidate-seq-1", "stimulus_id": "stimulus-b"},
    ]
    with pytest.raises(ValueError, match="appears in multiple sequences"):
        pack_sequences(
            [first, second_sequence],
            split_rows,
            vocab(),
            split_mode="participant_disjoint",
            stimulus_disjoint=False,
        )
