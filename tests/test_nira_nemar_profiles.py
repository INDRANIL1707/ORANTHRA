from __future__ import annotations

import csv
import csv
import json
from pathlib import Path

from training.nira.audit_nemar_release import audit_nemar_release, REPO_ROOT


PROFILE_PATH = REPO_ROOT / "datasets" / "nemar_source_profiles_v0.28.json"


def write_text(path: Path, value: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def make_root_metadata(root: Path, *, dataset_id: str):
    profile_doc = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    profile = profile_doc["sources"][dataset_id]
    (root / ".nemar").mkdir(parents=True)
    write_text(
        root / ".nemar" / "metadata.json",
        json.dumps({"source_hash": profile["nemar_source_hash"]}),
    )
    write_text(
        root / "dataset_description.json",
        json.dumps({
            "Name": dataset_id,
            "BIDSVersion": "1.10.0" if dataset_id == "nm001437" else "1.9.0",
            "Version": profile["version"],
            "DatasetType": profile["dataset_type"],
            "License": profile["license"],
        }),
    )
    write_text(root / "LICENSE", profile["license"])


def make_eeg_release(tmp_path: Path):
    root = tmp_path / "nm001812"
    make_root_metadata(root, dataset_id="nm001812")
    rows = ["name\ttype\tunits\tsampling_frequency\tstatus"]
    rows.extend(
        f"EEG{i:02d}\tEEG\tµV\t500\tgood" for i in range(64)
    )
    rows.extend(
        f"{name}\tMISC\tn/a\t500\tgood"
        for name in ("x_dir", "y_dir", "z_dir")
    )
    for index in range(1, 16):
        subject = f"sub-{index:02d}"
        eeg = root / subject / "eeg"
        stem = f"{subject}_task-spokenimaginedspeech_eeg"
        write_text(
            eeg / f"{stem}.json",
            json.dumps({
                "SamplingFrequency": 500,
                "RecordingDuration": 4699.678,
                "RecordingType": "continuous",
                "EEGChannelCount": 64,
                "MiscChannelCount": 3,
                "EOGChannelCount": 0,
                "ECGChannelCount": 0,
                "EMGChannelCount": 0,
                "TriggerChannelCount": 0,
            }),
        )
        write_text(eeg / f"{stem}.vhdr", "Brain Vision Data Exchange Header File\n")
        write_text(eeg / f"{stem}.eeg", "test signal object bytes\n")
        write_text(
            eeg / f"{stem}.vmrk",
            "[Common Infos]\nDataFile=x.eeg\n[Marker Infos]\n; no per-trial markers\n",
        )
        write_text(eeg / f"{subject}_task-spokenimaginedspeech_channels.tsv", "\n".join(rows) + "\n")
    return root


def make_semg_release(tmp_path: Path):
    root = tmp_path / "nm001437"
    make_root_metadata(root, dataset_id="nm001437")
    channels = (
        "name\ttype\tunits\tsampling_frequency\tlow_cutoff\thigh_cutoff\treference\tdescription\tstatus\n"
        + "\n".join(
            f"EMG{i}\tEMG\tuV\t512\t20\t210\tNasalSidewall\tFacial EMG {i}\tgood"
            for i in range(1, 7)
        )
        + "\n"
    )
    events_header = "onset\tduration\ttrial_type\tword_index\tenglish_word\tkorean_word\n"
    event_rows = "\n".join(
        f"{4 * i:.4f}\t4.0000\tword_{i + 1:03d}_word{i + 1}\t{i + 1}\tWord{i + 1}\t한글{i + 1}"
        for i in range(100)
    )
    events = events_header + event_rows + "\n"

    for participant in range(1, 21):
        subject = f"sub-{participant:02d}"
        for session in range(1, 6):
            session_id = f"ses-{session:02d}"
            emg = root / subject / session_id / "emg"
            stem = f"{subject}_{session_id}_task-silentspeech_emg"
            write_text(emg / f"{stem}.json", json.dumps({
                "SamplingFrequency": 512,
                "RecordingDuration": 400.0,
                "RecordingType": "discontinuous",
                "EMGChannelCount": 6,
                "EEGChannelCount": 0,
                "EOGChannelCount": 0,
                "ECGChannelCount": 0,
                "MiscChannelCount": 0,
                "TriggerChannelCount": 0,
            }))
            write_text(emg / f"{stem}.bdf", "test BDF object bytes\n")
            write_text(emg / f"{subject}_{session_id}_task-silentspeech_channels.tsv", channels)
            write_text(emg / f"{subject}_{session_id}_task-silentspeech_events.tsv", events)
    return root


def test_nm001812_release_audit_blocks_supervised_trials_without_fif_annotations(tmp_path):
    root = make_eeg_release(tmp_path)
    report = audit_nemar_release(root, dataset_id="nm001812")
    assert report["metadata_status"] == "PASS"
    assert report["recording_count"] == 15
    assert report["participant_count"] == 15
    assert report["signal_objects_present_and_materialized"] is True
    assert report["brainvision_marker_entry_counts"] == [0] * 15
    assert report["recordings_missing_expected_marker_files"] == []
    assert report["training_gate"]["status"] == "BLOCKED"
    assert "upstream FIF" in report["training_gate"]["reason"]


def test_nm001437_release_audit_accepts_exact_100_trial_sessions(tmp_path):
    root = make_semg_release(tmp_path)
    report = audit_nemar_release(root, dataset_id="nm001437")
    assert report["metadata_status"] == "PASS"
    assert report["recording_count"] == 100
    assert report["participant_count"] == 20
    assert report["participant_session_count"] == 100
    assert report["total_trial_count"] == 10_000
    assert report["expected_total_trial_count"] == 10_000
    assert report["signal_objects_present_and_materialized"] is True
    assert report["event_validation_error_count"] == 0
    assert report["training_gate"]["status"] == (
        "CONDITIONAL_AFTER_SIGNAL_QC_AND_PURPOSE_PERMISSION_REVIEW"
    )


def test_nm001437_release_audit_blocks_missing_trial_rows(tmp_path):
    root = make_semg_release(tmp_path)
    events = next(root.glob("sub-01/ses-01/emg/*_events.tsv"))
    events.write_text(
        "onset\tduration\ttrial_type\tword_index\tenglish_word\tkorean_word\n"
        "0\t4\tword_001_home\t1\tHome\t홈\n",
        encoding="utf-8",
    )
    report = audit_nemar_release(root, dataset_id="nm001437")
    assert report["metadata_status"] == "BLOCKED"
    assert report["event_validation_error_count"] == 1
    assert report["training_gate"]["status"] == "BLOCKED_SOURCE_PROFILE_VALIDATION"


def test_nemar_audit_detects_unmaterialized_git_annex_signal_objects(tmp_path):
    root = make_eeg_release(tmp_path)
    vhdr = next(root.glob("sub-01/eeg/*.vhdr"))
    vhdr.write_text(
        "/annex/objects/SHA256E-s1875--example.vhdr\n",
        encoding="utf-8",
    )
    report = audit_nemar_release(root, dataset_id="nm001812")
    assert report["signal_objects_present_and_materialized"] is False
    assert report["warnings"]


def test_nm001812_release_audit_detects_missing_marker_file(tmp_path):
    root = make_eeg_release(tmp_path)
    marker = next(root.glob("sub-01/eeg/*.vmrk"))
    marker.unlink()
    report = audit_nemar_release(root, dataset_id="nm001812")
    assert report["metadata_status"] == "BLOCKED"
    assert report["recordings_missing_expected_marker_files"]


def test_nm001437_release_audit_rejects_non_contiguous_trial_onsets(tmp_path):
    root = make_semg_release(tmp_path)
    events = next(root.glob("sub-01/ses-01/emg/*_events.tsv"))
    rows = _read_tsv_for_test(events)
    rows[20]["onset"] = "81.0"
    with events.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\\t")
        writer.writeheader()
        writer.writerows(rows)
    report = audit_nemar_release(root, dataset_id="nm001437")
    assert report["metadata_status"] == "BLOCKED"
    assert report["event_validation_error_count"] == 1


def _read_tsv_for_test(path):
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\\t"))
