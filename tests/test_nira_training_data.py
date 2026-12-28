import csv
import numpy as np
import pytest

torch = pytest.importorskip("torch")

from oranthra.nira.model import NIRAConfig, NIRAWindowModel
from training.nira.train import (
    load_archive,
    evaluate,
    validate_interaction_evidence_eligibility,
    validate_splits,
)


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


def interaction_eligibility_fixture():
    data = {
        "channel_mask": np.ones((6, 1), dtype=np.bool_),
        "sample_mask": np.ones((6, 8), dtype=np.bool_),
        "class_labels": np.asarray([0, 1, 0, 1, 0, 1], dtype=np.int64),
        "abstain_labels": np.asarray([0, 1, 0, 1, 0, 1], dtype=np.int64),
        "recording_ref": np.asarray([
            "recording-train", "recording-train",
            "recording-validation", "recording-validation",
            "recording-test", "recording-test",
        ]),
        "window_start_sample": np.asarray([0, 8, 0, 8, 0, 8], dtype=np.int64),
        "window_end_sample": np.asarray([8, 16, 8, 16, 8, 16], dtype=np.int64),
    }
    indices = {
        "train": np.asarray([0, 1], dtype=np.int64),
        "validation": np.asarray([2, 3], dtype=np.int64),
        "test": np.asarray([4, 5], dtype=np.int64),
    }
    config = NIRAConfig(
        modality="semg",
        channel_names=("EMG1",),
        sampling_rate_hz=512,
        bandpass_hz=(20, 210),
        preprocessing_ref="reviewed-no-control-and-abstention-v1",
        class_names=("NO_CONTROL", "command"),
        observed_class_ids=(0, 1),
        quality_feature_names=("q0", "q1", "q2", "q3"),
        interaction_evidence_eligible=True,
        hidden_dim=8,
        kernel_size=3,
        dilations=(1,),
    )
    preprocessing = {
        "interaction_evidence_gate": {
            "review_status": "reviewed_for_interaction_evidence",
            "source_protocol_ref": "ORA-INTERACTION-01/protocol-v1",
            "no_control_sample_count": 24,
            "no_control_exposure_s": 24 / 512.0,
            "abstention_label_counts": {"0": 3, "1": 3},
        }
    }
    return data, indices, config, preprocessing


def test_interaction_eligibility_requires_reviewed_timed_null_and_both_abstention_labels():
    data, indices, config, preprocessing = interaction_eligibility_fixture()
    report = validate_interaction_evidence_eligibility(
        data, indices, config, preprocessing
    )
    assert report["eligible"] is True
    assert report["no_control_exposure_s"] == pytest.approx(24 / 512.0)
    assert report["no_control_exposure_counting"] == "union-of-sample-intervals-by-recording"
    assert report["split_support"]["train"] == {
        "no_control_count": 1,
        "abstain_0_count": 1,
        "abstain_1_count": 1,
    }


def test_task_only_model_cannot_claim_interaction_eligibility_from_config_or_metadata():
    data, indices, config, _ = interaction_eligibility_fixture()
    task_only = NIRAConfig(
        modality="semg",
        channel_names=("EMG1",),
        sampling_rate_hz=512,
        bandpass_hz=(20, 210),
        preprocessing_ref="segmented-target-word-classification-v1",
        class_names=("NO_CONTROL", "word-001"),
        observed_class_ids=(1,),
        quality_feature_names=("q0", "q1", "q2", "q3"),
        interaction_evidence_eligible=False,
        hidden_dim=8,
        kernel_size=3,
        dilations=(1,),
    )
    report = validate_interaction_evidence_eligibility(
        data, indices, task_only, {}
    )
    assert report["eligible"] is False


def test_interaction_eligibility_fails_without_class_zero_in_each_split():
    data, indices, config, preprocessing = interaction_eligibility_fixture()
    data["class_labels"][4] = 1
    with pytest.raises(ValueError, match="test split has no valid NO_CONTROL"):
        validate_interaction_evidence_eligibility(
            data, indices, config, preprocessing
        )


def test_interaction_eligibility_fails_without_both_abstention_outcomes_per_split():
    data, indices, config, preprocessing = interaction_eligibility_fixture()
    data["abstain_labels"][5] = 0
    with pytest.raises(ValueError, match="both abstention outcomes"):
        validate_interaction_evidence_eligibility(
            data, indices, config, preprocessing
        )


def test_interaction_eligibility_fails_without_timed_no_control_exposure_manifest():
    data, indices, config, preprocessing = interaction_eligibility_fixture()
    preprocessing["interaction_evidence_gate"]["no_control_exposure_s"] = 0
    with pytest.raises(ValueError, match="timed NO_CONTROL exposure"):
        validate_interaction_evidence_eligibility(
            data, indices, config, preprocessing
        )


def test_interaction_eligibility_uses_union_of_overlapping_no_control_intervals():
    data, indices, config, preprocessing = interaction_eligibility_fixture()
    data["class_labels"][1] = 0
    data["window_start_sample"][1] = 4
    data["window_end_sample"][1] = 12
    preprocessing["interaction_evidence_gate"]["no_control_sample_count"] = 28
    preprocessing["interaction_evidence_gate"]["no_control_exposure_s"] = 28 / 512.0
    report = validate_interaction_evidence_eligibility(
        data, indices, config, preprocessing
    )
    assert report["no_control_sample_count"] == 28
    assert report["no_control_exposure_s"] == pytest.approx(28 / 512.0)


def test_interaction_eligibility_rejects_manifest_exposure_not_matching_raw_intervals():
    data, indices, config, preprocessing = interaction_eligibility_fixture()
    preprocessing["interaction_evidence_gate"]["no_control_sample_count"] = 25
    with pytest.raises(ValueError, match="union of class-0 sample intervals"):
        validate_interaction_evidence_eligibility(
            data, indices, config, preprocessing
        )


def test_interaction_eligibility_rejects_abstention_count_mismatch():
    data, indices, config, preprocessing = interaction_eligibility_fixture()
    preprocessing["interaction_evidence_gate"]["abstention_label_counts"]["1"] = 99
    with pytest.raises(ValueError, match="abstention counts do not match"):
        validate_interaction_evidence_eligibility(
            data, indices, config, preprocessing
        )


def test_nira_evaluation_loss_is_invariant_to_batch_partition_and_counts_only_labelled_valid_windows():
    model = NIRAWindowModel(NIRAConfig(
        modality="semg",
        channel_names=("EMG1",),
        sampling_rate_hz=512,
        bandpass_hz=(20, 210),
        preprocessing_ref="test-evaluation-v1",
        class_names=("NO_CONTROL", "word-001"),
        observed_class_ids=(0, 1),
        quality_feature_names=("q0", "q1", "q2", "q3"),
        hidden_dim=8,
        kernel_size=3,
        dilations=(1,),
        dropout=0.0,
    ))
    rng = np.random.default_rng(7)
    data = {
        "signal": rng.normal(size=(3, 1, 16)).astype(np.float32),
        "channel_mask": np.ones((3, 1), dtype=np.bool_),
        "sample_mask": np.ones((3, 16), dtype=np.bool_),
        "quality": np.ones((3, 4), dtype=np.float32),
        "class_labels": np.asarray([1, 0, 1], dtype=np.int64),
        "abstain_labels": np.asarray([0, 1, -1], dtype=np.int64),
    }
    data["sample_mask"][2].fill(False)
    device = torch.device("cpu")
    whole = evaluate(
        model, data, np.asarray([0, 1, 2]), device=device, batch_size=3
    )
    single = evaluate(
        model, data, np.asarray([0, 1, 2]), device=device, batch_size=1
    )
    assert whole["class_loss_label_count"] == 2
    assert whole["abstain_loss_label_count"] == 2
    assert whole["class_label_count"] == 2
    assert whole["abstain_label_count"] == 2
    assert whole["loss_class"] == pytest.approx(single["loss_class"], abs=1e-7)
    assert whole["loss_abstain"] == pytest.approx(single["loss_abstain"], abs=1e-7)
    assert whole["loss_total"] == pytest.approx(single["loss_total"], abs=1e-7)
