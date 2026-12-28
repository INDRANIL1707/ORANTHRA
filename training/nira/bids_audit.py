"""File/event preflight for BIDS EEG and EMG datasets.

This tool audits metadata and event-table presence without loading raw signals.
It does not determine legal permission, signal quality, event correctness against
hardware triggers, or whether a dataset is suitable for a particular claim.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path
from typing import Any


EEG_SUFFIXES = (".vhdr", ".edf", ".bdf", ".set", ".fif")
EMG_SUFFIXES = (".vhdr", ".bdf", ".edf", ".set", ".fif")


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid JSON sidecar {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"JSON sidecar must contain an object: {path}")
    return value


def _matching_sidecar(recording: Path, modality: str) -> Path | None:
    name = recording.name
    pattern = rf"_{modality}(\.[^.]+)$"
    match = re.search(pattern, name)
    if not match:
        return None
    candidate = recording.with_name(name[:match.start()] + f"_{modality}.json")
    return candidate


def _matching_channels(recording: Path, modality: str) -> Path | None:
    name = recording.name
    pattern = rf"_{modality}(\.[^.]+)$"
    match = re.search(pattern, name)
    if not match:
        return None
    candidate = recording.with_name(name[:match.start()] + "_channels.tsv")
    return candidate if candidate.is_file() else None


def _read_channels(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        fields = set(reader.fieldnames or ())
        rows = list(reader)
    issues: list[str] = []
    if "name" not in fields:
        issues.append("missing_name_column")
    names = [row.get("name", "").strip() for row in rows]
    if any(not name for name in names):
        issues.append("empty_channel_name")
    if len(names) != len(set(names)):
        issues.append("duplicate_channel_name")
    if "units" not in fields:
        issues.append("units_column_missing")
    return {
        "path": str(path),
        "channel_rows": len(rows),
        "channel_names": names,
        "columns": sorted(fields),
        "issues": issues,
    }


def _matching_events(recording: Path, modality: str) -> Path | None:
    name = recording.name
    pattern = rf"_{modality}(\.[^.]+)$"
    match = re.search(pattern, name)
    if not match:
        return None
    base = name[:match.start()]
    candidates = (
        recording.with_name(base + "_events.tsv"),
        recording.parent.parent / (base + "_events.tsv"),
    )
    return next((path for path in candidates if path.is_file()), None)


def _read_events(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        fields = set(reader.fieldnames or ())
        missing = {"onset", "duration", "trial_type"} - fields
        rows = list(reader)
    issues: list[str] = []
    if missing:
        issues.append("missing_required_columns:" + ",".join(sorted(missing)))
    valid_rows = 0
    for number, row in enumerate(rows, start=2):
        try:
            onset = float(row["onset"])
            duration = float(row["duration"])
        except (KeyError, TypeError, ValueError):
            issues.append(f"invalid_time_fields_row_{number}")
            continue
        if not math.isfinite(onset) or not math.isfinite(duration):
            issues.append(f"non_finite_time_fields_row_{number}")
            continue
        if onset < 0 or duration < 0:
            issues.append(f"negative_time_field_row_{number}")
            continue
        if not row.get("trial_type", "").strip():
            issues.append(f"empty_trial_type_row_{number}")
            continue
        valid_rows += 1
    return {
        "path": str(path),
        "event_count": len(rows),
        "valid_event_count": valid_rows,
        "columns": sorted(fields),
        "issues": issues,
    }


def audit_bids_root(
    root: Path,
    *,
    require_events: bool = False,
    require_channels: bool = False,
) -> dict[str, Any]:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"dataset root does not exist: {root}")
    description_path = root / "dataset_description.json"
    description = _read_json(description_path)
    if description is None:
        raise ValueError("dataset_description.json is missing")

    license_path = root / "LICENSE"
    if not license_path.is_file():
        license_path = root / "license"
    has_license = license_path.is_file()

    recordings: list[dict[str, Any]] = []
    for modality, directory, suffixes in (
        ("eeg", "eeg", EEG_SUFFIXES),
        ("emg", "emg", EMG_SUFFIXES),
    ):
        # Support both sub-XX/eeg and sub-XX/ses-YY/eeg BIDS layouts.
        for recording in sorted(root.glob(f"sub-*/**/{directory}/*")):
            if not recording.is_file() or recording.suffix.lower() not in suffixes:
                continue
            sidecar_path = _matching_sidecar(recording, modality)
            sidecar = _read_json(sidecar_path) if sidecar_path else None
            events_path = _matching_events(recording, modality)
            event_report = _read_events(events_path) if events_path else None
            channels_path = _matching_channels(recording, modality)
            channel_report = _read_channels(channels_path) if channels_path else None
            sample_rate = None
            if sidecar:
                sample_rate = sidecar.get("SamplingFrequency")
                if sample_rate is not None:
                    try:
                        sample_rate = float(sample_rate)
                    except (TypeError, ValueError):
                        sample_rate = None
                    if sample_rate is not None and (
                        not math.isfinite(sample_rate) or sample_rate <= 0
                    ):
                        sample_rate = None
            recordings.append({
                "modality": modality,
                "recording_path": str(recording.relative_to(root)),
                "bytes": recording.stat().st_size,
                "sidecar_path": (
                    str(sidecar_path.relative_to(root))
                    if sidecar_path and sidecar_path.is_file() else None
                ),
                "sidecar_present": sidecar is not None,
                "sampling_frequency_hz": sample_rate,
                "channel_count": (
                    (sidecar or {}).get("EEGChannelCount")
                    if modality == "eeg" else (sidecar or {}).get("EMGChannelCount")
                ),
                "events": event_report,
                "events_present": event_report is not None,
                "channels": channel_report,
                "channels_present": channel_report is not None,
            })

    issues: list[str] = []
    channel_count_invalid = False
    if not has_license:
        issues.append("LICENSE_FILE_MISSING_REVIEW_TERMS")
    if not recordings:
        issues.append("NO_SUPPORTED_EEG_OR_EMG_RECORDINGS_FOUND")
    for item in recordings:
        if not item["sidecar_present"]:
            issues.append("SIDECAR_MISSING:" + item["recording_path"])
        if item["sampling_frequency_hz"] is None:
            issues.append("SAMPLING_FREQUENCY_UNAVAILABLE:" + item["recording_path"])
        if not item["events_present"]:
            issues.append("EVENTS_FILE_MISSING:" + item["recording_path"])
        elif item["events"]["issues"]:
            issues.append("EVENTS_INVALID:" + item["recording_path"])
        if not item["channels_present"]:
            issues.append("CHANNELS_FILE_MISSING:" + item["recording_path"])
        elif item["channels"]["issues"]:
            issues.append("CHANNELS_INVALID:" + item["recording_path"])
        if item["channels_present"] and item["channel_count"] is not None:
            raw_count = item["channel_count"]
            if (
                isinstance(raw_count, bool)
                or not isinstance(raw_count, (int, float))
                or not math.isfinite(float(raw_count))
                or int(raw_count) != raw_count
                or int(raw_count) < 1
            ):
                issues.append("CHANNEL_COUNT_INVALID:" + item["recording_path"])
                channel_count_invalid = True
            elif int(raw_count) != item["channels"]["channel_rows"]:
                issues.append("CHANNEL_COUNT_MISMATCH:" + item["recording_path"])
                channel_count_invalid = True

    missing_events = any(not item["events_present"] for item in recordings)
    invalid_events = any(
        item["events_present"] and bool(item["events"]["issues"])
        for item in recordings
    )
    missing_channels = any(not item["channels_present"] for item in recordings)
    invalid_channels = any(
        item["channels_present"] and bool(item["channels"]["issues"])
        for item in recordings
    )
    missing_sampling_frequency = any(
        item["sampling_frequency_hz"] is None for item in recordings
    )
    blocked = (
        not recordings
        or not has_license
        or invalid_events
        or invalid_channels
        or channel_count_invalid
        or missing_sampling_frequency
        or (require_events and missing_events)
        or (require_channels and missing_channels)
    )
    return {
        "schema": "oranthra.nira-bids-audit.v1",
        "dataset_root": str(root),
        "dataset_description": description,
        "license_file_present": has_license,
        "recording_count": len(recordings),
        "recordings": recordings,
        "issues": issues,
        "events_required": require_events,
        "channels_required": require_channels,
        "sampling_frequency_missing_count": sum(
            item["sampling_frequency_hz"] is None for item in recordings
        ),
        "missing_channel_recording_count": sum(
            not item["channels_present"] for item in recordings
        ),
        "missing_event_recording_count": sum(
            not item["events_present"] for item in recordings
        ),
        "status": "BLOCKED" if blocked else ("PASS_WITH_WARNINGS" if issues else "PASS"),
        "limitations": [
            "No raw samples were decoded or quality-scored.",
            "Event labels were not compared with hardware trigger traces.",
            "A present LICENSE file is not proof that every intended use is permitted.",
            "Signal units, reference, preprocessing lineage and participant consent require separate review.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset_root", type=Path)
    parser.add_argument("--require-events", action="store_true")
    parser.add_argument("--require-channels", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = audit_bids_root(
        args.dataset_root,
        require_events=args.require_events,
        require_channels=args.require_channels,
    )
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    if report["status"] == "BLOCKED":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
