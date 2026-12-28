"""Audit a pinned NEMAR dataset against ORANTHRA source profiles.

This tool performs metadata/event/channel/marker and Git-annex materialization
checks only. It does not decode physiological samples, validate voltage scales,
run signal QC, prove permission for every purpose, or create training windows.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any

from training.nira.bids_audit import audit_bids_root, _read_json


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILES = REPO_ROOT / "datasets" / "nemar_source_profiles_v0.28.json"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _is_git_annex_pointer(path: Path) -> bool:
    try:
        prefix = path.read_bytes()[:512].decode("utf-8", errors="ignore")
    except OSError:
        return False
    return prefix.startswith("/annex/objects/") or (
        "git-annex" in prefix[:200].lower()
        and "SHA256E-" in prefix[:200]
    )


def _read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def _subject_and_session(recording_path: str) -> tuple[str | None, str | None]:
    parts = Path(recording_path).parts
    subject = next((part for part in parts if re.fullmatch(r"sub-[A-Za-z0-9]+", part)), None)
    session = next((part for part in parts if re.fullmatch(r"ses-[A-Za-z0-9]+", part)), None)
    return subject, session


def _signal_object_paths(root: Path, recording_path: str) -> list[Path]:
    recording = root / recording_path
    if recording.suffix.lower() == ".vhdr":
        return [
            recording,
            recording.with_suffix(".eeg"),
            recording.with_suffix(".vmrk"),
        ]
    return [recording]


def _profiled_event_audit(
    root: Path,
    recording: dict[str, Any],
    profile: dict[str, Any],
) -> dict[str, Any]:
    if profile["events_tsv_expected"] is False:
        return {
            "expected": False,
            "present": recording["events_present"],
            "training_labels_available": False,
            "reason": "release profile specifies no trial-level events.tsv",
        }

    event_info = recording.get("events")
    if not event_info:
        return {
            "expected": True,
            "present": False,
            "valid": False,
            "reason": "events.tsv missing",
        }

    event_path = root / event_info["path"]
    rows = _read_tsv(event_path)
    required_fields = (
        "onset", "duration", "trial_type", "word_index",
        "english_word", "korean_word",
    )
    missing_fields = [field for field in required_fields if not rows or field not in rows[0]]
    errors: list[str] = []
    if missing_fields:
        errors.append("missing_event_fields:" + ",".join(missing_fields))
    if len(rows) != int(profile["expected_events_per_recording"]):
        errors.append(
            f"event_count_mismatch:expected={profile['expected_events_per_recording']}:observed={len(rows)}"
        )

    observed_onsets: list[float] = []
    observed_durations: list[float] = []
    observed_word_indices: list[int] = []
    observed_trial_types: list[str] = []
    for row_number, row in enumerate(rows, start=2):
        try:
            onset = float(row["onset"])
            duration = float(row["duration"])
            word_index = int(row["word_index"])
            if not math.isfinite(onset) or not math.isfinite(duration):
                raise ValueError("non-finite event time")
            if duration <= 0:
                raise ValueError("event duration must be positive")
            observed_onsets.append(onset)
            observed_durations.append(duration)
            observed_word_indices.append(word_index)
            observed_trial_types.append(row["trial_type"].strip())
            if not row.get("english_word", "").strip():
                raise ValueError("english_word is empty")
            if not row.get("korean_word", "").strip():
                raise ValueError("korean_word is empty")
        except (KeyError, ValueError) as exc:
            errors.append(f"invalid_event_row_{row_number}:{exc}")

    if len(observed_durations) == len(rows):
        expected_duration = float(profile["expected_event_duration_s"])
        if any(
            not math.isclose(value, expected_duration, rel_tol=0.0, abs_tol=1e-4)
            for value in observed_durations
        ):
            errors.append("event_duration_not_fixed_4s")
    if len(observed_onsets) == len(rows):
        expected_onsets = [
            index * float(profile["expected_event_duration_s"])
            for index in range(len(rows))
        ]
        if any(
            not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-4)
            for actual, expected in zip(observed_onsets, expected_onsets)
        ):
            errors.append("event_onsets_not_contiguous_four_second_trials")
    if observed_word_indices and observed_word_indices != list(
        range(1, int(profile["expected_events_per_recording"]) + 1)
    ):
        errors.append("word_index_not_exactly_1_to_100")
    if observed_trial_types and len(set(observed_trial_types)) != len(rows):
        errors.append("trial_type_values_not_unique_within_session")

    return {
        "expected": True,
        "present": True,
        "event_count": len(rows),
        "unique_trial_type_count": len(set(observed_trial_types)),
        "word_index_min": min(observed_word_indices) if observed_word_indices else None,
        "word_index_max": max(observed_word_indices) if observed_word_indices else None,
        "onset_start_s": min(observed_onsets) if observed_onsets else None,
        "onset_end_s": max(observed_onsets) if observed_onsets else None,
        "duration_values_s": sorted(set(observed_durations)),
        "errors": errors,
        "valid": not errors,
    }


def audit_nemar_release(
    dataset_root: Path,
    *,
    dataset_id: str,
    profiles_path: Path = DEFAULT_PROFILES,
) -> dict[str, Any]:
    root = dataset_root.resolve()
    if not root.is_dir():
        raise ValueError(f"dataset root does not exist: {root}")

    profile_doc = json.loads(profiles_path.read_text(encoding="utf-8"))
    profiles = profile_doc.get("sources")
    if not isinstance(profiles, dict) or dataset_id not in profiles:
        raise ValueError(f"no pinned source profile for {dataset_id}")
    profile = profiles[dataset_id]

    description = _read_json(root / "dataset_description.json")
    nemar_metadata = _read_json(root / ".nemar" / "metadata.json")
    if description is None:
        raise ValueError("dataset_description.json is missing")
    if nemar_metadata is None:
        raise ValueError(".nemar/metadata.json is missing")

    errors: list[str] = []
    warnings: list[str] = []
    observed_version = str(description.get("Version", ""))
    if observed_version != profile["version"]:
        errors.append(
            f"dataset_version_mismatch:expected={profile['version']}:observed={observed_version}"
        )
    if description.get("DatasetType") != profile["dataset_type"]:
        errors.append(
            f"dataset_type_mismatch:expected={profile['dataset_type']}:observed={description.get('DatasetType')}"
        )
    if description.get("License") != profile["license"]:
        errors.append(
            f"license_mismatch:expected={profile['license']}:observed={description.get('License')}"
        )
    if nemar_metadata.get("source_hash") != profile["nemar_source_hash"]:
        errors.append("nemar_source_hash_mismatch")

    require_events = bool(profile["events_tsv_expected"])
    event_labels = tuple(profile.get("label_fields", ()))
    bids_report = audit_bids_root(
        root,
        require_events=require_events,
        require_channels=True,
        label_columns=event_labels,
    )
    recordings = bids_report["recordings"]

    if len(recordings) != int(profile["expected_recordings"]):
        errors.append(
            f"recording_count_mismatch:expected={profile['expected_recordings']}:observed={len(recordings)}"
        )

    subject_ids: set[str] = set()
    session_pairs: set[tuple[str, str]] = set()
    session_ids: set[str] = set()
    signal_files: list[dict[str, Any]] = []
    per_recording: list[dict[str, Any]] = []
    event_errors: list[str] = []
    marker_counts: list[int] = []
    total_trial_count = 0
    missing_expected_marker_files: list[str] = []

    for recording in recordings:
        subject, session = _subject_and_session(recording["recording_path"])
        if subject:
            subject_ids.add(subject)
        if session:
            session_ids.add(session)
            if subject:
                session_pairs.add((subject, session))

        observed_rate = recording["sampling_frequency_hz"]
        expected_rate = float(profile["sampling_frequency_hz"])
        if observed_rate is None or not math.isclose(
            float(observed_rate), expected_rate, rel_tol=0.0, abs_tol=1e-6
        ):
            errors.append(
                "sampling_frequency_mismatch:" + recording["recording_path"]
            )

        channel_report = recording.get("channels")
        observed_type_counts = (
            channel_report.get("channel_type_counts", {})
            if channel_report else {}
        )
        if observed_type_counts != profile["expected_channel_type_counts"]:
            errors.append(
                "channel_type_counts_mismatch:" + recording["recording_path"]
            )
        if channel_report and channel_report["channel_rows"] != int(profile["expected_channel_rows"]):
            errors.append(
                "channel_row_count_mismatch:" + recording["recording_path"]
            )
        if profile.get("expected_channel_names") and channel_report:
            if channel_report["channel_names"] != profile["expected_channel_names"]:
                errors.append(
                    "ordered_channel_names_mismatch:" + recording["recording_path"]
                )

        sidecar_path = root / recording["sidecar_path"] if recording["sidecar_path"] else None
        sidecar = _read_json(sidecar_path) if sidecar_path else None
        if sidecar and sidecar.get("RecordingType") != profile["recording_type"]:
            errors.append(
                "recording_type_mismatch:" + recording["recording_path"]
            )
        if (
            sidecar and profile.get("recording_duration_s") is not None
            and not math.isclose(
                float(sidecar.get("RecordingDuration", -1)),
                float(profile["recording_duration_s"]),
                rel_tol=0.0,
                abs_tol=1e-3,
            )
        ):
            errors.append(
                "recording_duration_mismatch:" + recording["recording_path"]
            )

        event_report = _profiled_event_audit(root, recording, profile)
        if not event_report.get("valid", not event_report.get("expected", True)):
            event_errors.extend(
                f"{recording['recording_path']}:{issue}"
                for issue in event_report.get("errors", [event_report.get("reason", "invalid_events")])
            )

        marker_report = recording.get("brainvision_markers")
        marker_count = (
            marker_report["marker_entry_count"] if marker_report else None
        )
        if marker_count is not None:
            marker_counts.append(marker_count)
        if (
            profile.get("brainvision_marker_file_expected")
            and not recording["brainvision_marker_file_present"]
        ):
            missing_expected_marker_files.append(recording["recording_path"])
            errors.append("BRAINVISION_MARKER_FILE_MISSING:" + recording["recording_path"])
        if profile.get("brainvision_marker_entries_expected") is not None:
            if marker_count is not None and marker_count != int(profile["brainvision_marker_entries_expected"]):
                errors.append(
                    "brainvision_marker_entry_count_mismatch:" + recording["recording_path"]
                )

        signal_object_reports = []
        for signal_path in _signal_object_paths(root, recording["recording_path"]):
            exists = signal_path.is_file()
            is_pointer = exists and _is_git_annex_pointer(signal_path)
            signal_object_reports.append({
                "path": str(signal_path.relative_to(root)),
                "exists": exists,
                "bytes": signal_path.stat().st_size if exists else 0,
                "git_annex_pointer": is_pointer,
                "sha256": (
                    _sha256(signal_path)
                    if exists and not is_pointer
                    else None
                ),
            })
        signal_files.extend(signal_object_reports)
        per_recording.append({
            "recording_path": recording["recording_path"],
            "subject_id": subject,
            "session_id": session,
            "sampling_frequency_hz": observed_rate,
            "channel_type_counts": observed_type_counts,
            "events": event_report,
            "brainvision_marker_entry_count": marker_count,
            "signal_objects": signal_object_reports,
        })

    if len(subject_ids) != int(profile["expected_participants"]):
        errors.append(
            f"participant_count_mismatch:expected={profile['expected_participants']}:observed={len(subject_ids)}"
        )
    if profile.get("expected_sessions") is not None:
        if len(session_pairs) != int(profile["expected_sessions"]):
            errors.append(
                f"participant_session_count_mismatch:expected={profile['expected_sessions']}:observed={len(session_pairs)}"
            )
    if profile.get("expected_sessions_per_participant") is not None:
        observed_per_participant: dict[str, set[str]] = {}
        for subject, session in session_pairs:
            observed_per_participant.setdefault(subject, set()).add(session)
        if any(
            len(values) != int(profile["expected_sessions_per_participant"])
            for values in observed_per_participant.values()
        ):
            errors.append("session_count_per_participant_mismatch")

    if profile["events_tsv_expected"]:
        if event_errors:
            errors.extend(event_errors)
        for recording in recordings:
            event_info = recording.get("events")
            if event_info:
                total_trial_count += int(event_info["event_count"])
        expected_total = profile.get("expected_total_trials")
        if expected_total is not None and total_trial_count != int(expected_total):
            errors.append(
                f"total_trial_count_mismatch:expected={expected_total}:observed={total_trial_count}"
            )
    else:
        if any(recording["events_present"] for recording in recordings):
            warnings.append("unexpected_events_tsv_present_for_profile")
        if any(count != int(profile["brainvision_marker_entries_expected"]) for count in marker_counts):
            errors.append("unexpected_brainvision_trial_marker_entries")

    missing_or_annexed = [
        item["path"] for item in signal_files
        if not item["exists"] or item["git_annex_pointer"]
    ]
    if missing_or_annexed:
        warnings.append("SIGNAL_OBJECTS_NOT_FULLY_MATERIALIZED")

    if errors:
        training_gate = {
            "status": "BLOCKED_SOURCE_PROFILE_VALIDATION",
            "reason": (
                "The local release does not satisfy the pinned source profile. "
                "Resolve all source metadata, channel, event and marker errors before training."
            ),
        }
    elif profile["modality"] == "eeg":
        training_gate = {
            "status": "BLOCKED",
            "reason": (
                "The pinned release has no trial-level events.tsv and no per-trial "
                "BrainVision markers. Recover the upstream FIF annotations and align "
                "them to the continuous EEG sample clock before supervised decoding."
            ),
        }
    else:
        training_gate = {
            "status": (
                "BLOCKED_SIGNAL_OBJECTS_NOT_MATERIALIZED"
                if missing_or_annexed
                else "CONDITIONAL_AFTER_SIGNAL_QC_AND_PURPOSE_PERMISSION_REVIEW"
            ),
            "reason": (
                "The release supports pre-segmented 100-word silent-articulation "
                "classification only. It has no continuous no-control exposure and "
                "cannot substantiate false activations/hour for free-running HCI."
            ),
        }

    return {
        "schema": "oranthra.nemar-release-audit.v0.28",
        "dataset_id": dataset_id,
        "profile_version": profile["version"],
        "profile_repository_commit": profile["repository_commit"],
        "dataset_root": str(root),
        "metadata_status": "BLOCKED" if errors else "PASS",
        "errors": errors,
        "warnings": warnings,
        "bids_audit_status": bids_report["status"],
        "recording_count": len(recordings),
        "participant_count": len(subject_ids),
        "participant_session_count": len(session_pairs),
        "session_id_count": len(session_ids),
        "event_validation_error_count": len(event_errors),
        "total_trial_count": total_trial_count,
        "expected_total_trial_count": profile.get("expected_total_trials"),
        "brainvision_marker_entry_counts": sorted(marker_counts),
        "recordings_missing_expected_marker_files": missing_expected_marker_files,
        "signal_objects_present_and_materialized": not missing_or_annexed,
        "signal_object_count": len(signal_files),
        "signal_objects_not_materialized": missing_or_annexed,
        "training_gate": training_gate,
        "release_profile_limitations": profile["limitations"],
        "per_recording": per_recording,
        "limitations": [
            "This is a source-profile and metadata/event audit; raw samples were not decoded.",
            "SHA-256 of a materialized signal file is recorded but does not prove its physical scale or scientific validity.",
            "Signal QC, units/reference verification, sample-level trigger alignment, source licence purpose review and consent scope remain separate gates.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset_root", type=Path)
    parser.add_argument("--dataset-id", choices=("nm001812", "nm001437"), required=True)
    parser.add_argument("--profiles", type=Path, default=DEFAULT_PROFILES)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = audit_nemar_release(
        args.dataset_root,
        dataset_id=args.dataset_id,
        profiles_path=args.profiles,
    )
    rendered = json.dumps(report, indent=2, sort_keys=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    if report["metadata_status"] == "BLOCKED":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
