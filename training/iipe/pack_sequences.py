"""Pack ORANTHRA IIPE annotated event JSONL into a causal NPZ sequence set.

The input is adapter-level feature data, not raw biosignal acquisition. Every
sequence is split before windowing; this packer never creates random windows.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from training.iipe.split_audit import audit_sequence_records, read_tsv


VOCAB_KEYS = {
    "source": "source_id",
    "event_type": "event_type",
    "evidence_role": "evidence_role",
    "intent": "intent_class",
    "target": "target_class",
    "interaction_state": "interaction_state",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSON at line {line_number}: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"line {line_number}: event must be a JSON object")
            rows.append(row)
    if not rows:
        raise ValueError("event JSONL is empty")
    return rows


def _vocabularies(config: dict[str, Any]) -> dict[str, dict[str, int]]:
    raw = config.get("vocabularies")
    if not isinstance(raw, dict):
        raise ValueError("config must contain a vocabularies object")
    result = {}
    for key in VOCAB_KEYS:
        values = raw.get(key)
        if not isinstance(values, list) or not values:
            raise ValueError(f"vocabularies.{key} must be a non-empty list")
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise ValueError(f"vocabularies.{key} must contain non-empty strings")
        if len(set(values)) != len(values):
            raise ValueError(f"vocabularies.{key} contains duplicates")
        result[key] = {value: index for index, value in enumerate(values)}
    if raw["intent"][0] != "NO_INTENT":
        raise ValueError("intent vocabulary index zero must be NO_INTENT")
    if raw["target"][0] != "NO_TARGET":
        raise ValueError("target vocabulary index zero must be NO_TARGET")
    if raw["source"][0] != "UNKNOWN":
        raise ValueError("source vocabulary index zero must be UNKNOWN")
    return result


def _label(value: object, vocab: dict[str, int], field: str) -> int:
    if value is None:
        return -1
    if not isinstance(value, str) or value not in vocab:
        raise ValueError(f"{field} label {value!r} is absent from the frozen vocabulary")
    return vocab[value]


def pack_sequences(
    events: list[dict[str, Any]],
    split_records: list[dict[str, str]],
    config: dict[str, Any],
    *,
    split_mode: str,
    stimulus_disjoint: bool,
) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    vocab = _vocabularies(config)
    feature_dim = config.get("feature_dim")
    quality_dim = config.get("quality_dim", 5)
    time_dim = config.get("time_dim", 3)
    if isinstance(feature_dim, bool) or not isinstance(feature_dim, int) or feature_dim < 1:
        raise ValueError("config.feature_dim must be a positive integer")
    if quality_dim != 5 or time_dim != 3:
        raise ValueError("v0.1 packer requires quality_dim=5 and time_dim=3")

    required = (
        "schema_version", "event_id", "sequence_id", "participant_id", "session_id",
        "task_id", "candidate_id", "sequence_index", "source_id", "event_type",
        "evidence_role", "event_time_ns", "clock_domain", "clock_epoch",
        "timestamp_uncertainty_ns", "feature_schema_id", "features", "feature_mask",
        "quality", "calibration_ref", "provenance_ref", "privacy_class", "labels",
    )
    grouped: dict[str, list[dict[str, Any]]] = {}
    metadata: dict[str, dict[str, str]] = {}
    candidate_sequence_owner: dict[str, str] = {}
    seen_events: set[str] = set()

    for row_number, event in enumerate(events, start=1):
        missing = [key for key in required if key not in event]
        if missing:
            raise ValueError(f"event row {row_number}: missing {', '.join(missing)}")
        event_schema_version = event["schema_version"]
        if event_schema_version not in {
            "oranthra.iipe-training-event.v1",
            "oranthra.iipe-training-event.v2",
        }:
            raise ValueError(f"event row {row_number}: unsupported schema_version")
        if not isinstance(event["privacy_class"], str) or event["privacy_class"] not in {"personal", "sensitive", "biometric"}:
            raise ValueError(f"event row {row_number}: unsupported privacy_class")
        for field in ("clock_domain", "clock_epoch", "feature_schema_id", "calibration_ref", "provenance_ref"):
            if not isinstance(event[field], str) or not event[field].strip():
                raise ValueError(f"event row {row_number}: {field} must be non-empty")
        for field in ("event_id", "sequence_id", "participant_id", "session_id", "task_id",
                      "candidate_id", "source_id", "event_type", "evidence_role"):
            if not isinstance(event[field], str) or not event[field].strip():
                raise ValueError(f"event row {row_number}: {field} must be a non-empty string")
        event_id = event["event_id"].strip()
        sequence_id = event["sequence_id"].strip()
        if event_id in seen_events:
            raise ValueError(f"duplicate event_id: {event_id}")
        seen_events.add(event_id)

        stimulus_value = event.get("stimulus_id")
        if stimulus_value is not None and not isinstance(stimulus_value, str):
            raise ValueError(f"event row {row_number}: stimulus_id must be a string or null")
        current_meta = {
            "participant_id": event["participant_id"].strip(),
            "session_id": event["session_id"].strip(),
            "task_id": event["task_id"].strip(),
            "candidate_id": event["candidate_id"].strip(),
            "stimulus_id": "" if stimulus_value is None else stimulus_value.strip(),
        }
        if any(not value for key, value in current_meta.items() if key != "stimulus_id"):
            raise ValueError(f"event row {row_number}: participant/session/task IDs must be non-empty")
        if sequence_id in metadata and metadata[sequence_id] != current_meta:
            raise ValueError(f"sequence metadata changes within {sequence_id}")
        candidate_owner = candidate_sequence_owner.get(current_meta["candidate_id"])
        if candidate_owner is not None and candidate_owner != sequence_id:
            raise ValueError(
                f"candidate_id {current_meta['candidate_id']!r} appears in multiple sequences"
            )
        candidate_sequence_owner[current_meta["candidate_id"]] = sequence_id
        metadata[sequence_id] = current_meta

        numeric_time_fields = ("sequence_index", "event_time_ns", "timestamp_uncertainty_ns")
        if any(
            isinstance(event[key], bool) or not isinstance(event[key], int)
            for key in numeric_time_fields
        ):
            raise ValueError(f"event row {row_number}: index/time fields must be integers")
        sequence_index = event["sequence_index"]
        event_time_ns = event["event_time_ns"]
        uncertainty_ns = event["timestamp_uncertainty_ns"]
        if min(sequence_index, event_time_ns, uncertainty_ns) < 0:
            raise ValueError(f"event row {row_number}: index/time fields must be non-negative")
        valid_until = event.get("valid_until_ns")
        if valid_until is not None and (
            isinstance(valid_until, bool) or not isinstance(valid_until, int) or valid_until < 0
        ):
            raise ValueError(f"event row {row_number}: valid_until_ns must be a non-negative integer or null")

        features = event["features"]
        feature_mask = event["feature_mask"]
        if not isinstance(features, list) or len(features) != feature_dim:
            raise ValueError(f"event row {row_number}: features must have length {feature_dim}")
        if not isinstance(feature_mask, list) or len(feature_mask) != feature_dim:
            raise ValueError(f"event row {row_number}: feature_mask must have length {feature_dim}")
        if any(not isinstance(flag, bool) for flag in feature_mask):
            raise ValueError(f"event row {row_number}: feature_mask must be boolean")
        numeric = []
        for index, value in enumerate(features):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                raise ValueError(f"event row {row_number}: feature {index} must be finite numeric")
            numeric.append(float(value) if feature_mask[index] else 0.0)

        quality = event["quality"]
        if not isinstance(quality, dict):
            raise ValueError(f"event row {row_number}: quality must be an object")
        if event_schema_version == "oranthra.iipe-training-event.v1":
            quality_schema_id = event.get(
                "quality_schema_id", "oranthra.quality.generic.v1"
            )
            quality_feature_names = tuple(event.get(
                "quality_feature_names",
                ("valid_fraction", "artifact_fraction", "snr_normalized", "freshness"),
            ))
            quality_values = [
                quality.get(name) for name in quality_feature_names
            ]
        else:
            quality_schema_id = event.get("quality_schema_id")
            quality_feature_names = tuple(event.get("quality_feature_names", ()))
            quality_features = quality.get("features")
            if not isinstance(quality_features, dict):
                raise ValueError(
                    f"event row {row_number}: v2 quality.features must be an object"
                )
            quality_values = [
                quality_features.get(name) for name in quality_feature_names
            ]
        if (
            not isinstance(quality_schema_id, str)
            or not quality_schema_id.strip()
            or len(quality_feature_names) != 4
            or any(not isinstance(name, str) or not name.strip() for name in quality_feature_names)
            or len(set(quality_feature_names)) != 4
        ):
            raise ValueError(
                f"event row {row_number}: quality schema must name four unique ordered features"
            )
        if any(
            isinstance(value, bool) or not isinstance(value, (int, float))
            for value in quality_values
        ):
            raise ValueError(f"event row {row_number}: normalized quality values must be numeric")
        quality_vector = [
            *(float(value) for value in quality_values),
            uncertainty_ns / 1_000_000_000.0,
        ]
        if any(not math.isfinite(value) or value < 0 for value in quality_vector):
            raise ValueError(f"event row {row_number}: quality features must be finite and non-negative")
        if any(value > 1 for value in quality_vector[:4]):
            raise ValueError(f"event row {row_number}: normalized quality fields must not exceed one")
        quality_state = quality.get("state", "unknown")
        if not isinstance(quality_state, str) or quality_state not in {"valid", "degraded", "invalid", "unknown"}:
            raise ValueError(f"event row {row_number}: unknown quality state")

        labels = event["labels"]
        if not isinstance(labels, dict):
            raise ValueError(f"event row {row_number}: labels must be an object")
        label_fields = ("intent_class", "target_class", "interaction_state", "abstain", "annotation_ref")
        if any(field not in labels for field in label_fields):
            raise ValueError(f"event row {row_number}: labels must include all declared fields")
        has_label = any(labels.get(field) is not None for field in label_fields[:-1])
        annotation_ref = labels.get("annotation_ref")
        if annotation_ref is not None and (
            not isinstance(annotation_ref, str) or not annotation_ref.strip()
        ):
            raise ValueError(f"event row {row_number}: annotation_ref must be non-empty string or null")
        if has_label and not annotation_ref:
            raise ValueError(f"event row {row_number}: labelled events require annotation_ref")
        if valid_until is not None and valid_until <= event_time_ns + uncertainty_ns:
            raise ValueError(f"event row {row_number}: valid_until_ns must exceed the event-time uncertainty interval")
        abstain = labels.get("abstain")
        if abstain is None:
            abstain_value = -1
        elif isinstance(abstain, bool):
            abstain_value = int(abstain)
        else:
            raise ValueError(f"event row {row_number}: abstain label must be boolean or null")

        source_label = event["source_id"]
        prior_quality_schema = quality_schema_by_source.get(source_label)
        quality_schema_record = {
            "schema_id": quality_schema_id,
            "feature_names": list(quality_feature_names),
        }
        if prior_quality_schema is not None and prior_quality_schema != quality_schema_record:
            raise ValueError(
                f"source {source_label!r} mixes quality schemas "
                f"{prior_quality_schema!r} and {quality_schema_record!r}"
            )
        quality_schema_by_source[source_label] = quality_schema_record

        event["_packed"] = {
            "sequence_index": sequence_index,
            "event_time_ns": event_time_ns,
            "timestamp_uncertainty_ns": uncertainty_ns,
            "event_id": event_id,
            "candidate_id": event["candidate_id"],
            "clock_domain": event["clock_domain"],
            "clock_epoch": event["clock_epoch"],
            "calibration_ref": event["calibration_ref"],
            "provenance_ref": event["provenance_ref"],
            "feature_schema_id": event["feature_schema_id"],
            "quality_schema_id": quality_schema_id,
            "annotation_ref": labels["annotation_ref"] or "",
            "privacy_class": event["privacy_class"],
            "valid_until_ns": (
                -1 if event.get("valid_until_ns") is None else event["valid_until_ns"]
            ),
            "source_id": _label(event["source_id"], vocab["source"], "source"),
            "event_type_id": _label(event["event_type"], vocab["event_type"], "event_type"),
            "role_id": _label(event["evidence_role"], vocab["evidence_role"], "evidence_role"),
            "features": numeric,
            "quality": quality_vector,
            "valid": bool(any(feature_mask) and quality_state != "invalid"),
            "intent": _label(labels.get("intent_class"), vocab["intent"], "intent"),
            "target": _label(labels.get("target_class"), vocab["target"], "target"),
            "state": _label(labels.get("interaction_state"), vocab["interaction_state"], "interaction_state"),
            "abstain": abstain_value,
        }
        grouped.setdefault(sequence_id, []).append(event)

    split_map = {str(record["sequence_id"]): str(record["split"]).lower() for record in split_records}
    if len(split_map) != len(split_records):
        raise ValueError("split manifest sequence IDs must be unique")
    if set(split_map) != set(grouped):
        raise ValueError("split manifest sequence IDs must exactly match event sequences")

    split_record_by_id = {record["sequence_id"]: record for record in split_records}
    for sequence_id, meta in metadata.items():
        row = split_record_by_id[sequence_id]
        for field in ("participant_id", "session_id", "task_id", "candidate_id", "stimulus_id"):
            expected = meta[field]
            actual = "" if row.get(field) is None else str(row.get(field, "")).strip()
            if actual != expected:
                raise ValueError(f"split manifest {field} mismatch for {sequence_id}")

    audit_records = []
    for record in split_records:
        audit_records.append(record)
    split_audit = audit_sequence_records(
        audit_records,
        mode=split_mode,
        stimulus_disjoint=stimulus_disjoint,
    )

    ordered: dict[str, list[dict[str, Any]]] = {}
    schema_by_source: dict[str, str] = {}
    quality_schema_by_source: dict[str, dict[str, Any]] = {}
    maximum = 0
    sequence_gap_count = 0
    for sequence_id, rows in grouped.items():
        rows.sort(key=lambda row: row["_packed"]["sequence_index"])
        for row in rows:
            source_name = str(row["source_id"])
            schema_name = row["_packed"]["feature_schema_id"]
            previous_schema = schema_by_source.get(source_name)
            if previous_schema is not None and previous_schema != schema_name:
                raise ValueError(
                    f"source {source_name!r} mixes feature schemas {previous_schema!r} and {schema_name!r}"
                )
            schema_by_source[source_name] = schema_name
        indices = [row["_packed"]["sequence_index"] for row in rows]
        times = [row["_packed"]["event_time_ns"] for row in rows]
        if len(indices) != len(set(indices)):
            raise ValueError(f"duplicate sequence_index in {sequence_id}")
        if indices != sorted(indices) or times != sorted(times):
            raise ValueError(f"non-causal event ordering in {sequence_id}")
        sequence_gap_count += sum(
            max(0, right - left - 1) for left, right in zip(indices, indices[1:])
        )
        ordered[sequence_id] = rows
        maximum = max(maximum, len(rows))

    sequence_ids = sorted(ordered)
    count = len(sequence_ids)
    features_out = np.zeros((count, maximum, feature_dim), dtype=np.float32)
    feature_mask_out = np.zeros((count, maximum, feature_dim), dtype=np.bool_)
    source_out = np.zeros((count, maximum), dtype=np.int64)
    event_out = np.zeros((count, maximum), dtype=np.int64)
    role_out = np.zeros((count, maximum), dtype=np.int64)
    quality_out = np.zeros((count, maximum, quality_dim), dtype=np.float32)
    time_out = np.zeros((count, maximum, time_dim), dtype=np.float32)
    valid_out = np.zeros((count, maximum), dtype=np.bool_)
    intent_out = np.full((count, maximum), -1, dtype=np.int64)
    target_out = np.full((count, maximum), -1, dtype=np.int64)
    state_out = np.full((count, maximum), -1, dtype=np.int64)
    abstain_out = np.full((count, maximum), -1, dtype=np.int64)
    string_fields = (
        "event_id", "candidate_id", "clock_domain", "clock_epoch", "calibration_ref",
        "provenance_ref", "feature_schema_id", "quality_schema_id",
        "annotation_ref", "privacy_class",
    )
    string_arrays = {}
    for field in string_fields:
        width = max(1, max(len(str(row["_packed"][field])) for rows in ordered.values() for row in rows))
        string_arrays[field] = np.full((count, maximum), "", dtype=f"<U{width}")
    event_time_out = np.zeros((count, maximum), dtype=np.int64)
    uncertainty_out = np.zeros((count, maximum), dtype=np.int64)
    valid_until_out = np.full((count, maximum), -1, dtype=np.int64)

    for sequence_number, sequence_id in enumerate(sequence_ids):
        rows = ordered[sequence_id]
        first_time = rows[0]["_packed"]["event_time_ns"]
        previous_time = first_time
        for time_index, row in enumerate(rows):
            packed = row["_packed"]
            delta_s = (packed["event_time_ns"] - previous_time) / 1_000_000_000.0
            elapsed_s = (packed["event_time_ns"] - first_time) / 1_000_000_000.0
            uncertainty_s = row["timestamp_uncertainty_ns"] / 1_000_000_000.0
            features_out[sequence_number, time_index] = packed["features"]
            feature_mask_out[sequence_number, time_index] = packed["feature_mask"]
            for field in string_fields:
                string_arrays[field][sequence_number, time_index] = packed[field]
            event_time_out[sequence_number, time_index] = packed["event_time_ns"]
            uncertainty_out[sequence_number, time_index] = packed["timestamp_uncertainty_ns"]
            valid_until_out[sequence_number, time_index] = packed["valid_until_ns"]
            source_out[sequence_number, time_index] = packed["source_id"]
            event_out[sequence_number, time_index] = packed["event_type_id"]
            role_out[sequence_number, time_index] = packed["role_id"]
            quality_out[sequence_number, time_index] = packed["quality"]
            time_out[sequence_number, time_index] = [
                math.log1p(delta_s),
                math.log1p(uncertainty_s),
                math.log1p(elapsed_s),
            ]
            valid_out[sequence_number, time_index] = packed["valid"]
            intent_out[sequence_number, time_index] = packed["intent"]
            target_out[sequence_number, time_index] = packed["target"]
            state_out[sequence_number, time_index] = packed["state"]
            abstain_out[sequence_number, time_index] = packed["abstain"]
            previous_time = packed["event_time_ns"]

    arrays = {
        "sequence_id": np.asarray(sequence_ids, dtype=np.str_),
        "participant_id": np.asarray([metadata[x]["participant_id"] for x in sequence_ids], dtype=np.str_),
        "session_id": np.asarray([metadata[x]["session_id"] for x in sequence_ids], dtype=np.str_),
        "task_id": np.asarray([metadata[x]["task_id"] for x in sequence_ids], dtype=np.str_),
        "candidate_id": np.asarray([metadata[x]["candidate_id"] for x in sequence_ids], dtype=np.str_),
        "stimulus_id": np.asarray([metadata[x]["stimulus_id"] for x in sequence_ids], dtype=np.str_),
        "features": features_out,
        "feature_mask": feature_mask_out,
        "event_time_ns": event_time_out,
        "timestamp_uncertainty_ns": uncertainty_out,
        "valid_until_ns": valid_until_out,
        **{
            "event_ids": string_arrays["event_id"],
            "candidate_ids": string_arrays["candidate_id"],
            "clock_domains": string_arrays["clock_domain"],
            "clock_epochs": string_arrays["clock_epoch"],
            "calibration_refs": string_arrays["calibration_ref"],
            "provenance_refs": string_arrays["provenance_ref"],
            "feature_schema_ids": string_arrays["feature_schema_id"],
            "quality_schema_ids": string_arrays["quality_schema_id"],
            "annotation_refs": string_arrays["annotation_ref"],
            "privacy_classes": string_arrays["privacy_class"],
        },
        "source_ids": source_out,
        "event_type_ids": event_out,
        "role_ids": role_out,
        "quality": quality_out,
        "time_features": time_out,
        "valid_mask": valid_out,
        "intent_labels": intent_out,
        "target_labels": target_out,
        "state_labels": state_out,
        "abstain_labels": abstain_out,
    }
    report = {
        "schema": "oranthra.iipe-sequence-pack.v1",
        "evidence_class": "ADAPTER_FEATURE_DATA",
        "sequence_count": count,
        "event_count": len(events),
        "max_events_per_sequence": maximum,
        "sequence_gap_count": sequence_gap_count,
        "feature_dim": feature_dim,
        "quality_dim": quality_dim,
        "time_dim": time_dim,
        "sequence_ids_sha256": hashlib.sha256("\n".join(sequence_ids).encode()).hexdigest(),
        "split_audit": split_audit,
        "split_counts": {
            split: sum(split_map[x] == split for x in sequence_ids)
            for split in ("train", "validation", "test")
        },
        "time_features": [
            "log1p(delta_seconds)",
            "log1p(timestamp_uncertainty_seconds)",
            "log1p(sequence_elapsed_seconds)",
        ],
        "feature_schema_by_source": schema_by_source,
        "quality_schema_by_source": quality_schema_by_source,
        "provenance_arrays": [
            "event_id", "candidate_id", "clock_domain", "clock_epoch", "calibration_ref",
            "provenance_refs", "feature_schema_ids", "quality_schema_ids",
            "annotation_refs", "privacy_classes", "event_time_ns", "timestamp_uncertainty_ns",
            "valid_until_ns",
        ],
        "raw_sensor_samples_included": False,
    }
    return arrays, report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=Path, required=True, help="JSONL event feature records")
    parser.add_argument("--splits", type=Path, required=True, help="TSV with one row per sequence")
    parser.add_argument("--config", type=Path, required=True, help="Frozen feature/vocabulary JSON")
    parser.add_argument("--output", type=Path, required=True, help="Output NPZ path in secure local storage")
    parser.add_argument("--report", type=Path, required=True, help="Output pack audit JSON")
    parser.add_argument("--split-mode", choices=("participant_disjoint", "session_forward"), default="participant_disjoint")
    parser.add_argument("--stimulus-disjoint", action="store_true")
    args = parser.parse_args()

    events = _read_jsonl(args.events)
    splits = read_tsv(args.splits)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    arrays, report = pack_sequences(
        events, splits, config,
        split_mode=args.split_mode,
        stimulus_disjoint=args.stimulus_disjoint,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.output, **arrays)
    report["output_sha256"] = _sha256(args.output)
    report["preprocessing_code_sha256"] = hashlib.sha256(
        Path(__file__).read_bytes()
        + Path(__file__).with_name("split_audit.py").read_bytes()
    ).hexdigest()
    report["events_sha256"] = _sha256(args.events)
    report["split_manifest_sha256"] = _sha256(args.splits)
    report["config_sha256"] = _sha256(args.config)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
