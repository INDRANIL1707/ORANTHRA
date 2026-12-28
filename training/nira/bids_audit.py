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
from typing import Any, Sequence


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


CHANNEL_COUNT_FIELDS = {
    "EEG": "EEGChannelCount",
    "EOG": "EOGChannelCount",
    "ECG": "ECGChannelCount",
    "EMG": "EMGChannelCount",
    "MISC": "MiscChannelCount",
    "TRIG": "TriggerChannelCount",
}


def _read_channels(path: Path, *, expected_sampling_rate_hz: float | None = None) -> dict[str, Any]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        fields = list(reader.fieldnames or ())
        rows = list(reader)
    issues: list[str] = []
    required = ("name", "type", "units")
    missing = [field for field in required if field not in fields]
    if missing:
        issues.append("missing_required_columns:" + ",".join(missing))

    names = [row.get("name", "").strip() for row in rows]
    types = [row.get("type", "").strip().upper() for row in rows]
    units = [row.get("units", "").strip() for row in rows]
    type_counts = {
        channel_type: types.count(channel_type)
        for channel_type in sorted(set(types))
    }
    channel_sampling_rates: list[float] = []
    invalid_channel_sampling_rate_rows: list[int] = []
    if "sampling_frequency" in fields:
        for row_number, row in enumerate(rows, start=2):
            value = row.get("sampling_frequency", "").strip()
            if not value or value.lower() == "n/a":
                continue
            try:
                rate = float(value)
            except ValueError:
                invalid_channel_sampling_rate_rows.append(row_number)
                continue
            if not math.isfinite(rate) or rate <= 0:
                invalid_channel_sampling_rate_rows.append(row_number)
            else:
                channel_sampling_rates.append(rate)

    if "name" in fields:
        if any(not name or name.lower() == "n/a" for name in names):
            issues.append("empty_channel_name")
        if len(names) != len(set(names)):
            issues.append("duplicate_channel_name")
    if "type" in fields:
        if any(not channel_type or channel_type.lower() == "n/a" for channel_type in types):
            issues.append("empty_channel_type")
    if "units" in fields:
        if any(not unit for unit in units):
            issues.append("empty_channel_units")
    if invalid_channel_sampling_rate_rows:
        issues.append(
            "invalid_channel_sampling_frequency_rows:"
            + ",".join(map(str, invalid_channel_sampling_rate_rows))
        )
    if expected_sampling_rate_hz is not None and channel_sampling_rates:
        if any(
            not math.isclose(
                rate, expected_sampling_rate_hz, rel_tol=0.0, abs_tol=1e-6
            )
            for rate in channel_sampling_rates
        ):
            issues.append("CHANNEL_SAMPLING_FREQUENCY_MISMATCH")

    return {
        "path": str(path),
        "channel_rows": len(rows),
        "channel_names": names,
        "channel_types": types,
        "channel_units": units,
        "channel_type_counts": type_counts,
        "channel_sampling_rates_hz": channel_sampling_rates,
        "columns": fields,
        "issues": issues,
    }



def _matching_brainvision_marker(recording: Path) -> Path | None:
    if recording.suffix.lower() != ".vhdr":
        return None
    candidate = recording.with_suffix(".vmrk")
    return candidate if candidate.is_file() else None


def _read_brainvision_markers(path: Path) -> dict[str, Any]:
    """Audit BrainVision marker records without inventing their semantics."""
    marker_rows: list[dict[str, Any]] = []
    inside_marker_info = False
    malformed_rows: list[int] = []
    with path.open("r", encoding="utf-8-sig", errors="replace") as handle:
        for line_number, raw_line in enumerate(handle, start=1):
            line = raw_line.strip()
            if not line or line.startswith(";"):
                continue
            if line.startswith("[") and line.endswith("]"):
                inside_marker_info = line.lower() == "[marker infos]"
                continue
            if not inside_marker_info or not re.match(r"^Mk\d+\s*=", line, re.IGNORECASE):
                continue
            try:
                _key, payload = line.split("=", 1)
                fields = payload.split(",", 4)
                if len(fields) < 3:
                    raise ValueError("marker has fewer than three fields")
                marker_type = fields[0].strip()
                description = fields[1].strip()
                position = int(fields[2].strip())
                size = int(fields[3].strip()) if len(fields) > 3 and fields[3].strip() else None
                channel = int(fields[4].strip()) if len(fields) > 4 and fields[4].strip() else None
                if not marker_type or position < 1 or (size is not None and size < 1):
                    raise ValueError("marker type, position or size is invalid")
                marker_rows.append({
                    "type": marker_type,
                    "description": description,
                    "position_1based": position,
                    "size_samples": size,
                    "channel_1based": channel,
                })
            except (ValueError, IndexError):
                malformed_rows.append(line_number)

    type_counts: dict[str, int] = {}
    for marker in marker_rows:
        marker_type = marker["type"]
        type_counts[marker_type] = type_counts.get(marker_type, 0) + 1
    segment_only = bool(marker_rows) and all(
        str(marker["type"]).strip().lower() in {
            "new segment", "comment", "syncstatus",
        }
        for marker in marker_rows
    )
    return {
        "path": str(path),
        "marker_entry_count": len(marker_rows),
        "marker_type_counts": type_counts,
        "markers": marker_rows,
        "malformed_marker_line_numbers": malformed_rows,
        "segment_or_comment_only": segment_only,
        "trial_label_semantics_verified": False,
        "issues": (
            ["BRAINVISION_MARKER_FILE_EMPTY"] if not marker_rows else []
        ) + (
            ["BRAINVISION_MARKER_ROWS_MALFORMED"] if malformed_rows else []
        ),
    }

def _optional_bids_number(value: object, *, field: str, row_number: int) -> float | None:
    if not isinstance(value, str):
        raise ValueError(f"{field} is not text")
    normalized = value.strip()
    if not normalized or normalized.lower() == "n/a":
        return None
    try:
        numeric = float(normalized)
    except ValueError as exc:
        raise ValueError(f"invalid_{field}_row_{row_number}") from exc
    if not math.isfinite(numeric):
        raise ValueError(f"non_finite_{field}_row_{row_number}")
    return numeric


def _read_events(
    path: Path,
    *,
    label_columns: Sequence[str] = (),
) -> dict[str, Any]:
    """Read BIDS events while separating BIDS validity from training readiness.

    BIDS allows negative onset values and uses n/a for unavailable timing.
    Such rows are not malformed BIDS, but labelled rows with unknown onset
    cannot be converted into sample-aligned supervised training windows.
    """
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        fields = list(reader.fieldnames or ())
        rows = list(reader)

    required = ("onset", "duration")
    missing = [field for field in required if field not in fields]
    issues: list[str] = []
    if missing:
        issues.append("missing_required_columns:" + ",".join(missing))
    if not rows:
        issues.append("no_event_rows")

    candidate_annotation_columns = [
        field for field in fields
        if field not in {"onset", "duration", "sample"}
    ]
    selected_label_columns = tuple(dict.fromkeys(label_columns))
    missing_label_columns = [
        field for field in selected_label_columns if field not in fields
    ]
    valid_rows = 0
    unknown_onset_count = 0
    negative_onset_count = 0
    unknown_duration_count = 0
    labelled_event_count = 0
    labelled_unknown_onset_count = 0
    row_issues: list[str] = []

    for number, row in enumerate(rows, start=2):
        if missing:
            continue
        try:
            onset = _optional_bids_number(
                row.get("onset"), field="onset", row_number=number
            )
            duration = _optional_bids_number(
                row.get("duration"), field="duration", row_number=number
            )
        except ValueError as exc:
            row_issues.append(str(exc))
            continue

        if onset is None:
            unknown_onset_count += 1
        elif onset < 0:
            negative_onset_count += 1
        if duration is None:
            unknown_duration_count += 1
        elif duration < 0:
            row_issues.append(f"negative_duration_row_{number}")
            continue

        has_label = any(
            isinstance(row.get(field), str)
            and row[field].strip()
            and row[field].strip().lower() != "n/a"
            for field in selected_label_columns
            if field in fields
        )
        if has_label:
            labelled_event_count += 1
            if onset is None:
                labelled_unknown_onset_count += 1
        valid_rows += 1

    issues.extend(row_issues)
    for issue in row_issues:
        if issue not in issues:
            issues.append(issue)

    event_count = len(rows)
    unlabeled_event_count = event_count - labelled_event_count
    supervised_label_ready = labelled_event_count > 0
    supervised_timing_ready = (
        supervised_label_ready and labelled_unknown_onset_count == 0
    )
    return {
        "path": str(path),
        "event_count": event_count,
        "valid_event_count": valid_rows,
        "columns": fields,
        "candidate_annotation_columns": candidate_annotation_columns,
        "selected_label_columns": list(selected_label_columns),
        "missing_selected_label_columns": missing_label_columns,
        "labelled_event_count": labelled_event_count,
        "unlabelled_event_count": unlabeled_event_count,
        "unknown_onset_count": unknown_onset_count,
        "negative_onset_count": negative_onset_count,
        "unknown_duration_count": unknown_duration_count,
        "labelled_unknown_onset_count": labelled_unknown_onset_count,
        "supervised_label_ready": supervised_label_ready,
        "supervised_timing_ready": supervised_timing_ready,
        "issues": issues,
    }

def audit_bids_root(
    root: Path,
    *,
    require_events: bool = False,
    require_channels: bool = False,
    require_markers: bool = False,
    require_supervised_labels: bool = False,
    require_timed_labels: bool = False,
    label_columns: Sequence[str] = (),
) -> dict[str, Any]:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"dataset root does not exist: {root}")
    if isinstance(label_columns, str):
        raise ValueError("label_columns must be a sequence of explicit column names")
    normalized_label_columns = tuple(dict.fromkeys(label_columns))
    if any(
        not isinstance(field, str) or not field.strip()
        or field in {"onset", "duration", "sample"}
        for field in normalized_label_columns
    ):
        raise ValueError(
            "label_columns must contain non-empty non-core annotation column names"
        )
    description_path = root / "dataset_description.json"
    description = _read_json(description_path)
    if description is None:
        raise ValueError("dataset_description.json is missing")

    license_path = root / "LICENSE"
    if not license_path.is_file():
        license_path = root / "license"
    has_license_file = license_path.is_file()
    license_metadata = description.get("License")
    license_declared = has_license_file or (
        isinstance(license_metadata, str) and bool(license_metadata.strip())
    )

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
            event_report = (
                _read_events(events_path, label_columns=normalized_label_columns)
                if events_path else None
            )
            channels_path = _matching_channels(recording, modality)
            sample_rate = None
            if sidecar:
                sample_rate = sidecar.get("SamplingFrequency")
                if isinstance(sample_rate, bool) or not isinstance(sample_rate, (int, float)):
                    sample_rate = None
                elif not math.isfinite(float(sample_rate)) or float(sample_rate) <= 0:
                    sample_rate = None
                else:
                    sample_rate = float(sample_rate)
            channel_report = (
                _read_channels(
                    channels_path,
                    expected_sampling_rate_hz=sample_rate,
                )
                if channels_path else None
            )
            marker_path = _matching_brainvision_marker(recording)
            marker_report = (
                _read_brainvision_markers(marker_path)
                if marker_path else None
            )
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
                "brainvision_markers": marker_report,
                "brainvision_marker_file_present": marker_report is not None,
            })

    issues: list[str] = []
    channel_count_invalid = False
    if not license_declared:
        issues.append("LICENSE_NOT_DECLARED_REVIEW_TERMS")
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
                or int(raw_count) < 0
            ):
                issues.append("CHANNEL_COUNT_INVALID:" + item["recording_path"])
                channel_count_invalid = True
            else:
                expected_type = "EEG" if item["modality"] == "eeg" else "EMG"
                observed_type_count = item["channels"]["channel_type_counts"].get(
                    expected_type, 0
                )
                if int(raw_count) != observed_type_count:
                    issues.append(
                        "CHANNEL_TYPE_COUNT_MISMATCH:"
                        + item["recording_path"]
                        + f":{expected_type}:expected={int(raw_count)}:observed={observed_type_count}"
                    )
                    channel_count_invalid = True
            sidecar = _read_json(root / item["sidecar_path"]) if item["sidecar_path"] else None
            if sidecar and item["channels_present"]:
                for channel_type, field_name in CHANNEL_COUNT_FIELDS.items():
                    declared = sidecar.get(field_name)
                    if declared is None:
                        continue
                    if (
                        isinstance(declared, bool)
                        or not isinstance(declared, (int, float))
                        or not math.isfinite(float(declared))
                        or int(declared) != declared
                        or int(declared) < 0
                    ):
                        issues.append(
                            "CHANNEL_TYPE_COUNT_INVALID:"
                            + item["recording_path"]
                            + ":"
                            + field_name
                        )
                        channel_count_invalid = True
                        continue
                    observed = item["channels"]["channel_type_counts"].get(
                        channel_type, 0
                    )
                    if int(declared) != observed:
                        issues.append(
                            "CHANNEL_TYPE_COUNT_MISMATCH:"
                            + item["recording_path"]
                            + f":{channel_type}:expected={int(declared)}:observed={observed}"
                        )
                        channel_count_invalid = True
                declared_total = sum(
                    int(sidecar[field_name])
                    for field_name in CHANNEL_COUNT_FIELDS.values()
                    if field_name in sidecar
                    and isinstance(sidecar[field_name], (int, float))
                    and not isinstance(sidecar[field_name], bool)
                    and math.isfinite(float(sidecar[field_name]))
                    and int(sidecar[field_name]) == sidecar[field_name]
                    and int(sidecar[field_name]) >= 0
                )
                if declared_total and declared_total != item["channels"]["channel_rows"]:
                    issues.append(
                        "TOTAL_CHANNEL_ROW_COUNT_MISMATCH:"
                        + item["recording_path"]
                        + f":expected={declared_total}:observed={item['channels']['channel_rows']}"
                    )
                    channel_count_invalid = True
        if item["brainvision_marker_file_present"]:
            if item["brainvision_markers"]["issues"]:
                issues.extend(
                    issue + ":" + item["recording_path"]
                    for issue in item["brainvision_markers"]["issues"]
                )

    missing_events = any(not item["events_present"] for item in recordings)
    invalid_events = any(
        item["events_present"] and bool(item["events"]["issues"])
        for item in recordings
    )
    recordings_without_labels = [
        item["recording_path"] for item in recordings
        if item["events_present"] and not item["events"]["supervised_label_ready"]
    ]
    recordings_without_timed_labels = [
        item["recording_path"] for item in recordings
        if item["events_present"] and not item["events"]["supervised_timing_ready"]
    ]
    if recordings_without_labels:
        issues.append("EVENTS_HAVE_NO_SELECTED_SUPERVISED_LABEL_VALUES")
    missing_label_column_records = [
        item["recording_path"] for item in recordings
        if item["events_present"] and item["events"]["missing_selected_label_columns"]
    ]
    if missing_label_column_records:
        issues.append("SELECTED_EVENT_LABEL_COLUMN_MISSING")
    if recordings_without_timed_labels:
        issues.append("LABELLED_EVENTS_HAVE_UNKNOWN_ONSET")
    missing_channels = any(not item["channels_present"] for item in recordings)
    missing_marker_files = [
        item["recording_path"] for item in recordings
        if item["recording_path"].endswith(".vhdr")
        and not item["brainvision_marker_file_present"]
    ]
    empty_marker_files = [
        item["recording_path"] for item in recordings
        if item["brainvision_marker_file_present"]
        and item["brainvision_markers"]["marker_entry_count"] == 0
    ]
    invalid_channels = any(
        item["channels_present"] and bool(item["channels"]["issues"])
        for item in recordings
    )
    missing_sampling_frequency = any(
        item["sampling_frequency_hz"] is None for item in recordings
    )
    blocked = (
        not recordings
        or not license_declared
        or invalid_events
        or invalid_channels
        or channel_count_invalid
        or missing_sampling_frequency
        or (require_events and missing_events)
        or (require_channels and missing_channels)
        or (require_markers and (bool(missing_marker_files) or bool(empty_marker_files)))
        or (require_supervised_labels and bool(recordings_without_labels))
        or (require_timed_labels and bool(recordings_without_timed_labels))
    )
    return {
        "schema": "oranthra.nira-bids-audit.v1",
        "dataset_root": str(root),
        "dataset_description": description,
        "license_file_present": has_license_file,
        "license_declared": license_declared,
        "license_metadata": license_metadata,
        "recording_count": len(recordings),
        "recordings": recordings,
        "issues": issues,
        "events_required": require_events,
        "channels_required": require_channels,
        "markers_required": require_markers,
        "recordings_missing_brainvision_markers": missing_marker_files,
        "recordings_with_empty_brainvision_markers": empty_marker_files,
        "supervised_labels_required": require_supervised_labels,
        "timed_labels_required": require_timed_labels,
        "selected_label_columns": list(normalized_label_columns),
        "recordings_missing_selected_label_columns": missing_label_column_records,
        "recordings_without_supervised_labels": recordings_without_labels,
        "recordings_without_timed_labels": recordings_without_timed_labels,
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
            "BIDS event-table validity is not proof of supervised label readiness.",
            "Negative event onsets are valid BIDS values; labelled rows with n/a onset cannot be sample-aligned without another timing source.",
            "Event labels were not compared with hardware trigger traces.",
            "A declared license is not proof that every intended use is permitted.",
            "Signal units, reference, preprocessing lineage and participant consent require separate review.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset_root", type=Path)
    parser.add_argument("--require-events", action="store_true")
    parser.add_argument("--require-channels", action="store_true")
    parser.add_argument("--require-markers", action="store_true")
    parser.add_argument("--require-supervised-labels", action="store_true")
    parser.add_argument("--require-timed-labels", action="store_true")
    parser.add_argument(
        "--label-column",
        action="append",
        default=[],
        help="Explicit supervised annotation column (repeat for multiple label fields)",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = audit_bids_root(
        args.dataset_root,
        require_events=args.require_events,
        require_channels=args.require_channels,
        require_markers=args.require_markers,
        require_supervised_labels=args.require_supervised_labels,
        require_timed_labels=args.require_timed_labels,
        label_columns=args.label_column,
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
