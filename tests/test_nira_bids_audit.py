import json
from pathlib import Path

from training.nira.bids_audit import audit_bids_root


def make_dataset(tmp_path: Path, *, with_events=True):
    root = tmp_path / "dataset"
    eeg_dir = root / "sub-01" / "eeg"
    eeg_dir.mkdir(parents=True)
    (root / "dataset_description.json").write_text(
        json.dumps({"Name": "test", "BIDSVersion": "1.9.0"}),
        encoding="utf-8",
    )
    (root / "LICENSE").write_text("terms must be reviewed", encoding="utf-8")
    recording = eeg_dir / "sub-01_task-imagined_eeg.vhdr"
    recording.write_text("placeholder header", encoding="utf-8")
    (eeg_dir / "sub-01_task-imagined_eeg.json").write_text(
        json.dumps({"SamplingFrequency": 1000, "EEGChannelCount": 1}),
        encoding="utf-8",
    )
    (eeg_dir / "sub-01_task-imagined_channels.tsv").write_text(
        "name\ttype\tunits\nCz\tEEG\tuV\n",
        encoding="utf-8",
    )
    if with_events:
        (eeg_dir / "sub-01_task-imagined_events.tsv").write_text(
            "onset\tduration\ttrial_type\n0.5\t1.0\tleft\n",
            encoding="utf-8",
        )
    return root


def test_bids_audit_accepts_metadata_and_valid_event_table(tmp_path):
    report = audit_bids_root(
        make_dataset(tmp_path), require_events=True, label_columns=("trial_type",)
    )
    assert report["status"] == "PASS"
    assert report["recording_count"] == 1
    assert report["recordings"][0]["events"]["valid_event_count"] == 1


def test_missing_events_are_reported_and_blocked_when_required(tmp_path):
    root = make_dataset(tmp_path, with_events=False)
    report = audit_bids_root(root, require_events=True)
    assert report["status"] == "BLOCKED"
    assert report["missing_event_recording_count"] == 1


def test_malformed_event_times_are_blocked(tmp_path):
    root = make_dataset(tmp_path)
    event_file = root / "sub-01" / "eeg" / "sub-01_task-imagined_events.tsv"
    event_file.write_text(
        "onset\tduration\ttrial_type\nnot-a-number\t1.0\tleft\n",
        encoding="utf-8",
    )
    report = audit_bids_root(root, require_events=True)
    assert report["status"] == "BLOCKED"
    assert any("EVENTS_INVALID" in issue for issue in report["issues"])


def test_bids_audit_finds_session_nested_recordings(tmp_path):
    root = tmp_path / "dataset"
    eeg_dir = root / "sub-01" / "ses-02" / "eeg"
    eeg_dir.mkdir(parents=True)
    (root / "dataset_description.json").write_text(
        json.dumps({"Name": "test", "BIDSVersion": "1.9.0"}),
        encoding="utf-8",
    )
    (root / "LICENSE").write_text("terms must be reviewed", encoding="utf-8")
    (eeg_dir / "sub-01_ses-02_task-imagined_eeg.vhdr").write_text(
        "placeholder header", encoding="utf-8"
    )
    (eeg_dir / "sub-01_ses-02_task-imagined_eeg.json").write_text(
        json.dumps({"SamplingFrequency": 1000, "EEGChannelCount": 1}),
        encoding="utf-8",
    )
    (eeg_dir / "sub-01_ses-02_task-imagined_channels.tsv").write_text(
        "name\ttype\tunits\nCz\tEEG\tuV\n",
        encoding="utf-8",
    )
    (eeg_dir / "sub-01_ses-02_task-imagined_events.tsv").write_text(
        "onset\tduration\ttrial_type\n0.5\t1.0\tleft\n",
        encoding="utf-8",
    )
    report = audit_bids_root(
        root, require_events=True, label_columns=("trial_type",)
    )
    assert report["status"] == "PASS"
    assert report["recording_count"] == 1
    assert "ses-02" in report["recordings"][0]["recording_path"]


def test_require_channels_blocks_missing_channel_map(tmp_path):
    root = make_dataset(tmp_path)
    channel_file = root / "sub-01" / "eeg" / "sub-01_task-imagined_channels.tsv"
    channel_file.unlink()
    report = audit_bids_root(root, require_events=True, require_channels=True)
    assert report["status"] == "BLOCKED"
    assert report["missing_channel_recording_count"] == 1


def test_bids_audit_accepts_brainvision_emg_recording(tmp_path):
    root = tmp_path / "dataset"
    emg_dir = root / "sub-01" / "emg"
    emg_dir.mkdir(parents=True)
    (root / "dataset_description.json").write_text(
        json.dumps({"Name": "test", "BIDSVersion": "1.9.0"}),
        encoding="utf-8",
    )
    (root / "LICENSE").write_text("terms must be reviewed", encoding="utf-8")
    (emg_dir / "sub-01_task-silent_emg.vhdr").write_text(
        "placeholder header", encoding="utf-8"
    )
    (emg_dir / "sub-01_task-silent_emg.json").write_text(
        json.dumps({"SamplingFrequency": 512, "EMGChannelCount": 1}),
        encoding="utf-8",
    )
    (emg_dir / "sub-01_task-silent_channels.tsv").write_text(
        "name\ttype\tunits\nmasseter\tEMG\tuV\n",
        encoding="utf-8",
    )
    (emg_dir / "sub-01_task-silent_events.tsv").write_text(
        "onset\tduration\ttrial_type\n0.5\t4.0\tword\n",
        encoding="utf-8",
    )
    report = audit_bids_root(
        root,
        require_events=True,
        require_channels=True,
        label_columns=("trial_type",),
    )
    assert report["status"] == "PASS"
    assert report["recordings"][0]["modality"] == "emg"


def test_invalid_sampling_frequency_blocks_signal_preflight(tmp_path):
    root = make_dataset(tmp_path)
    sidecar = root / "sub-01" / "eeg" / "sub-01_task-imagined_eeg.json"
    sidecar.write_text(
        json.dumps({"SamplingFrequency": 0, "EEGChannelCount": 1}),
        encoding="utf-8",
    )
    report = audit_bids_root(root, require_events=True, require_channels=True)
    assert report["status"] == "BLOCKED"
    assert report["sampling_frequency_missing_count"] == 1


def test_sidecar_and_channel_table_count_mismatch_blocks_preflight(tmp_path):
    root = make_dataset(tmp_path)
    sidecar = root / "sub-01" / "eeg" / "sub-01_task-imagined_eeg.json"
    sidecar.write_text(
        json.dumps({"SamplingFrequency": 1000, "EEGChannelCount": 2}),
        encoding="utf-8",
    )
    report = audit_bids_root(root, require_events=True, require_channels=True)
    assert report["status"] == "BLOCKED"
    assert any("CHANNEL_COUNT_MISMATCH" in issue for issue in report["issues"])


def test_empty_events_tsv_is_not_accepted_as_usable_trial_ground_truth(tmp_path):
    root = make_dataset(tmp_path)
    events = root / "sub-01" / "eeg" / "sub-01_task-imagined_events.tsv"
    events.write_text("onset\tduration\ttrial_type\n", encoding="utf-8")
    report = audit_bids_root(root, require_events=True, require_channels=True)
    assert report["status"] == "BLOCKED"
    assert any("EVENTS_INVALID" in issue for issue in report["issues"])


def test_boolean_sampling_frequency_is_rejected(tmp_path):
    root = make_dataset(tmp_path)
    sidecar = root / "sub-01" / "eeg" / "sub-01_task-imagined_eeg.json"
    sidecar.write_text(
        json.dumps({"SamplingFrequency": True, "EEGChannelCount": 1}),
        encoding="utf-8",
    )
    report = audit_bids_root(root, require_events=True, require_channels=True)
    assert report["status"] == "BLOCKED"
    assert report["sampling_frequency_missing_count"] == 1


def test_bids_negative_onsets_are_valid_and_reported(tmp_path):
    root = make_dataset(tmp_path)
    events = root / "sub-01" / "eeg" / "sub-01_task-imagined_events.tsv"
    events.write_text(
        "onset\tduration\ttrial_type\n-2.0\t0.5\tpre_task_cue\n0.5\t1.0\tleft\n",
        encoding="utf-8",
    )
    report = audit_bids_root(
        root,
        require_events=True,
        require_channels=True,
        label_columns=("trial_type",),
    )
    assert report["status"] == "PASS"
    event_report = report["recordings"][0]["events"]
    assert event_report["valid_event_count"] == 2
    assert event_report["negative_onset_count"] == 1
    assert event_report["supervised_label_ready"] is True
    assert event_report["supervised_timing_ready"] is True


def test_bids_custom_label_column_does_not_require_trial_type(tmp_path):
    root = make_dataset(tmp_path)
    events = root / "sub-01" / "eeg" / "sub-01_task-imagined_events.tsv"
    events.write_text(
        "onset\tduration\tword\n0.5\t1.0\tleft\n1.5\t1.0\tright\n",
        encoding="utf-8",
    )
    report = audit_bids_root(
        root,
        require_events=True,
        require_channels=True,
        label_columns=("word",),
    )
    assert report["status"] == "PASS"
    event_report = report["recordings"][0]["events"]
    assert event_report["selected_label_columns"] == ["word"]
    assert event_report["supervised_label_ready"] is True


def test_bids_unknown_onset_is_valid_but_not_sample_aligned_supervised_data(tmp_path):
    root = make_dataset(tmp_path)
    events = root / "sub-01" / "eeg" / "sub-01_task-imagined_events.tsv"
    events.write_text(
        "onset\tduration\ttrial_type\nn/a\t1.0\tleft\n",
        encoding="utf-8",
    )
    normal = audit_bids_root(root, require_events=True, require_channels=True)
    assert normal["recordings"][0]["events"]["valid_event_count"] == 1
    assert normal["recordings"][0]["events"]["supervised_timing_ready"] is False

    strict = audit_bids_root(
        root,
        require_events=True,
        require_channels=True,
        require_supervised_labels=True,
        require_timed_labels=True,
        label_columns=("trial_type",),
    )
    assert strict["status"] == "BLOCKED"
    assert strict["recordings_without_timed_labels"]


def test_bids_valid_events_without_label_columns_are_not_training_ready(tmp_path):
    root = make_dataset(tmp_path)
    events = root / "sub-01" / "eeg" / "sub-01_task-imagined_events.tsv"
    events.write_text(
        "onset\tduration\n0.5\t1.0\n",
        encoding="utf-8",
    )
    report = audit_bids_root(root, require_events=True, require_channels=True)
    assert report["status"] == "PASS_WITH_WARNINGS"
    assert report["recordings"][0]["events"]["supervised_label_ready"] is False
    strict = audit_bids_root(
        root,
        require_events=True,
        require_channels=True,
        require_supervised_labels=True,
    )
    assert strict["status"] == "BLOCKED"


def test_arbitrary_noncore_event_metadata_is_not_treated_as_a_supervised_label(tmp_path):
    root = make_dataset(tmp_path)
    events = root / "sub-01" / "eeg" / "sub-01_task-imagined_events.tsv"
    events.write_text(
        "onset\tduration\tstim_file\tresponse_time\n0.5\t1.0\timage-01.png\t0.3\n",
        encoding="utf-8",
    )
    report = audit_bids_root(root, require_events=True, require_channels=True)
    event_report = report["recordings"][0]["events"]
    assert event_report["candidate_annotation_columns"] == [
        "stim_file", "response_time"
    ]
    assert event_report["selected_label_columns"] == []
    assert event_report["supervised_label_ready"] is False

    strict = audit_bids_root(
        root,
        require_events=True,
        require_channels=True,
        require_supervised_labels=True,
        label_columns=("trial_type",),
    )
    assert strict["status"] == "BLOCKED"
    assert strict["recordings_without_supervised_labels"]


def test_bids_channel_counts_compare_types_not_total_rows(tmp_path):
    root = tmp_path / "dataset"
    eeg_dir = root / "sub-01" / "eeg"
    eeg_dir.mkdir(parents=True)
    (root / "dataset_description.json").write_text(
        json.dumps({"Name": "EEG with MISC auxiliaries", "BIDSVersion": "1.9.0"}),
        encoding="utf-8",
    )
    (root / "LICENSE").write_text("CC-BY-4.0", encoding="utf-8")
    (eeg_dir / "sub-01_task-test_eeg.vhdr").write_text("Brain Vision header", encoding="utf-8")
    (eeg_dir / "sub-01_task-test_eeg.json").write_text(
        json.dumps({
            "SamplingFrequency": 500,
            "EEGChannelCount": 64,
            "EOGChannelCount": 0,
            "ECGChannelCount": 0,
            "EMGChannelCount": 0,
            "MiscChannelCount": 3,
            "TriggerChannelCount": 0,
        }),
        encoding="utf-8",
    )
    rows = ["name\ttype\tunits"]
    rows.extend(f"EEG{i:02d}\tEEG\tµV" for i in range(64))
    rows.extend(("x_dir\tMISC\tn/a", "y_dir\tMISC\tn/a", "z_dir\tMISC\tn/a"))
    (eeg_dir / "sub-01_task-test_channels.tsv").write_text(
        "\n".join(rows) + "\n", encoding="utf-8"
    )
    report = audit_bids_root(root, require_channels=True)
    assert report["status"] == "PASS_WITH_WARNINGS"
    channels = report["recordings"][0]["channels"]
    assert channels["channel_rows"] == 67
    assert channels["channel_type_counts"] == {"EEG": 64, "MISC": 3}
    assert not any("CHANNEL_TYPE_COUNT_MISMATCH" in x for x in report["issues"])
    assert not any("TOTAL_CHANNEL_ROW_COUNT_MISMATCH" in x for x in report["issues"])


def test_bids_channel_type_count_mismatch_is_rejected_even_when_total_matches(tmp_path):
    root = tmp_path / "dataset"
    eeg_dir = root / "sub-01" / "eeg"
    eeg_dir.mkdir(parents=True)
    (root / "dataset_description.json").write_text(
        json.dumps({"Name": "Bad type map", "BIDSVersion": "1.9.0"}),
        encoding="utf-8",
    )
    (root / "LICENSE").write_text("CC-BY-4.0", encoding="utf-8")
    (eeg_dir / "sub-01_task-test_eeg.vhdr").write_text("Brain Vision header", encoding="utf-8")
    (eeg_dir / "sub-01_task-test_eeg.json").write_text(
        json.dumps({"SamplingFrequency": 500, "EEGChannelCount": 2, "MiscChannelCount": 0}),
        encoding="utf-8",
    )
    (eeg_dir / "sub-01_task-test_channels.tsv").write_text(
        "name\ttype\tunits\nC3\tEEG\tuV\nCz\tMISC\tn/a\n",
        encoding="utf-8",
    )
    report = audit_bids_root(root, require_channels=True)
    assert report["status"] == "BLOCKED"
    assert any("CHANNEL_TYPE_COUNT_MISMATCH" in x for x in report["issues"])


def test_brainvision_marker_audit_reports_marker_types_and_positions(tmp_path):
    root = make_dataset(tmp_path)
    eeg_dir = root / "sub-01" / "eeg"
    marker = eeg_dir / "sub-01_task-imagined_eeg.vmrk"
    marker.write_text(
        "Brain Vision Data Exchange Marker File, Version 1.0\n"
        "[Common Infos]\n"
        "DataFile=sub-01_task-imagined_eeg.eeg\n"
        "[Marker Infos]\n"
        "Mk1=New Segment,,1,1,0\n"
        "Mk2=Stimulus,S 1,501,1,0\n"
        "Mk3=Stimulus,S 2,1001,1,0\n",
        encoding="utf-8",
    )
    report = audit_bids_root(root)
    marker_report = report["recordings"][0]["brainvision_markers"]
    assert marker_report["marker_entry_count"] == 3
    assert marker_report["marker_type_counts"] == {
        "New Segment": 1, "Stimulus": 2
    }
    assert marker_report["markers"][1]["position_1based"] == 501
    assert marker_report["trial_label_semantics_verified"] is False


def test_empty_brainvision_marker_file_is_distinguished_from_file_absence(tmp_path):
    root = make_dataset(tmp_path)
    eeg_dir = root / "sub-01" / "eeg"
    marker = eeg_dir / "sub-01_task-imagined_eeg.vmrk"
    marker.write_text(
        "[Common Infos]\nDataFile=x.eeg\n[Marker Infos]\n; header only\n",
        encoding="utf-8",
    )
    report = audit_bids_root(root, require_markers=True)
    marker_report = report["recordings"][0]["brainvision_markers"]
    assert marker_report["marker_entry_count"] == 0
    assert "BRAINVISION_MARKER_FILE_EMPTY" in marker_report["issues"]
    assert report["status"] == "BLOCKED"


def test_brainvision_marker_file_absence_is_reported_when_required(tmp_path):
    root = make_dataset(tmp_path)
    report = audit_bids_root(root, require_markers=True)
    assert report["recordings_missing_brainvision_markers"]
    assert report["status"] == "BLOCKED"
