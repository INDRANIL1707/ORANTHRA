"""Convert the pinned NEMAR nm001437 BIDS-EMG release into NIRA windows.

The release is already upstream filtered, downsampled to 512 Hz and segmented
into contiguous 4-second sessions. This adapter performs no filtering and no
resampling. It only verifies the fixed event grid, reads six ordered EMG
channels, converts MNE's SI Volts to the BIDS microvolt unit, and extracts
exactly the already annotated 4-second target-word windows.

No NO_CONTROL examples are created. Class index 0 remains reserved and
unobserved; class indices 1..100 correspond to the 100 labelled words.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile
from typing import Any, Sequence

import numpy as np

from training.nira.audit_nemar_release import (
    audit_nemar_release,
    _is_git_annex_pointer,
    _sha256,
)
from training.iipe.split_audit import audit_sequence_records


EXPECTED_CHANNELS = ("EMG1", "EMG2", "EMG3", "EMG4", "EMG5", "EMG6")
EXPECTED_RATE_HZ = 512.0
TRIAL_DURATION_S = 4.0
SAMPLES_PER_TRIAL = 2048
TRIALS_PER_SESSION = 100
PARTICIPANTS = 20
SESSIONS_PER_PARTICIPANT = 5
QUALITY_FEATURE_NAMES = (
    "good_channel_fraction",
    "exact_flatline_adjacent_fraction",
    "robust_outlier_fraction_abs_z_gt_8",
    "repeated_extrema_plateau_fraction_run_ge_3",
)
PREPROCESSING_REF = (
    "nemar.nm001437.v1.0.0.upstream-notch-bp20-210-downsample512-"
    "4s-epochs-bdf-volts-to-microvolts-qualityproxy-v1"
)


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if not reader.fieldnames:
            raise ValueError(f"TSV has no header: {path}")
        return list(reader)


def _quality_features(
    window_uV: np.ndarray,
    *,
    good_channel_fraction: float,
) -> np.ndarray:
    """Return four observable QC proxies, not a physiological artifact diagnosis."""
    if window_uV.ndim != 2 or not np.isfinite(window_uV).all():
        raise ValueError("quality features require finite [C,T] microvolt samples")
    if (
        isinstance(good_channel_fraction, bool)
        or not isinstance(good_channel_fraction, (int, float))
        or not math.isfinite(float(good_channel_fraction))
        or not 0.0 < float(good_channel_fraction) <= 1.0
    ):
        raise ValueError("good_channel_fraction must be in (0,1]")

    differences = np.diff(window_uV, axis=1)
    flatline_fraction = (
        float(np.mean(differences == 0.0)) if differences.size else 0.0
    )

    medians = np.median(window_uV, axis=1, keepdims=True)
    absolute_deviation = np.abs(window_uV - medians)
    mad = np.median(absolute_deviation, axis=1, keepdims=True)
    robust_scale = 1.4826 * mad
    standard_deviation = np.std(window_uV, axis=1, keepdims=True)
    robust_scale = np.where(
        robust_scale > np.finfo(np.float64).eps,
        robust_scale,
        standard_deviation,
    )
    robust_z = np.divide(
        absolute_deviation,
        robust_scale,
        out=np.zeros_like(absolute_deviation),
        where=robust_scale > np.finfo(np.float64).eps,
    )
    outlier_fraction = float(np.mean(robust_z > 8.0))

    plateau = np.zeros_like(window_uV, dtype=np.bool_)
    for channel in range(channels):
        signal = window_uV[channel]
        for extreme in (float(np.min(signal)), float(np.max(signal))):
            equal = signal == extreme
            edges = np.diff(np.pad(equal.astype(np.int8), (1, 1)))
            starts = np.flatnonzero(edges == 1)
            ends = np.flatnonzero(edges == -1)
            for start, end in zip(starts, ends):
                if end - start >= 3:
                    plateau[channel, start:end] = True
    plateau_fraction = float(np.mean(plateau))

    result = np.asarray(
        [float(good_channel_fraction), flatline_fraction, outlier_fraction, plateau_fraction],
        dtype=np.float32,
    )
    if not np.isfinite(result).all() or np.any(result < 0) or np.any(result > 1):
        raise ValueError("computed quality features are outside [0,1]")
    return result


def prepare_session_windows(
    signal_volts: np.ndarray,
    *,
    channel_names: Sequence[str],
    channel_status: Sequence[str],
    channel_units: Sequence[str],
    sampling_rate_hz: float,
    event_rows: Sequence[dict[str, str]],
    participant_id: str,
    session_label: str,
    recording_ref: str,
) -> dict[str, np.ndarray | list[str]]:
    """Pure, testable session-window conversion; input signal is in Volts."""
    if isinstance(sampling_rate_hz, bool) or not math.isclose(
        float(sampling_rate_hz), EXPECTED_RATE_HZ, rel_tol=0.0, abs_tol=1e-6
    ):
        raise ValueError("released BIDS signal must be 512 Hz; no resampling is performed")
    if tuple(channel_names) != EXPECTED_CHANNELS:
        raise ValueError("ordered source channel names must be exactly EMG1..EMG6")
    if len(channel_status) != len(EXPECTED_CHANNELS):
        raise ValueError("channel_status must have six entries")
    if len(channel_units) != len(EXPECTED_CHANNELS):
        raise ValueError("channel_units must have six entries")
    normalized_units = tuple(unit.strip().replace("μ", "µ").lower() for unit in channel_units)
    if any(unit not in {"uv", "µv"} for unit in normalized_units):
        raise ValueError("all six BIDS EMG channels must declare microvolt units")
    status = tuple(value.strip().lower() for value in channel_status)
    if any(value not in {"good", "bad"} for value in status):
        raise ValueError("every EMG channel status must be explicitly good or bad")
    channel_mask = np.asarray([value == "good" for value in status], dtype=np.bool_)
    if not channel_mask.any():
        raise ValueError("all six channels are marked bad")

    volts = np.asarray(signal_volts)
    expected_samples = int(round(TRIALS_PER_SESSION * TRIAL_DURATION_S * EXPECTED_RATE_HZ))
    if volts.shape != (len(EXPECTED_CHANNELS), expected_samples):
        raise ValueError(
            f"session signal must have shape [6,{expected_samples}], got {volts.shape}"
        )
    if not np.issubdtype(volts.dtype, np.number) or not np.isfinite(volts).all():
        raise ValueError("BDF signal must be finite numeric Volts")
    if len(event_rows) != TRIALS_PER_SESSION:
        raise ValueError(f"each source session must contain exactly {TRIALS_PER_SESSION} event rows")

    signal_uV = volts.astype(np.float64, copy=False) * 1e6
    if not np.isfinite(signal_uV).all():
        raise ValueError("unit conversion to microvolts produced non-finite samples")

    windows = np.empty(
        (TRIALS_PER_SESSION, len(EXPECTED_CHANNELS), SAMPLES_PER_TRIAL),
        dtype=np.float32,
    )
    sample_mask = np.ones((TRIALS_PER_SESSION, SAMPLES_PER_TRIAL), dtype=np.bool_)
    channel_masks = np.repeat(channel_mask[None, :], TRIALS_PER_SESSION, axis=0)
    quality = np.empty((TRIALS_PER_SESSION, 4), dtype=np.float32)
    class_labels = np.empty(TRIALS_PER_SESSION, dtype=np.int64)
    # The release contains no annotated reject/no-control periods. -1 means
    # abstention supervision is absent; never turn every target word into a
    # fabricated "do not abstain" target.
    abstain_labels = np.full(TRIALS_PER_SESSION, -1, dtype=np.int64)
    starts = np.empty(TRIALS_PER_SESSION, dtype=np.int64)
    ends = np.empty(TRIALS_PER_SESSION, dtype=np.int64)
    window_ids: list[str] = []
    stimulus_ids: list[str] = []
    class_names = ["NO_CONTROL"]
    seen_trial_types: set[str] = set()

    for index, event in enumerate(event_rows):
        try:
            onset = float(event["onset"])
            duration = float(event["duration"])
            word_index = int(event["word_index"])
            trial_type = event["trial_type"].strip()
            english_word = event["english_word"].strip()
            korean_word = event["korean_word"].strip()
        except (KeyError, ValueError) as exc:
            raise ValueError(f"event row {index + 2} has missing or invalid fields") from exc

        expected_onset = index * TRIAL_DURATION_S
        if not math.isclose(onset, expected_onset, rel_tol=0.0, abs_tol=1e-4):
            raise ValueError(
                f"trial {index + 1}: onset {onset} does not match expected {expected_onset}s"
            )
        if not math.isclose(duration, TRIAL_DURATION_S, rel_tol=0.0, abs_tol=1e-4):
            raise ValueError(f"trial {index + 1}: duration must be exactly 4 seconds")
        if word_index != index + 1:
            raise ValueError(f"trial {index + 1}: word_index must be {index + 1}")
        if not trial_type or not english_word or not korean_word:
            raise ValueError(f"trial {index + 1}: target label fields must be non-empty")
        if trial_type in seen_trial_types:
            raise ValueError(f"duplicate trial_type within session: {trial_type}")
        seen_trial_types.add(trial_type)

        start = int(round(onset * EXPECTED_RATE_HZ))
        end = start + int(round(duration * EXPECTED_RATE_HZ))
        if start < 0 or end > signal_uV.shape[1] or end - start != SAMPLES_PER_TRIAL:
            raise ValueError(f"trial {index + 1}: event interval falls outside the session array")
        window = signal_uV[:, start:end]
        if window.shape != (6, SAMPLES_PER_TRIAL):
            raise RuntimeError("internal window shape invariant failed")

        windows[index] = window.astype(np.float32)
        quality[index] = _quality_features(
            window[channel_mask],
            good_channel_fraction=float(channel_mask.mean()),
        )
        class_labels[index] = word_index
        starts[index] = start
        ends[index] = end
        window_ids.append(
            f"nm001437:{participant_id}:{session_label}:word_{word_index:03d}"
        )
        stimulus_ids.append(trial_type)
        class_names.append(
            f"WORD_{word_index:03d}_{re.sub(r'[^A-Za-z0-9]+', '_', trial_type).strip('_').upper()}"
        )

    if len(set(class_names)) != len(class_names):
        # Class zero is reserved; all target labels must remain unique.
        raise ValueError("word class vocabulary has duplicate labels")
    return {
        "window_id": window_ids,
        "stimulus_id": stimulus_ids,
        "signal": windows,
        "channel_mask": channel_masks,
        "sample_mask": sample_mask,
        "quality": quality,
        "class_labels": class_labels,
        "abstain_labels": abstain_labels,
        "window_start_sample": starts,
        "window_end_sample": ends,
        "class_names": class_names[1:],
        "sample_rate_hz": EXPECTED_RATE_HZ,
        "unit": "uV",
        "filtering_applied": False,
        "resampling_applied": False,
    }


def _read_session_mne(bdf_path: Path) -> tuple[np.ndarray, float, tuple[str, ...]]:
    if _is_git_annex_pointer(bdf_path):
        raise RuntimeError(
            f"{bdf_path} is a Git-annex pointer, not materialized BDF data; "
            "retrieve its Annex object before conversion"
        )
    try:
        import mne
    except ImportError as exc:
        raise ImportError(
            "NIRA BDF conversion requires MNE-Python; install the NIRA data dependencies"
        ) from exc

    raw = mne.io.read_raw_bdf(str(bdf_path), preload=False, verbose="ERROR")
    try:
        sampling_rate = float(raw.info["sfreq"])
        missing = [name for name in EXPECTED_CHANNELS if name not in raw.ch_names]
        if missing:
            raise ValueError("BDF is missing expected EMG channels: " + ", ".join(missing))
        volts = raw.get_data(picks=list(EXPECTED_CHANNELS))
        return volts, sampling_rate, tuple(EXPECTED_CHANNELS)
    finally:
        raw.close()


def _load_profile(profile_path: Path) -> dict[str, Any]:
    document = json.loads(profile_path.read_text(encoding="utf-8"))
    try:
        profile = document["sources"]["nm001437"]
    except (KeyError, TypeError) as exc:
        raise ValueError("NEMAR profile file does not define nm001437") from exc
    return profile


def _participant_splits(participants: list[str], *, seed: int) -> dict[str, str]:
    unique = sorted(set(participants))
    if len(unique) != PARTICIPANTS:
        raise ValueError(f"expected {PARTICIPANTS} participants, found {len(unique)}")
    shuffled = list(unique)
    np.random.default_rng(seed).shuffle(shuffled)
    train_end = 12
    validation_end = 16
    return {
        participant: (
            "train" if index < train_end
            else "validation" if index < validation_end
            else "test"
        )
        for index, participant in enumerate(shuffled)
    }


def _split_for_session(
    participant_id: str,
    session_order: int,
    *,
    mode: str,
    participant_assignments: dict[str, str] | None,
) -> str:
    if mode == "participant_disjoint":
        assert participant_assignments is not None
        return participant_assignments[participant_id]
    if mode == "session_forward":
        if session_order <= 3:
            return "train"
        if session_order == 4:
            return "validation"
        if session_order == 5:
            return "test"
    raise ValueError("unknown split mode or session order outside 1..5")


def convert_release(
    dataset_root: Path,
    output_dir: Path,
    *,
    split_mode: str = "participant_disjoint",
    seed: int = 41,
    profiles_path: Path | None = None,
) -> dict[str, Any]:
    if split_mode not in {"participant_disjoint", "session_forward"}:
        raise ValueError("split_mode must be participant_disjoint or session_forward")
    root = dataset_root.resolve()
    profile_path = profiles_path or (
        Path(__file__).resolve().parents[2] / "datasets" / "nemar_source_profiles_v0.28.json"
    )
    profile = _load_profile(profile_path)

    release_audit = audit_nemar_release(
        root,
        dataset_id="nm001437",
        profiles_path=profile_path,
    )
    if release_audit["metadata_status"] != "PASS":
        raise ValueError(
            "NEMAR nm001437 source profile audit failed: "
            + "; ".join(release_audit["errors"])
        )
    if not release_audit["signal_objects_present_and_materialized"]:
        raise ValueError("one or more BDF/Git-annex signal objects are not materialized")

    recording_paths = sorted(
        path for path in root.glob("sub-*/ses-*/emg/*_emg.bdf")
        if path.is_file()
    )
    if len(recording_paths) != int(profile["expected_recordings"]):
        raise ValueError("BDF recording count changed after source audit")

    participants = sorted({
        match.group(1)
        for path in recording_paths
        if (match := re.search(r"(sub-[A-Za-z0-9]+)", str(path.relative_to(root))))
    })
    participant_assignments = (
        _participant_splits(participants, seed=seed)
        if split_mode == "participant_disjoint" else None
    )

    total_windows = int(profile["expected_total_trials"])
    output_dir.mkdir(parents=True, exist_ok=True)
    metadata_fields = {
        "window_id": [],
        "participant_id": [],
        "session_id": [],
        "task_id": [],
        "stimulus_id": [],
        "recording_ref": [],
    }
    split_rows: list[dict[str, Any]] = []
    input_file_records: list[dict[str, Any]] = []
    class_names: list[str] | None = None
    row_cursor = 0

    with tempfile.TemporaryDirectory(prefix="oranthra-nira-semgscratch-") as scratch:
        scratch_path = Path(scratch)
        signal_mem = np.lib.format.open_memmap(
            scratch_path / "signal.npy",
            mode="w+",
            dtype=np.float32,
            shape=(total_windows, 6, SAMPLES_PER_TRIAL),
        )
        channel_mask_mem = np.lib.format.open_memmap(
            scratch_path / "channel_mask.npy",
            mode="w+",
            dtype=np.bool_,
            shape=(total_windows, 6),
        )
        sample_mask_mem = np.lib.format.open_memmap(
            scratch_path / "sample_mask.npy",
            mode="w+",
            dtype=np.bool_,
            shape=(total_windows, SAMPLES_PER_TRIAL),
        )
        quality_mem = np.lib.format.open_memmap(
            scratch_path / "quality.npy",
            mode="w+",
            dtype=np.float32,
            shape=(total_windows, 4),
        )
        class_labels = np.empty(total_windows, dtype=np.int64)
        abstain_labels = np.empty(total_windows, dtype=np.int64)
        window_start = np.empty(total_windows, dtype=np.int64)
        window_end = np.empty(total_windows, dtype=np.int64)

        for bdf_path in recording_paths:
            relative_bdf = bdf_path.relative_to(root)
            parts = relative_bdf.parts
            participant_id = next(part for part in parts if part.startswith("sub-"))
            session_label = next(part for part in parts if part.startswith("ses-"))
            session_order = int(session_label.removeprefix("ses-"))
            recording_stem = bdf_path.name.removesuffix("_emg.bdf")
            base_stem = recording_stem.removesuffix("_emg")
            sidecar = json.loads(
                bdf_path.with_name(recording_stem + "_emg.json").read_text(encoding="utf-8")
            )
            channels_path = bdf_path.with_name(base_stem + "_channels.tsv")
            events_path = bdf_path.with_name(base_stem + "_events.tsv")
            channel_rows = read_tsv(channels_path)
            event_rows = read_tsv(events_path)
            names = tuple(row["name"] for row in channel_rows)
            statuses = tuple(row["status"] for row in channel_rows)
            units = tuple(row["units"] for row in channel_rows)
            if float(sidecar.get("SamplingFrequency", -1)) != EXPECTED_RATE_HZ:
                raise ValueError(f"sampling rate mismatch in {relative_bdf}")
            if int(sidecar.get("EMGChannelCount", -1)) != 6:
                raise ValueError(f"EMGChannelCount mismatch in {relative_bdf}")
            if str(sidecar.get("RecordingType", "")).lower() != "discontinuous":
                raise ValueError(f"RecordingType mismatch in {relative_bdf}")
            if not math.isclose(float(sidecar.get("RecordingDuration", -1)), 400.0, abs_tol=1e-3):
                raise ValueError(f"RecordingDuration mismatch in {relative_bdf}")

            volts, sample_rate, raw_names = _read_session_mne(bdf_path)
            if raw_names != EXPECTED_CHANNELS:
                raise ValueError("MNE returned EMG channels in an unexpected order")
            session_windows = prepare_session_windows(
                volts,
                channel_names=names,
                channel_status=statuses,
                channel_units=units,
                sampling_rate_hz=sample_rate,
                event_rows=event_rows,
                participant_id=participant_id,
                session_label=session_label,
                recording_ref=relative_bdf.as_posix(),
            )
            if class_names is None:
                class_names = ["NO_CONTROL"] + list(session_windows["class_names"])
            elif class_names[1:] != list(session_windows["class_names"]):
                raise ValueError("word class vocabulary changes across sessions")

            count = len(session_windows["window_id"])
            end_cursor = row_cursor + count
            signal_mem[row_cursor:end_cursor] = session_windows["signal"]
            channel_mask_mem[row_cursor:end_cursor] = session_windows["channel_mask"]
            sample_mask_mem[row_cursor:end_cursor] = session_windows["sample_mask"]
            quality_mem[row_cursor:end_cursor] = session_windows["quality"]
            class_labels[row_cursor:end_cursor] = session_windows["class_labels"]
            abstain_labels[row_cursor:end_cursor] = session_windows["abstain_labels"]
            window_start[row_cursor:end_cursor] = session_windows["window_start_sample"]
            window_end[row_cursor:end_cursor] = session_windows["window_end_sample"]

            split_name = _split_for_session(
                participant_id,
                session_order,
                mode=split_mode,
                participant_assignments=participant_assignments,
            )
            unique_session_id = f"{participant_id}_{session_label}"
            for index, window_id in enumerate(session_windows["window_id"]):
                metadata_fields["window_id"].append(window_id)
                metadata_fields["participant_id"].append(participant_id)
                metadata_fields["session_id"].append(unique_session_id)
                metadata_fields["task_id"].append("silentspeech")
                metadata_fields["stimulus_id"].append(session_windows["stimulus_id"][index])
                metadata_fields["recording_ref"].append(relative_bdf.as_posix())
                split_rows.append({
                    "sequence_id": window_id,
                    "split": split_name,
                    "participant_id": participant_id,
                    "session_id": unique_session_id,
                    "task_id": "silentspeech",
                    "stimulus_id": session_windows["stimulus_id"][index],
                    "session_order": session_order,
                })
            input_file_records.extend(
                {
                    "path": relative.as_posix(),
                    "sha256": _sha256(root / relative),
                    "bytes": (root / relative).stat().st_size,
                }
                for relative in (
                    relative_bdf,
                    bdf_path.with_name(recording_stem + "_emg.json").relative_to(root),
                    channels_path.relative_to(root),
                    events_path.relative_to(root),
                )
            )
            row_cursor = end_cursor

        if row_cursor != total_windows:
            raise ValueError(
                f"window count mismatch: expected {total_windows}, produced {row_cursor}"
            )
        if class_names is None:
            raise RuntimeError("no NIRA class vocabulary was constructed")

        split_manifest_path = output_dir / "nira_splits.tsv"
        with split_manifest_path.open("w", newline="", encoding="utf-8") as handle:
            fieldnames = (
                "sequence_id", "split", "participant_id", "session_id",
                "task_id", "stimulus_id", "session_order",
            )
            writer = csv.DictWriter(handle, fieldnames=fieldnames, delimiter="\t")
            writer.writeheader()
            writer.writerows(split_rows)

        split_report = audit_sequence_records(
            split_rows,
            mode=split_mode,
            stimulus_disjoint=False,
        )
        split_hash = _sha256(split_manifest_path)

        archive_path = output_dir / "nira_nm001437_semg_windows.npz"
        arrays = {
            **{
                key: np.asarray(values, dtype=np.str_)
                for key, values in metadata_fields.items()
            },
            "window_start_sample": window_start,
            "window_end_sample": window_end,
            "signal": signal_mem,
            "channel_mask": channel_mask_mem,
            "sample_mask": sample_mask_mem,
            "quality": quality_mem,
            "class_labels": class_labels,
            "abstain_labels": abstain_labels,
        }
        np.savez_compressed(archive_path, **arrays)

    config = {
        "modality": "semg",
        "channel_names": list(EXPECTED_CHANNELS),
        "sampling_rate_hz": EXPECTED_RATE_HZ,
        "bandpass_hz": [20.0, 210.0],
        "preprocessing_ref": PREPROCESSING_REF,
        "class_names": class_names,
        "observed_class_ids": list(range(1, 101)),
        "interaction_evidence_eligible": False,
        "quality_dim": 4,
        "quality_feature_names": list(QUALITY_FEATURE_NAMES),
        "hidden_dim": 96,
        "kernel_size": 9,
        "dilations": [1, 2, 4, 8],
        "dropout": 0.1,
        "target_scope": "100-word pre-segmented silent-articulation classification",
        "no_control_examples_observed": 0,
    }
    config_path = output_dir / "nira_semg_config.json"
    config_path.write_text(
        json.dumps(config, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    code_digest = hashlib.sha256(
        Path(__file__).read_bytes()
        + Path(__file__).with_name("bids_audit.py").read_bytes()
        + Path(__file__).with_name("audit_nemar_release.py").read_bytes()
        + (Path(__file__).resolve().parents[2] / "training" / "iipe" / "split_audit.py").read_bytes()
    ).hexdigest()
    source_file_hashes = hashlib.sha256(
        json.dumps(
            sorted(input_file_records, key=lambda item: item["path"]),
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    manifest = {
        "schema": "oranthra.nira-preprocessing-manifest.v1",
        "dataset_id": "nm001437",
        "dataset_version": profile["version"],
        "dataset_doi": profile["doi"],
        "upstream_doi": profile["upstream_doi"],
        "source_repository_commit": profile["repository_commit"],
        "source_tree_hash": profile["nemar_source_hash"],
        "source_file_hashes_sha256": source_file_hashes,
        "input_file_count": len(input_file_records),
        "input_recording_count": len(recording_paths),
        "input_total_trial_count": row_cursor,
        "split_mode": split_mode,
        "split_manifest_sha256": split_hash,
        "split_audit": split_report,
        "output_sha256": _sha256(archive_path),
        "output_file": archive_path.name,
        "config_sha256": _sha256(config_path),
        "config_file": config_path.name,
        "preprocessing_code_sha256": code_digest,
        "preprocessing_ref": PREPROCESSING_REF,
        "input_sampling_rate_hz": 512.0,
        "output_sampling_rate_hz": 512.0,
        "input_units": "V (MNE SI representation)",
        "output_units": "uV",
        "unit_scale_factor": 1_000_000.0,
        "filtering_applied_by_oranthra": False,
        "resampling_applied_by_oranthra": False,
        "event_window_duration_s": 4.0,
        "samples_per_window": 2048,
        "windows_are_non_overlapping_source_trials": True,
        "quality_feature_schema": list(QUALITY_FEATURE_NAMES),
        "quality_features_are_heuristic_proxies": True,
        "class_names": class_names,
        "no_control_class_id": 0,
        "no_control_sample_count": 0,
        "observed_class_ids": list(range(1, 101)),
        "unobserved_class_names": ["NO_CONTROL"],
        "interaction_evidence_eligible": False,
        "abstention_labels_observed": False,
        "abstention_label_count": 0,
        "target_word_class_count": 100,
        "target_word_sample_count": row_cursor,
        "signal_object_bytes_hashed": True,
        "training_gate": "NEEDS_SEPARATE_DATASET_PERMISSION_MANIFEST_AND_SIGNAL_QC",
    }
    preprocessing_path = output_dir / "nira_preprocessing_manifest.json"
    preprocessing_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return {
        "archive": str(archive_path),
        "split_manifest": str(split_manifest_path),
        "config": str(config_path),
        "preprocessing_manifest": str(preprocessing_path),
        "window_count": row_cursor,
        "class_count_including_reserved_no_control": len(class_names),
        "split_audit": split_report,
        "no_control_examples": 0,
        "interaction_evidence_eligible": False,
        "preprocessing_ref": PREPROCESSING_REF,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--split-mode",
        choices=("participant_disjoint", "session_forward"),
        default="participant_disjoint",
    )
    parser.add_argument("--seed", type=int, default=41)
    parser.add_argument("--profiles", type=Path)
    args = parser.parse_args()
    report = convert_release(
        args.dataset_root,
        args.output_dir,
        split_mode=args.split_mode,
        seed=args.seed,
        profiles_path=args.profiles,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
