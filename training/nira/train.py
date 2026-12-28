"""Reproducible training entry point for one NIRA modality/task.

Input NPZ contains provenance-bearing preprocessed windows. EEG and sEMG are
trained independently; this code does not mix modalities or infer permission.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import subprocess
import time

import numpy as np
import torch

from oranthra.nira.model import NIRAConfig, NIRAWindowModel, compute_nira_loss
from training.iipe.split_audit import audit_sequence_records, read_tsv


ARRAY_KEYS = (
    "window_id", "participant_id", "session_id", "task_id", "stimulus_id",
    "recording_ref", "window_start_sample", "window_end_sample",
    "signal", "channel_mask", "sample_mask", "quality",
    "class_labels", "abstain_labels",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def source_commit() -> str:
    try:
        value = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if len(value) >= 7:
            return value
    except Exception:
        pass
    value = os.environ.get("GIT_COMMIT", "").strip()
    if len(value) >= 7:
        return value
    raise RuntimeError("source commit unavailable; run from a Git checkout or set GIT_COMMIT")


def load_archive(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        missing = sorted(set(ARRAY_KEYS) - set(archive.files))
        if missing:
            raise ValueError("NPZ is missing arrays: " + ", ".join(missing))
        data = {key: np.array(archive[key], copy=True) for key in ARRAY_KEYS}

    count = len(data["window_id"])
    if count < 3:
        raise ValueError("at least three windows are required")
    for key in ("participant_id", "session_id", "task_id", "stimulus_id", "recording_ref"):
        if data[key].shape != (count,):
            raise ValueError(f"{key} must have shape [N]")
    if len(set(map(str, data["window_id"].tolist()))) != count:
        raise ValueError("window_id values must be unique")

    signal = data["signal"]
    if signal.ndim != 3 or signal.shape[0] != count:
        raise ValueError("signal must have shape [N,C,T]")
    _, channels, samples = signal.shape
    if data["channel_mask"].shape != (count, channels) or data["channel_mask"].dtype != np.bool_:
        raise ValueError("channel_mask must be bool [N,C]")
    if data["sample_mask"].shape != (count, samples) or data["sample_mask"].dtype != np.bool_:
        raise ValueError("sample_mask must be bool [N,T]")
    if data["quality"].ndim != 2 or data["quality"].shape[0] != count:
        raise ValueError("quality must have shape [N,Q]")
    for key in ("class_labels", "abstain_labels", "window_start_sample", "window_end_sample"):
        if data[key].shape != (count,):
            raise ValueError(f"{key} must have shape [N]")
    if not np.issubdtype(signal.dtype, np.number) or not np.isfinite(signal).all():
        raise ValueError("signal must be finite numeric data")
    if not np.issubdtype(data["quality"].dtype, np.number) or not np.isfinite(data["quality"]).all():
        raise ValueError("quality must be finite numeric data")
    for key in ("class_labels", "abstain_labels", "window_start_sample", "window_end_sample"):
        if not np.issubdtype(data[key].dtype, np.integer):
            raise ValueError(f"{key} must be an integer array")
    if np.any(data["class_labels"] < -1):
        raise ValueError("class_labels may use only -1 as unannotated sentinel")
    if np.any((data["abstain_labels"] < -1) | (data["abstain_labels"] > 1)):
        raise ValueError("abstain_labels values must be -1, 0 or 1")
    if np.any(data["window_start_sample"] < 0) or np.any(data["window_end_sample"] <= data["window_start_sample"]):
        raise ValueError("window sample intervals must be positive and ordered")
    return data


def validate_splits(
    data: dict[str, np.ndarray],
    split_path: Path,
    *,
    mode: str,
    stimulus_disjoint: bool,
) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    records = read_tsv(split_path)
    if not records or "stimulus_id" not in records[0]:
        raise ValueError("split TSV must include stimulus_id; use an empty value when not applicable")
    audit = audit_sequence_records(
        records, mode=mode, stimulus_disjoint=stimulus_disjoint
    )
    metadata = {
        str(data["window_id"][i]): {
            "participant_id": str(data["participant_id"][i]),
            "session_id": str(data["session_id"][i]),
            "task_id": str(data["task_id"][i]),
            "stimulus_id": str(data["stimulus_id"][i]),
        }
        for i in range(len(data["window_id"]))
    }
    if len(records) != len(metadata):
        raise ValueError("split manifest row count does not match NPZ windows")
    split_names = ("train", "validation", "test")
    split_map = {}
    for row in records:
        window_id = str(row["sequence_id"])
        if window_id not in metadata:
            raise ValueError(f"split manifest contains unknown window: {window_id}")
        for field in ("participant_id", "session_id", "task_id", "stimulus_id"):
            if str(row.get(field, "")) != metadata[window_id][field]:
                raise ValueError(f"split manifest {field} mismatch for {window_id}")
        split = str(row["split"]).lower()
        if split not in split_names:
            raise ValueError(f"unsupported split {split!r}")
        split_map[window_id] = split
    if set(split_map) != set(metadata):
        raise ValueError("split manifest window IDs do not exactly match NPZ")
    indices = {
        split: np.asarray(
            [i for i, value in enumerate(data["window_id"]) if split_map[str(value)] == split],
            dtype=np.int64,
        )
        for split in split_names
    }
    if any(len(index) == 0 for index in indices.values()):
        raise ValueError("train, validation and test must all contain windows")
    valid_window = data["channel_mask"].any(axis=1) & data["sample_mask"].any(axis=1)
    for split, index in indices.items():
        labelled_valid = valid_window[index] & (data["class_labels"][index] >= 0)
        if not np.any(labelled_valid):
            raise ValueError(f"{split} split has no valid labelled task windows")
    audit["split_manifest_sha256"] = sha256_file(split_path)
    return indices, audit



def validate_interaction_evidence_eligibility(
    data: dict[str, np.ndarray],
    indices: dict[str, np.ndarray],
    model_config: NIRAConfig,
    preprocessing_record: dict[str, object],
) -> dict[str, object]:
    """Require timed null exposure and both reject/non-reject supervision.

    A config flag alone cannot promote a task classifier into an interaction
    evidence source. The preprocessing report must explicitly bind reviewed
    task semantics, real NO_CONTROL exposure, and both abstention outcomes.
    """
    if model_config.interaction_evidence_eligible is not True:
        return {
            "eligible": False,
            "reason": "model is configured as task-only / shadow-only",
        }
    if 0 not in model_config.observed_class_ids:
        raise ValueError("interaction evidence requires observed NO_CONTROL class index 0")

    gate = preprocessing_record.get("interaction_evidence_gate")
    if not isinstance(gate, dict):
        raise ValueError("interaction evidence requires a reviewed preprocessing gate")
    if gate.get("review_status") != "reviewed_for_interaction_evidence":
        raise ValueError("interaction evidence annotations have not been reviewed")
    if not isinstance(gate.get("source_protocol_ref"), str) or not gate["source_protocol_ref"].strip():
        raise ValueError("interaction evidence gate must identify its source task protocol")

    no_control_samples = gate.get("no_control_sample_count")
    exposure_s = gate.get("no_control_exposure_s")
    if (
        isinstance(no_control_samples, bool)
        or not isinstance(no_control_samples, int)
        or no_control_samples < 1
    ):
        raise ValueError("interaction evidence requires measured NO_CONTROL samples")
    if (
        isinstance(exposure_s, bool)
        or not isinstance(exposure_s, (int, float))
        or not math.isfinite(float(exposure_s))
        or float(exposure_s) <= 0
    ):
        raise ValueError("interaction evidence requires timed NO_CONTROL exposure in seconds")
    abstain_counts = gate.get("abstention_label_counts")
    if not isinstance(abstain_counts, dict):
        raise ValueError("interaction evidence gate must include abstention label counts")
    for label in ("0", "1"):
        count = abstain_counts.get(label)
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise ValueError(
                "interaction evidence requires both abstain=0 and abstain=1 labelled examples"
            )

    observed_class_ids = set(model_config.observed_class_ids)
    if "recording_ref" not in data or "window_start_sample" not in data or "window_end_sample" not in data:
        raise ValueError(
            "interaction eligibility requires recording references and sample-accurate window intervals"
        )
    recording_refs = np.asarray(data["recording_ref"]).astype(str)
    starts = np.asarray(data["window_start_sample"], dtype=np.int64)
    ends = np.asarray(data["window_end_sample"], dtype=np.int64)
    all_indices = np.concatenate(
        [np.asarray(indices[name], dtype=np.int64) for name in ("train", "validation", "test")]
    )
    valid_all = (
        data["channel_mask"][all_indices].any(axis=1)
        & data["sample_mask"][all_indices].any(axis=1)
    )
    class_all = data["class_labels"][all_indices]
    abstain_all = data["abstain_labels"][all_indices]

    intervals_by_recording: dict[str, list[tuple[int, int]]] = {}
    for index, valid_window, class_label in zip(all_indices, valid_all, class_all):
        if valid_window and int(class_label) == 0:
            start = int(starts[index])
            end = int(ends[index])
            if start < 0 or end <= start:
                raise ValueError("NO_CONTROL window has invalid sample interval")
            intervals_by_recording.setdefault(recording_refs[index], []).append((start, end))

    no_control_union_samples = 0
    for recording_ref, intervals in intervals_by_recording.items():
        intervals.sort()
        current_start, current_end = intervals[0]
        for start, end in intervals[1:]:
            if start <= current_end:
                current_end = max(current_end, end)
            else:
                no_control_union_samples += current_end - current_start
                current_start, current_end = start, end
        no_control_union_samples += current_end - current_start

    if no_control_union_samples != no_control_samples:
        raise ValueError(
            "preprocessing manifest NO_CONTROL sample count does not match "
            "the union of class-0 sample intervals in the training archive"
        )
    derived_exposure_s = no_control_union_samples / float(model_config.sampling_rate_hz)
    if not math.isclose(
        derived_exposure_s, float(exposure_s), rel_tol=0.0, abs_tol=1e-6
    ):
        raise ValueError(
            "preprocessing manifest NO_CONTROL exposure does not match sample intervals"
        )

    actual_abstention_counts = {
        "0": int(np.sum(valid_all & (abstain_all == 0))),
        "1": int(np.sum(valid_all & (abstain_all == 1))),
    }
    if actual_abstention_counts != {
        "0": int(abstain_counts["0"]),
        "1": int(abstain_counts["1"]),
    }:
        raise ValueError(
            "preprocessing manifest abstention counts do not match training archive"
        )

    report: dict[str, object] = {
        "eligible": True,
        "no_control_sample_count": no_control_samples,
        "no_control_exposure_s": derived_exposure_s,
        "no_control_interval_recording_count": len(intervals_by_recording),
        "no_control_exposure_counting": "union-of-sample-intervals-by-recording",
        "abstention_label_counts": {
            "0": int(abstain_counts["0"]),
            "1": int(abstain_counts["1"]),
        },
        "source_protocol_ref": gate["source_protocol_ref"],
        "split_support": {},
    }
    for split in ("train", "validation", "test"):
        selected = indices[split]
        valid = (
            data["channel_mask"][selected].any(axis=1)
            & data["sample_mask"][selected].any(axis=1)
        )
        class_labels = data["class_labels"][selected]
        abstain_labels = data["abstain_labels"][selected]
        if not np.any(valid & (class_labels == 0)):
            raise ValueError(
                f"{split} split has no valid NO_CONTROL examples"
            )
        valid_abstain = abstain_labels[valid & (abstain_labels >= 0)]
        if not {0, 1}.issubset(set(np.unique(valid_abstain).tolist())):
            raise ValueError(
                f"{split} split must contain both abstention outcomes"
            )
        split_classes = set(class_labels[valid & (class_labels >= 0)].tolist())
        if not split_classes.issubset(observed_class_ids):
            raise ValueError(f"{split} split contains unobserved class labels")
        report["split_support"][split] = {
            "no_control_count": int(np.sum(valid & (class_labels == 0))),
            "abstain_0_count": int(np.sum(valid & (abstain_labels == 0))),
            "abstain_1_count": int(np.sum(valid & (abstain_labels == 1))),
        }
    return report

def to_batch(data: dict[str, np.ndarray], indices: np.ndarray, device: torch.device):
    def tensor(name: str, dtype=None):
        value = torch.from_numpy(np.ascontiguousarray(data[name][indices]))
        return value.to(device=device, dtype=dtype) if dtype is not None else value.to(device)

    inputs = {
        "signal": tensor("signal", torch.float32),
        "channel_mask": tensor("channel_mask", torch.bool),
        "sample_mask": tensor("sample_mask", torch.bool),
        "quality": tensor("quality", torch.float32),
    }
    labels = {
        "class": tensor("class_labels", torch.long),
        "abstain": tensor("abstain_labels", torch.long),
    }
    return inputs, labels


def evaluate(
    model: NIRAWindowModel,
    data: dict[str, np.ndarray],
    indices: np.ndarray,
    *,
    device: torch.device,
    batch_size: int,
) -> dict[str, object]:
    model.eval()
    class_loss_sum = 0.0
    abstain_loss_sum = 0.0
    class_loss_count = 0
    abstain_loss_count = 0
    labels_all, predictions_all = [], []
    abstain_labels_all, abstain_predictions_all = [], []
    with torch.inference_mode():
        for start in range(0, len(indices), batch_size):
            batch_indices = indices[start:start + batch_size]
            inputs, labels = to_batch(data, batch_indices, device)
            output = model(**inputs)
            losses = compute_nira_loss(output, labels["class"], labels["abstain"])
            active_class = output.valid_window & (labels["class"] >= 0)
            active_abstain = output.valid_window & (labels["abstain"] >= 0)
            n_class = int(active_class.sum().item())
            n_abstain = int(active_abstain.sum().item())
            if n_class:
                class_loss_sum += float(losses["class"].detach().cpu()) * n_class
                class_loss_count += n_class
                labels_all.extend(labels["class"][active_class].cpu().tolist())
                predictions_all.extend(
                    output.class_logits.argmax(-1)[active_class].cpu().tolist()
                )
            if n_abstain:
                abstain_loss_sum += float(losses["abstain"].detach().cpu()) * n_abstain
                abstain_loss_count += n_abstain
                abstain_labels_all.extend(
                    labels["abstain"][active_abstain].cpu().tolist()
                )
                abstain_predictions_all.extend(
                    (output.abstain_logits[active_abstain] >= 0)
                    .long().cpu().tolist()
                )

    class_loss_mean = (
        class_loss_sum / class_loss_count if class_loss_count else None
    )
    abstain_loss_mean = (
        abstain_loss_sum / abstain_loss_count if abstain_loss_count else None
    )
    active_loss_components = []
    if class_loss_mean is not None:
        active_loss_components.append(class_loss_mean)
    if abstain_loss_mean is not None:
        active_loss_components.append(0.5 * abstain_loss_mean)
    total_loss = sum(active_loss_components) if active_loss_components else None

    if labels_all:
        y = np.asarray(labels_all, dtype=np.int64)
        pred = np.asarray(predictions_all, dtype=np.int64)
        class_count = model.config.class_count
        confusion = np.zeros((class_count, class_count), dtype=np.int64)
        for truth, guess in zip(y, pred):
            confusion[truth, guess] += 1
        f1_values = []
        for class_id in range(class_count):
            tp = int(confusion[class_id, class_id])
            fp = int(confusion[:, class_id].sum() - tp)
            fn = int(confusion[class_id, :].sum() - tp)
            denominator = 2 * tp + fp + fn
            if denominator > 0:
                f1_values.append(2 * tp / denominator)
        accuracy = float(np.mean(y == pred))
        macro_f1 = float(np.mean(f1_values)) if f1_values else None
    else:
        confusion = np.zeros((model.config.class_count, model.config.class_count), dtype=np.int64)
        accuracy = None
        macro_f1 = None

    abstain_accuracy = (
        float(np.mean(np.asarray(abstain_labels_all) == np.asarray(abstain_predictions_all)))
        if abstain_labels_all else None
    )
    return {
        "loss_total": total_loss,
        "loss_class": class_loss_mean,
        "loss_abstain": abstain_loss_mean,
        "class_loss_label_count": class_loss_count,
        "abstain_loss_label_count": abstain_loss_count,
        "class_label_count": len(labels_all),
        "class_accuracy": accuracy,
        "class_macro_f1": macro_f1,
        "class_confusion_matrix": confusion.tolist(),
        "abstain_label_count": len(abstain_labels_all),
        "abstain_accuracy": abstain_accuracy,
        "loss_aggregation": "per-head valid labelled-window weighted; total=class_mean+0.5*abstain_mean",
    }

def run(args) -> dict[str, object]:
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    device = torch.device(
        "cuda" if args.device == "auto" and torch.cuda.is_available()
        else "cpu" if args.device == "auto" else args.device
    )
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but unavailable")

    data = load_archive(args.dataset)
    indices, split_audit = validate_splits(
        data, args.splits, mode=args.split_mode,
        stimulus_disjoint=args.stimulus_disjoint,
    )
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    model_fields = {
        "modality", "channel_names", "sampling_rate_hz", "bandpass_hz",
        "preprocessing_ref", "class_names", "observed_class_ids",
        "interaction_evidence_eligible", "quality_dim", "quality_feature_names", "hidden_dim",
        "kernel_size", "dilations", "dropout",
    }
    model_config_data = {key: cfg[key] for key in model_fields if key in cfg}
    if "observed_class_ids" not in cfg:
        raise ValueError("NIRA config must explicitly declare observed_class_ids")
    if "interaction_evidence_eligible" not in cfg:
        raise ValueError("NIRA config must explicitly declare interaction_evidence_eligible")
    model_config = NIRAConfig(**model_config_data)
    if data["signal"].shape[1] != model_config.channel_count:
        raise ValueError("NPZ channel count does not match ordered config channel_names")
    if data["quality"].shape[1] != model_config.quality_dim:
        raise ValueError("NPZ quality dimension does not match NIRA config")
    if np.any(data["class_labels"] >= model_config.class_count):
        raise ValueError("class label outside configured NIRA vocabulary")
    observed_class_ids = np.asarray(model_config.observed_class_ids, dtype=np.int64)
    if np.any(
        (data["class_labels"] >= 0)
        & ~np.isin(data["class_labels"], observed_class_ids)
    ):
        raise ValueError("training labels include a class not declared as observed in NIRA config")
    if not np.any(data["channel_mask"].any(axis=1) & data["sample_mask"].any(axis=1) & (data["class_labels"] >= 0)):
        raise ValueError("training archive has no valid labelled NIRA windows")

    source_manifest = json.loads(args.dataset_manifest.read_text(encoding="utf-8"))
    preprocessing_manifest_hash = source_manifest.get("preprocessing_manifest_sha256")
    preprocessing_record: dict[str, object] = {}
    if args.preprocessing_manifest is not None:
        loaded_preprocessing_record = json.loads(
            args.preprocessing_manifest.read_text(encoding="utf-8")
        )
        if not isinstance(loaded_preprocessing_record, dict):
            raise ValueError("preprocessing manifest must contain a JSON object")
        preprocessing_record = loaded_preprocessing_record
        output_hash = (
            preprocessing_record.get("output_sha256")
            or preprocessing_record.get("output_data_sha256")
        )
        if output_hash != sha256_file(args.dataset):
            raise ValueError("preprocessing manifest output hash does not match training NPZ")
        manifest_split_hash = preprocessing_record.get("split_manifest_sha256")
        if manifest_split_hash != sha256_file(args.splits):
            raise ValueError("preprocessing manifest split hash does not match training split")
        preprocessing_code_hash = preprocessing_record.get("preprocessing_code_sha256")
        if (
            not isinstance(preprocessing_code_hash, str)
            or len(preprocessing_code_hash) != 64
            or any(character not in "0123456789abcdef" for character in preprocessing_code_hash)
        ):
            raise ValueError("preprocessing manifest must carry the canonical source-code SHA-256")
        manifest_config_hash = preprocessing_record.get("config_sha256")
        if manifest_config_hash is not None and manifest_config_hash != sha256_file(args.config):
            raise ValueError("preprocessing manifest config hash does not match training config")
        preprocessing_manifest_hash = sha256_file(args.preprocessing_manifest)
    interaction_evidence_audit = validate_interaction_evidence_eligibility(
        data, indices, model_config, preprocessing_record
    )
    required = ("dataset_id", "version", "license_ref", "permission_ref", "reviewer_ref", "reviewed_at")
    missing = [key for key in required if not source_manifest.get(key)]
    if source_manifest.get("schema_version") != "oranthra.dataset-source-permission.v1" or missing:
        raise ValueError("dataset permission manifest has missing or unsupported fields")
    if source_manifest.get("permission_status") != "reviewed_for_training":
        raise PermissionError("dataset permission manifest is not reviewed for model training")
    purposes = source_manifest.get("permitted_purposes", [])
    if not isinstance(purposes, list) or "model_training" not in purposes:
        raise PermissionError("dataset manifest does not explicitly permit model_training")
    if args.commercial_training and (
        source_manifest.get("commercial_training_status") != "allowed"
        or "commercial_training" not in purposes
    ):
        raise PermissionError("commercial training is not explicitly permitted")

    model = NIRAWindowModel(model_config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay)
    best_validation = float("inf")
    best_state = None
    history = []
    rng = np.random.default_rng(args.seed)

    for epoch in range(args.epochs):
        model.train()
        order = rng.permutation(indices["train"])
        train_class_loss_sum = 0.0
        train_abstain_loss_sum = 0.0
        train_class_loss_count = 0
        train_abstain_loss_count = 0
        for start in range(0, len(order), args.batch_size):
            selected = order[start:start + args.batch_size]
            inputs, labels = to_batch(data, selected, device)
            optimizer.zero_grad(set_to_none=True)
            output = model(**inputs)
            losses = compute_nira_loss(output, labels["class"], labels["abstain"])
            if not torch.isfinite(losses["total"]):
                raise RuntimeError("non-finite NIRA loss")
            losses["total"].backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            active_class_count = int(
                (output.valid_window & (labels["class"] >= 0)).sum().item()
            )
            active_abstain_count = int(
                (output.valid_window & (labels["abstain"] >= 0)).sum().item()
            )
            if active_class_count:
                train_class_loss_sum += (
                    float(losses["class"].detach().cpu()) * active_class_count
                )
                train_class_loss_count += active_class_count
            if active_abstain_count:
                train_abstain_loss_sum += (
                    float(losses["abstain"].detach().cpu()) * active_abstain_count
                )
                train_abstain_loss_count += active_abstain_count

        validation = evaluate(
            model, data, indices["validation"],
            device=device, batch_size=args.batch_size,
        )
        train_class_mean = (
            train_class_loss_sum / train_class_loss_count
            if train_class_loss_count else None
        )
        train_abstain_mean = (
            train_abstain_loss_sum / train_abstain_loss_count
            if train_abstain_loss_count else None
        )
        train_loss_components = []
        if train_class_mean is not None:
            train_loss_components.append(train_class_mean)
        if train_abstain_mean is not None:
            train_loss_components.append(0.5 * train_abstain_mean)
        train_total = (
            sum(train_loss_components) if train_loss_components else None
        )
        if train_total is None:
            raise RuntimeError("training epoch contained no valid labelled targets")
        history.append({
            "epoch": epoch + 1,
            "train_loss": train_total,
            "train_class_loss": train_class_mean,
            "train_abstain_loss": train_abstain_mean,
            "train_class_loss_label_count": train_class_loss_count,
            "train_abstain_loss_label_count": train_abstain_loss_count,
            "validation": validation,
        })
        if validation["loss_total"] is None:
            raise RuntimeError("validation split contains no valid labelled loss targets")
        if validation["loss_total"] < best_validation:
            best_validation = validation["loss_total"]
            best_state = {
                key: value.detach().cpu().clone()
                for key, value in model.state_dict().items()
            }
        if best_state is not None and len(history) > args.patience:
            recent = [entry["validation"]["loss_total"] for entry in history[-args.patience:]]
            if min(recent) > best_validation:
                break

    if best_state is None:
        raise RuntimeError("NIRA training produced no checkpoint")
    model.load_state_dict(best_state)
    test_metrics = evaluate(model, data, indices["test"], device=device, batch_size=args.batch_size)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = args.output_dir / f"nira_{model_config.modality}_window.pt"
    torch.save({
        "model_id": args.model_id,
        "model_version": args.model_version,
        "config": {
            **model_config.__dict__,
            "channel_names": list(model_config.channel_names),
            "class_names": list(model_config.class_names),
            "observed_class_ids": list(model_config.observed_class_ids),
            "interaction_evidence_eligible": model_config.interaction_evidence_eligible,
            "bandpass_hz": list(model_config.bandpass_hz),
            "dilations": list(model_config.dilations),
            "quality_feature_names": list(model_config.quality_feature_names),
        },
        "state_dict": model.state_dict(),
        "authority": "none",
        "evidence_class": "PREPROCESSED_PUBLIC_OR_CONSENTED_WINDOWS",
    }, checkpoint_path)

    report = {
        "model_id": args.model_id,
        "model_version": args.model_version,
        "modality": model_config.modality,
        "sampling_rate_hz": model_config.sampling_rate_hz,
        "bandpass_hz": list(model_config.bandpass_hz),
        "preprocessing_ref": model_config.preprocessing_ref,
        "device": str(device),
        "python_version": platform.python_version(),
        "torch_version": torch.__version__,
        "numpy_version": np.__version__,
        "seed": args.seed,
        "channel_names": list(model_config.channel_names),
        "class_names": list(model_config.class_names),
        "observed_class_ids": list(model_config.observed_class_ids),
        "unobserved_class_names": [
            model_config.class_names[index]
            for index in range(model_config.class_count)
            if index not in model_config.observed_class_ids
        ],
        "interaction_evidence_eligible": model_config.interaction_evidence_eligible,
        "interaction_evidence_audit": interaction_evidence_audit,
        "quality_feature_names": list(model_config.quality_feature_names),
        "split_audit": split_audit,
        "split_counts": {key: int(len(value)) for key, value in indices.items()},
        "history": history,
        "test_diagnostic_metrics": test_metrics,
        "training_data_sha256": sha256_file(args.dataset),
        "metric_caveat": "Window accuracy and macro-F1 are diagnostics only; event-level FAR/hour, calibration, cross-session study and online latency are separate gates.",
        "raw_participant_recordings_included": False,
    }
    report_path = args.output_dir / "metrics_report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")

    model_source = Path(__file__).resolve().parents[2] / "src" / "oranthra" / "nira" / "model.py"
    model_import_shim = Path(__file__).with_name("model.py")
    bids_audit_source = Path(__file__).with_name("bids_audit.py")
    split_audit_source = Path(__file__).resolve().parents[1] / "iipe" / "split_audit.py"
    code_hash = hashlib.sha256(
        Path(__file__).read_bytes()
        + model_source.read_bytes()
        + model_import_shim.read_bytes()
        + bids_audit_source.read_bytes()
        + split_audit_source.read_bytes()
    ).hexdigest()
    config_hash = hashlib.sha256(args.config.read_bytes()).hexdigest()
    dataset_manifest_hash = sha256_file(args.dataset_manifest)
    split_hash = sha256_file(args.splits)
    report_hash = sha256_file(report_path)
    weights_hash = sha256_file(checkpoint_path)
    now = time.time_ns()
    run_manifest = {
        "run_id": f"nira-{model_config.modality}-{now}-{args.seed}",
        "model_id": args.model_id,
        "model_version": args.model_version,
        "model_role": "nira",
        "source_commit": source_commit(),
        "architecture_config_sha256": config_hash,
        "training_code_sha256": code_hash,
        "dataset_sources": [{
            "dataset_id": source_manifest["dataset_id"],
            "version": source_manifest["version"],
            "license_ref": source_manifest["license_ref"],
            "permission_ref": source_manifest["permission_ref"],
            "manifest_sha256": dataset_manifest_hash,
        }],
        "split_manifest_sha256": split_hash,
        "seed": args.seed,
        "environment_ref": f"python={platform.python_version()};torch={torch.__version__};numpy={np.__version__};device={device}",
        "metrics_report_sha256": report_hash,
        "weights_sha256": weights_hash,
        "training_data_sha256": sha256_file(args.dataset),
        "preprocessing_manifest_sha256": preprocessing_manifest_hash,
        "interaction_evidence_audit": interaction_evidence_audit,
        "interaction_evidence_eligible": model_config.interaction_evidence_eligible,
        "permission_refs": [source_manifest["permission_ref"]],
        "status": "completed",
        "created_at_ns": now,
        "completed_at_ns": time.time_ns(),
    }
    run_manifest_path = args.output_dir / "model_training_run_manifest.json"
    run_manifest_path.write_text(json.dumps(run_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {
        "checkpoint": str(checkpoint_path),
        "checkpoint_sha256": weights_hash,
        "metrics_report": str(report_path),
        "run_manifest": str(run_manifest_path),
        "test_diagnostic_metrics": test_metrics,
        "split_audit": split_audit,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--splits", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--dataset-manifest", type=Path, required=True)
    parser.add_argument("--preprocessing-manifest", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/nira"))
    parser.add_argument("--split-mode", choices=("participant_disjoint", "session_forward"), default="participant_disjoint")
    parser.add_argument("--stimulus-disjoint", action="store_true")
    parser.add_argument("--model-id", default="oranthra.nira.window_encoder")
    parser.add_argument("--model-version", default="0.1.0")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--patience", type=int, default=6)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=59)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--commercial-training", action="store_true")
    args = parser.parse_args()
    if min(args.epochs, args.batch_size, args.patience) < 1:
        raise ValueError("epochs, batch_size and patience must be positive")
    print(json.dumps(run(args), indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
