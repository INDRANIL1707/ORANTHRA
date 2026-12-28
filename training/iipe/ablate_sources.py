"""Create paired non-neural IIPE data by removing declared sensor sources.

The output keeps the exact sequence/candidate/participant/session/split identities
and model architecture. Event-time features are recomputed over the remaining
events. By default, require at least one non-neural event in every sequence;
otherwise a paired baseline cannot be compared on the same candidate set.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from training.iipe.split_audit import audit_sequence_records, read_tsv


SEQUENCE_FIELDS = (
    "sequence_id", "participant_id", "session_id", "task_id",
    "candidate_id", "stimulus_id",
)
STEP_FIELDS = (
    "features", "feature_mask", "event_ids", "candidate_ids",
    "clock_domains", "clock_epochs", "calibration_refs",
    "provenance_refs", "feature_schema_ids", "annotation_refs",
    "privacy_classes", "event_time_ns", "timestamp_uncertainty_ns",
    "valid_until_ns", "source_ids", "event_type_ids", "role_ids",
    "quality", "time_features", "valid_mask", "intent_labels",
    "target_labels", "state_labels", "abstain_labels",
)
STRING_FIELDS = {
    "event_ids", "candidate_ids", "clock_domains", "clock_epochs",
    "calibration_refs", "provenance_refs", "feature_schema_ids",
    "annotation_refs", "privacy_classes",
}
LABEL_FIELDS = {
    "intent_labels", "target_labels", "state_labels", "abstain_labels",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_npz(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        missing = sorted(set(SEQUENCE_FIELDS + STEP_FIELDS) - set(archive.files))
        if missing:
            raise ValueError("input NPZ is missing arrays: " + ", ".join(missing))
        data = {key: np.array(archive[key], copy=True) for key in archive.files}

    count = len(data["sequence_id"])
    if count < 1:
        raise ValueError("input NPZ has no sequences")
    for field in SEQUENCE_FIELDS:
        if data[field].shape != (count,):
            raise ValueError(f"{field} must have shape [N]")
    for field in STEP_FIELDS:
        if data[field].ndim < 2 or data[field].shape[0] != count:
            raise ValueError(f"{field} must have leading shape [N,T,...]")
    steps = data["event_ids"].shape[1]
    for field in STEP_FIELDS:
        if data[field].shape[:2] != (count, steps):
            raise ValueError(f"{field} must have common [N,T] dimensions")
    if data["event_ids"].dtype.kind not in {"U", "S"}:
        raise ValueError("event_ids must be a Unicode/string array")
    if data["candidate_ids"].dtype.kind not in {"U", "S"}:
        raise ValueError("candidate_ids must be a Unicode/string array")
    if data["valid_mask"].dtype != np.bool_:
        raise ValueError("valid_mask must be boolean")
    if data["features"].ndim != 3 or data["feature_mask"].shape != data["features"].shape:
        raise ValueError("features and feature_mask must be [N,T,F]")
    if data["feature_mask"].dtype != np.bool_:
        raise ValueError("feature_mask must be boolean")
    if data["time_features"].ndim != 3 or data["time_features"].shape[-1] != 3:
        raise ValueError("time_features must be [N,T,3]")
    if data["quality"].ndim != 3 or data["quality"].shape[-1] != 5:
        raise ValueError("quality must be [N,T,5]")
    if not np.issubdtype(data["source_ids"].dtype, np.integer):
        raise ValueError("source_ids must be integer indices")
    if not np.issubdtype(data["event_time_ns"].dtype, np.integer):
        raise ValueError("event_time_ns must be integer nanoseconds")
    if not np.issubdtype(data["timestamp_uncertainty_ns"].dtype, np.integer):
        raise ValueError("timestamp_uncertainty_ns must be integer nanoseconds")
    if not np.isfinite(data["features"]).all() or not np.isfinite(data["quality"]).all():
        raise ValueError("feature and quality arrays must be finite")
    if not np.issubdtype(data["event_time_ns"].dtype, np.integer):
        raise ValueError("event_time_ns must be an integer array")
    if not np.issubdtype(data["timestamp_uncertainty_ns"].dtype, np.integer):
        raise ValueError("timestamp_uncertainty_ns must be an integer array")
    return data


def _empty_array_like(
    source: np.ndarray,
    field: str,
    count: int,
    steps: int,
) -> np.ndarray:
    shape = (count, steps, *source.shape[2:])
    if source.dtype.kind in {"U", "S"}:
        return np.full(shape, "", dtype=source.dtype)
    if source.dtype == np.bool_:
        return np.zeros(shape, dtype=source.dtype)
    if source.dtype.kind in {"i", "u"}:
        fill = -1 if field in LABEL_FIELDS or field == "valid_until_ns" else 0
        return np.full(shape, fill, dtype=source.dtype)
    return np.zeros(shape, dtype=source.dtype)


def create_non_neural_pack(
    data: dict[str, np.ndarray],
    source_vocabulary: list[str],
    *,
    drop_sources: tuple[str, ...],
) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    if not drop_sources or len(set(drop_sources)) != len(drop_sources):
        raise ValueError("drop_sources must be non-empty and unique")
    if any(not isinstance(name, str) or not name.strip() for name in drop_sources):
        raise ValueError("drop_sources must contain non-empty source names")
    if not source_vocabulary or source_vocabulary[0] != "UNKNOWN":
        raise ValueError("source vocabulary class zero must be UNKNOWN")
    source_index = {name: index for index, name in enumerate(source_vocabulary)}
    unknown = [name for name in drop_sources if name not in source_index]
    if unknown:
        raise ValueError("drop_sources absent from source vocabulary: " + ", ".join(unknown))

    source_ids = data["source_ids"]
    if np.any(source_ids < 0) or np.any(source_ids >= len(source_vocabulary)):
        raise ValueError("source_ids contain values outside the frozen source vocabulary")
    event_ids = data["event_ids"]
    event_present = event_ids != ""
    if np.any((~event_present) & data["valid_mask"]):
        raise ValueError("padded slot cannot be marked valid")
    candidate_ids = data["candidate_ids"]
    sequence_candidates = data["candidate_id"].astype(str)
    if len(set(sequence_candidates.tolist())) != len(sequence_candidates):
        raise ValueError("candidate IDs must be unique across input sequences")
    if np.any(candidate_ids[event_present] != np.repeat(
        sequence_candidates[:, None], event_ids.shape[1], axis=1
    )[event_present]):
        raise ValueError("input NPZ violates one-candidate-per-sequence invariant")
    if np.any(candidate_ids[~event_present] != ""):
        raise ValueError("padded event slots must have empty candidate IDs")

    drop_indices = {source_index[name] for name in drop_sources}
    observed_drop_counts = {name: 0 for name in drop_sources}
    kept_indices: list[np.ndarray] = []
    for sequence_index in range(len(data["sequence_id"])):
        actual = np.flatnonzero(event_present[sequence_index])
        keep = np.asarray(
            [index for index in actual if int(source_ids[sequence_index, index]) not in drop_indices],
            dtype=np.int64,
        )
        for event_index in actual:
            source_name = source_vocabulary[int(source_ids[sequence_index, event_index])]
            if source_name in observed_drop_counts:
                observed_drop_counts[source_name] += 1
        if len(keep) == 0:
            raise ValueError(
                "non-neural baseline would remove every event from sequence "
                + str(data["sequence_id"][sequence_index])
            )
        kept_indices.append(keep)

    if sum(observed_drop_counts.values()) == 0:
        raise ValueError("none of the declared NIRA source types occur in the input pack")

    maximum = max(len(indices) for indices in kept_indices)
    result = {
        field: np.array(data[field], copy=True)
        for field in SEQUENCE_FIELDS
    }
    for field in STEP_FIELDS:
        result[field] = _empty_array_like(
            data[field], field, len(kept_indices), maximum
        )

    for sequence_index, indices in enumerate(kept_indices):
        length = len(indices)
        for field in STEP_FIELDS:
            result[field][sequence_index, :length] = data[field][sequence_index, indices]

        event_times = result["event_time_ns"][sequence_index, :length]
        uncertainties = result["timestamp_uncertainty_ns"][sequence_index, :length]
        if np.any(np.diff(event_times) < 0):
            raise ValueError("retained events are not causally ordered")
        if np.any(uncertainties < 0):
            raise ValueError("timestamp uncertainty cannot be negative")
        first_time = int(event_times[0])
        previous_time = first_time
        for position in range(length):
            current_time = int(event_times[position])
            delta_s = (current_time - previous_time) / 1_000_000_000.0
            elapsed_s = (current_time - first_time) / 1_000_000_000.0
            uncertainty_s = int(uncertainties[position]) / 1_000_000_000.0
            result["time_features"][sequence_index, position] = [
                math.log1p(delta_s),
                math.log1p(uncertainty_s),
                math.log1p(elapsed_s),
            ]
            previous_time = current_time

    dropped_count = sum(observed_drop_counts.values())
    kept_count = sum(len(indices) for indices in kept_indices)
    labelled_intent_counts = [
        int(np.sum(
            (result["intent_labels"][sequence_index, :len(indices)] >= 0)
            & result["valid_mask"][sequence_index, :len(indices)]
        ))
        for sequence_index, indices in enumerate(kept_indices)
    ]
    sequences_without_usable_intent_labels = sum(
        count == 0 for count in labelled_intent_counts
    )
    report = {
        "schema": "oranthra.iipe-non-neural-ablation.v1",
        "baseline_id": "oranthra.iipe.non_neural_multimodal",
        "removed_sources": list(drop_sources),
        "dropped_event_counts": observed_drop_counts,
        "dropped_event_count": dropped_count,
        "retained_event_count": kept_count,
        "sequence_count": len(kept_indices),
        "usable_intent_label_count": sum(labelled_intent_counts),
        "sequences_without_usable_intent_labels": sequences_without_usable_intent_labels,
        "sequence_ids_sha256": hashlib.sha256(
            "\n".join(map(str, result["sequence_id"])).encode("utf-8")
        ).hexdigest(),
        "candidate_ids_sha256": hashlib.sha256(
            "\n".join(map(str, result["candidate_id"])).encode("utf-8")
        ).hexdigest(),
        "same_sequence_and_candidate_set": True,
        "event_time_features_recomputed": True,
        "raw_sensor_samples_included": False,
    }
    return result, report



def audit_paired_split_manifest(
    data: dict[str, np.ndarray],
    split_path: Path,
    *,
    mode: str = "participant_disjoint",
    stimulus_disjoint: bool = False,
) -> dict[str, Any]:
    records = read_tsv(split_path)
    required = {
        "sequence_id", "split", "participant_id", "session_id",
        "task_id", "candidate_id", "stimulus_id",
    }
    if not records or not required.issubset(records[0]):
        raise ValueError("split manifest must include sequence, candidate and grouping fields")
    audit = audit_sequence_records(
        records,
        mode=mode,
        stimulus_disjoint=stimulus_disjoint,
    )
    index_by_id = {
        str(value): index for index, value in enumerate(data["sequence_id"])
    }
    if len(records) != len(index_by_id):
        raise ValueError("paired ablation sequence count differs from split manifest")
    split_counts = {name: 0 for name in ("train", "validation", "test")}
    label_counts = {name: 0 for name in split_counts}
    zero_label_sequences = {name: 0 for name in split_counts}
    metadata_fields = (
        "participant_id", "session_id", "task_id", "candidate_id", "stimulus_id"
    )
    for record in records:
        sequence_id = str(record["sequence_id"])
        if sequence_id not in index_by_id:
            raise ValueError(f"split manifest contains unknown sequence {sequence_id}")
        index = index_by_id[sequence_id]
        for field in metadata_fields:
            if str(record[field]) != str(data[field][index]):
                raise ValueError(f"paired split {field} mismatch for {sequence_id}")
        split = str(record["split"]).lower()
        if split not in split_counts:
            raise ValueError(f"unsupported split {split!r}")
        split_counts[split] += 1
        active_labels = (
            data["valid_mask"][index]
            & (data["intent_labels"][index] >= 0)
            & (data["event_ids"][index] != "")
        )
        count = int(np.sum(active_labels))
        label_counts[split] += count
        if count == 0:
            zero_label_sequences[split] += 1
    if any(value == 0 for value in split_counts.values()):
        raise ValueError("paired split manifest must include train, validation and test")
    if any(label_counts[name] == 0 for name in split_counts):
        raise ValueError("non-neural ablation has no usable intent labels in one or more splits")
    return {
        "split_audit": audit,
        "split_counts": split_counts,
        "usable_intent_label_count_by_split": label_counts,
        "sequences_without_usable_intent_labels_by_split": zero_label_sequences,
        "split_manifest_sha256": sha256_file(split_path),
    }

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--drop-source", action="append", required=True)
    parser.add_argument("--splits", type=Path, required=True)
    parser.add_argument(
        "--split-mode",
        choices=("participant_disjoint", "session_forward"),
        default="participant_disjoint",
    )
    parser.add_argument("--stimulus-disjoint", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    source_vocabulary = config.get("vocabularies", {}).get("source")
    if not isinstance(source_vocabulary, list):
        raise ValueError("config vocabularies.source must be a frozen string list")
    data = load_npz(args.dataset)
    result, report = create_non_neural_pack(
        data,
        source_vocabulary,
        drop_sources=tuple(args.drop_source),
    )
    paired_audit = audit_paired_split_manifest(
        result,
        args.splits,
        mode=args.split_mode,
        stimulus_disjoint=args.stimulus_disjoint,
    )
    report.update(paired_audit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.output, **result)
    report["input_data_sha256"] = sha256_file(args.dataset)
    report["preprocessing_code_sha256"] = hashlib.sha256(
        Path(__file__).read_bytes()
        + Path(__file__).with_name("split_audit.py").read_bytes()
    ).hexdigest()
    report["config_sha256"] = sha256_file(args.config)
    report["output_data_sha256"] = sha256_file(args.output)
    report["split_manifest_sha256_required"] = True
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
