"""Reproducible trainer for the ORANTHRA IIPE event-sequence baseline.

The input NPZ contains adapter features and protocol labels, not raw biosignals.
The split manifest is audited before any training. No permission or licence is
inferred by this script; a reviewed source manifest is mandatory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import time

import numpy as np
import torch

from training.iipe.model import IIPEConfig, IIPEStreamModel, compute_iipe_loss
from training.iipe.split_audit import audit_sequence_records, read_tsv


ARRAY_KEYS = (
    "sequence_id", "participant_id", "session_id", "task_id", "candidate_id",
    "stimulus_id", "candidate_ids", "event_ids",
    "features", "feature_mask", "source_ids", "event_type_ids", "role_ids",
    "quality", "time_features", "valid_mask",
    "intent_labels", "target_labels", "state_labels", "abstain_labels",
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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
    if len(value) < 7:
        raise RuntimeError("source commit unavailable; run from a Git checkout or set GIT_COMMIT")
    return value


def load_archive(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        missing = sorted(set(ARRAY_KEYS) - set(archive.files))
        if missing:
            raise ValueError("NPZ is missing arrays: " + ", ".join(missing))
        data = {key: np.array(archive[key], copy=True) for key in ARRAY_KEYS}

    sequence_count = len(data["sequence_id"])
    if sequence_count < 3:
        raise ValueError("at least three sequences are required")
    for key in ("participant_id", "session_id", "task_id", "candidate_id", "stimulus_id"):
        if data[key].shape != (sequence_count,):
            raise ValueError(f"{key} must have shape [N]")
    candidate_values = [str(value) for value in data["candidate_id"].tolist()]
    if any(not value.strip() for value in candidate_values):
        raise ValueError("candidate_id entries must be non-empty")
    if len(set(candidate_values)) != sequence_count:
        raise ValueError("candidate IDs must be unique across training sequences")
    features = data["features"]
    if features.ndim != 3 or features.shape[0] != sequence_count or features.shape[1] < 1:
        raise ValueError("features must have shape [N,T,F] with T >= 1")
    batch, steps = features.shape[:2]
    for key in ("source_ids", "event_type_ids", "role_ids", "valid_mask",
                "intent_labels", "target_labels", "state_labels", "abstain_labels"):
        if data[key].shape != (batch, steps):
            raise ValueError(f"{key} must have shape [N,T]")
    if data["quality"].ndim != 3 or data["quality"].shape[:2] != (batch, steps):
        raise ValueError("quality must have shape [N,T,Q]")
    if data["time_features"].ndim != 3 or data["time_features"].shape[:2] != (batch, steps):
        raise ValueError("time_features must have shape [N,T,K]")
    if data["candidate_ids"].shape != (batch, steps):
        raise ValueError("candidate_ids must have shape [N,T]")
    if data["event_ids"].shape != (batch, steps):
        raise ValueError("event_ids must have shape [N,T]")
    if data["candidate_id"].dtype.kind not in {"U", "S"} or data["candidate_ids"].dtype.kind not in {"U", "S"} or data["event_ids"].dtype.kind not in {"U", "S"}:
        raise ValueError("candidate_id, candidate_ids and event_ids must be string arrays")
    event_present = data["event_ids"] != ""
    candidate_grid = np.repeat(data["candidate_id"][:, None], steps, axis=1)
    if np.any(data["candidate_ids"][event_present] != candidate_grid[event_present]):
        raise ValueError("one IIPE sequence cannot contain multiple candidate IDs")
    if np.any(data["candidate_ids"][~event_present] != ""):
        raise ValueError("padded event slots must have empty candidate IDs")
    if len(set(map(str, data["sequence_id"].tolist()))) != sequence_count:
        raise ValueError("sequence_id values must be unique")
    if data["valid_mask"].dtype != np.bool_:
        raise ValueError("valid_mask must be a boolean array")
    if data["feature_mask"].shape != features.shape or data["feature_mask"].dtype != np.bool_:
        raise ValueError("feature_mask must be boolean [N,T,F] and match features")
    if np.any(data["valid_mask"] & ~data["feature_mask"].any(axis=-1)):
        raise ValueError("valid event cannot have every feature dimension masked")
    if np.any(data["features"][~data["feature_mask"]] != 0):
        raise ValueError("masked feature dimensions must be zero-filled by the sequence packer")
    for key in ("features", "quality", "time_features"):
        if not np.issubdtype(data[key].dtype, np.number) or not np.isfinite(data[key]).all():
            raise ValueError(f"{key} must be finite numeric data")
    for key in ("source_ids", "event_type_ids", "role_ids",
                "intent_labels", "target_labels", "state_labels", "abstain_labels"):
        if not np.issubdtype(data[key].dtype, np.integer):
            raise ValueError(f"{key} must be an integer array")
    for name in ("intent_labels", "target_labels", "state_labels"):
        if np.any(data[name] < -1):
            raise ValueError(f"{name} may use only -1 as the unannotated sentinel")
    abstain = data["abstain_labels"]
    if np.any((abstain < -1) | (abstain > 1)):
        raise ValueError("abstain_labels values must be -1, 0 or 1")
    return data


def validate_split_manifest(
    data: dict[str, np.ndarray],
    manifest_path: Path,
    *,
    mode: str,
    stimulus_disjoint: bool,
) -> dict[str, object]:
    records = read_tsv(manifest_path)
    required_manifest_fields = {"candidate_id", "stimulus_id"}
    if not records or not required_manifest_fields.issubset(records[0]):
        raise ValueError("split TSV must include candidate_id and stimulus_id columns")
    report = audit_sequence_records(
        records,
        mode=mode,
        stimulus_disjoint=stimulus_disjoint,
    )
    metadata = {
        str(data["sequence_id"][i]): {
            "participant_id": str(data["participant_id"][i]),
            "session_id": str(data["session_id"][i]),
            "task_id": str(data["task_id"][i]),
            "candidate_id": str(data["candidate_id"][i]),
            "stimulus_id": str(data["stimulus_id"][i]),
        }
        for i in range(len(data["sequence_id"]))
    }
    if len(records) != len(metadata):
        raise ValueError("split manifest row count does not match NPZ sequence count")
    for record in records:
        sequence_id = str(record["sequence_id"])
        if sequence_id not in metadata:
            raise ValueError(f"split manifest contains unknown sequence: {sequence_id}")
        expected = metadata[sequence_id]
        for field in ("participant_id", "session_id", "task_id", "candidate_id", "stimulus_id"):
            actual = str(record.get(field, ""))
            if actual != expected[field]:
                raise ValueError(f"split manifest {field} mismatch for {sequence_id}")
    split_by_sequence = {
        str(record["sequence_id"]): str(record["split"])
        for record in records
    }
    if set(split_by_sequence) != set(metadata):
        raise ValueError("split manifest sequence IDs do not exactly match the NPZ archive")
    report["split_manifest_sha256"] = sha256_file(manifest_path)
    return report


def tensor_batch(data: dict[str, np.ndarray], indices: np.ndarray, device: torch.device):
    def tensor(name: str, dtype=None):
        array = np.ascontiguousarray(data[name][indices])
        result = torch.from_numpy(array)
        if dtype is not None:
            result = result.to(dtype=dtype)
        return result.to(device)

    inputs = {
        "features": tensor("features", torch.float32),
        "feature_mask": tensor("feature_mask", torch.bool),
        "source_ids": tensor("source_ids", torch.long),
        "event_type_ids": tensor("event_type_ids", torch.long),
        "role_ids": tensor("role_ids", torch.long),
        "quality": tensor("quality", torch.float32),
        "time_features": tensor("time_features", torch.float32),
        "valid_mask": tensor("valid_mask", torch.bool),
    }
    labels = {
        "intent": tensor("intent_labels", torch.long),
        "target": tensor("target_labels", torch.long),
        "state": tensor("state_labels", torch.long),
        "abstain": tensor("abstain_labels", torch.long),
    }
    return inputs, labels


def classification_metrics(
    y_true: list[int],
    y_pred: list[int],
    class_count: int,
) -> dict[str, object]:
    """Fixed-vocabulary confusion and class metrics.

    Macro metrics average over classes with non-zero support in y_true.
    The per-class table and confusion matrix retain the complete vocabulary.
    """
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred lengths differ")
    if isinstance(class_count, bool) or not isinstance(class_count, int) or class_count < 2:
        raise ValueError("class_count must be at least two")
    matrix = np.zeros((class_count, class_count), dtype=np.int64)
    for truth, guess in zip(y_true, y_pred):
        if not 0 <= int(truth) < class_count or not 0 <= int(guess) < class_count:
            raise ValueError("classification label outside fixed vocabulary")
        matrix[int(truth), int(guess)] += 1

    support_classes = np.flatnonzero(matrix.sum(axis=1) > 0)
    per_class = []
    precisions, recalls, f1_values = [], [], []
    for class_id in range(class_count):
        tp = int(matrix[class_id, class_id])
        fp = int(matrix[:, class_id].sum() - tp)
        fn = int(matrix[class_id, :].sum() - tp)
        support = int(matrix[class_id, :].sum())
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / support if support else 0.0
        f1 = (
            2.0 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )
        per_class.append({
            "class_id": class_id,
            "support": support,
            "precision": precision if support or tp + fp else None,
            "recall": recall if support else None,
            "f1": f1 if support else None,
        })
        if support:
            precisions.append(precision)
            recalls.append(recall)
            f1_values.append(f1)

    total = int(matrix.sum())
    accuracy = (
        float(np.trace(matrix) / total) if total else None
    )
    return {
        "label_count": total,
        "accuracy": accuracy,
        "macro_precision_supported_classes": (
            float(np.mean(precisions)) if precisions else None
        ),
        "macro_recall_supported_classes": (
            float(np.mean(recalls)) if recalls else None
        ),
        "macro_f1_supported_classes": (
            float(np.mean(f1_values)) if f1_values else None
        ),
        "supported_class_ids": [int(value) for value in support_classes.tolist()],
        "confusion_matrix": matrix.tolist(),
        "per_class": per_class,
    }


def evaluate(
    model: IIPEStreamModel,
    data: dict[str, np.ndarray],
    indices: np.ndarray,
    *,
    device: torch.device,
    batch_size: int,
) -> dict[str, object]:
    model.eval()
    task_keys = ("intent", "target", "state", "abstain")
    loss_sums = {key: 0.0 for key in task_keys}
    loss_counts = {key: 0 for key in task_keys}
    y_true = {key: [] for key in task_keys}
    y_pred = {key: [] for key in task_keys}
    class_counts = {
        "intent": model.config.intent_count,
        "target": model.config.target_count,
        "state": model.config.state_count,
        "abstain": 2,
    }

    with torch.inference_mode():
        for start in range(0, len(indices), batch_size):
            selected = indices[start:start + batch_size]
            inputs, labels = tensor_batch(data, selected, device)
            output = model(**inputs)
            losses = compute_iipe_loss(output, labels)

            categorical = (
                ("intent", output.intent_logits, labels["intent"]),
                ("target", output.target_logits, labels["target"]),
                ("state", output.state_logits, labels["state"]),
            )
            for key, logits, target in categorical:
                active = output.valid_mask & (target >= 0)
                count = int(active.sum().item())
                if count:
                    loss_sums[key] += float(losses[key].detach().cpu()) * count
                    loss_counts[key] += count
                    y_true[key].extend(target[active].detach().cpu().long().tolist())
                    y_pred[key].extend(
                        logits.argmax(-1)[active].detach().cpu().long().tolist()
                    )

            active_abstain = output.valid_mask & (labels["abstain"] >= 0)
            abstain_count = int(active_abstain.sum().item())
            if abstain_count:
                loss_sums["abstain"] += (
                    float(losses["abstain"].detach().cpu()) * abstain_count
                )
                loss_counts["abstain"] += abstain_count
                y_true["abstain"].extend(
                    labels["abstain"][active_abstain].detach().cpu().long().tolist()
                )
                y_pred["abstain"].extend(
                    (output.abstain_logits[active_abstain] >= 0)
                    .detach().cpu().long().tolist()
                )

    loss_means = {
        key: (
            loss_sums[key] / loss_counts[key]
            if loss_counts[key] else None
        )
        for key in task_keys
    }
    total_loss = (
        loss_means["intent"]
        + 0.5 * (loss_means["target"] or 0.0)
        + 0.5 * (loss_means["state"] or 0.0)
        + 0.5 * (loss_means["abstain"] or 0.0)
        if loss_means["intent"] is not None else None
    )

    report: dict[str, object] = {
        "loss_total": total_loss,
        "loss_intent": loss_means["intent"],
        "loss_target": loss_means["target"],
        "loss_state": loss_means["state"],
        "loss_abstain": loss_means["abstain"],
        "metric_policy": (
            "Macro metrics average classes with non-zero ground-truth support; "
            "confusion matrices and per-class records retain the full fixed vocabulary."
        ),
    }
    for key in task_keys:
        metrics = classification_metrics(
            y_true[key], y_pred[key], class_counts[key]
        )
        for metric_name, value in metrics.items():
            report[f"{key}_{metric_name}"] = value
    return report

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
    supervised_intent = data["valid_mask"] & (data["intent_labels"] >= 0)
    if not np.any(supervised_intent):
        raise ValueError("training archive has no annotated intent labels")
    split_report = validate_split_manifest(
        data, args.splits, mode=args.split_mode,
        stimulus_disjoint=args.stimulus_disjoint,
    )
    records = read_tsv(args.splits)
    split_ids = {
        split: [str(row["sequence_id"]) for row in records if str(row["split"]).lower() == split]
        for split in ("train", "validation", "test")
    }
    index_by_id = {str(value): i for i, value in enumerate(data["sequence_id"])}
    split_indices = {
        split: np.asarray([index_by_id[value] for value in ids], dtype=np.int64)
        for split, ids in split_ids.items()
    }
    if any(len(values) == 0 for values in split_indices.values()):
        raise ValueError("train, validation and test must all contain sequences")
    for split, indices in split_indices.items():
        labelled = data["valid_mask"][indices] & (data["intent_labels"][indices] >= 0)
        if not np.any(labelled):
            raise ValueError(f"{split} split has no annotated intent labels")

    config_data = json.loads(args.config.read_text(encoding="utf-8"))
    if not isinstance(config_data, dict):
        raise ValueError("model config must be a JSON object")
    vocabularies = config_data.pop("vocabularies", {})
    config = IIPEConfig(**config_data)
    expected_vocab_sizes = {
        "source": config.source_count,
        "event_type": config.event_type_count,
        "evidence_role": config.role_count,
        "intent": config.intent_count,
        "target": config.target_count,
        "interaction_state": config.state_count,
    }
    if not isinstance(vocabularies, dict):
        raise ValueError("vocabularies must be an object")
    for name, expected_size in expected_vocab_sizes.items():
        values = vocabularies.get(name)
        if not isinstance(values, list) or len(values) != expected_size:
            raise ValueError(f"vocabularies.{name} must contain exactly {expected_size} entries")
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise ValueError(f"vocabularies.{name} entries must be non-empty strings")
        if len(set(values)) != len(values):
            raise ValueError(f"vocabularies.{name} entries must be unique")
    if vocabularies["intent"][0] != "NO_INTENT" or vocabularies["target"][0] != "NO_TARGET":
        raise ValueError("intent/target class zero must be NO_INTENT/NO_TARGET")
    if vocabularies["source"][0] != "UNKNOWN":
        raise ValueError("source vocabulary class zero must be UNKNOWN")
    if config.feature_dim != data["features"].shape[-1]:
        raise ValueError("model feature_dim does not match NPZ feature dimension")
    if config.quality_dim != data["quality"].shape[-1]:
        raise ValueError("model quality_dim does not match NPZ quality dimension")
    if config.time_dim != data["time_features"].shape[-1]:
        raise ValueError("model time_dim does not match NPZ time feature dimension")
    label_limits = {
        "intent_labels": config.intent_count,
        "target_labels": config.target_count,
        "state_labels": config.state_count,
    }
    for name, limit in label_limits.items():
        if np.any(data[name] >= limit):
            raise ValueError(f"{name} contains a class outside the configured vocabulary")

    source_manifest = json.loads(args.dataset_manifest.read_text(encoding="utf-8"))
    preprocessing_manifest_hash = source_manifest.get("preprocessing_manifest_sha256")
    if args.preprocessing_manifest is not None:
        preprocessing_record = json.loads(
            args.preprocessing_manifest.read_text(encoding="utf-8")
        )
        if not isinstance(preprocessing_record, dict):
            raise ValueError("preprocessing manifest must contain a JSON object")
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
    if source_manifest.get("schema_version") != "oranthra.dataset-source-permission.v1":
        raise ValueError("dataset manifest has unsupported schema_version")
    required_source = ("dataset_id", "version", "license_ref", "permission_ref", "reviewer_ref", "reviewed_at")
    missing = [key for key in required_source if not source_manifest.get(key)]
    if missing:
        raise ValueError("dataset manifest missing: " + ", ".join(missing))
    if source_manifest.get("permission_status") != "reviewed_for_training":
        raise PermissionError("dataset manifest permission_status must be reviewed_for_training")
    purposes = source_manifest.get("permitted_purposes", [])
    if not isinstance(purposes, list) or any(not isinstance(x, str) for x in purposes):
        raise ValueError("permitted_purposes must be a string array")
    if "model_training" not in purposes:
        raise PermissionError("dataset manifest does not explicitly permit model_training")
    if args.commercial_training and (
        source_manifest.get("commercial_training_status") != "allowed"
        or "commercial_training" not in purposes
    ):
        raise PermissionError("commercial training is not explicitly permitted")

    model = IIPEStreamModel(config).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=args.learning_rate,
        weight_decay=args.weight_decay,
    )
    best_validation = float("inf")
    best_state = None
    history = []
    rng = np.random.default_rng(args.seed)

    for epoch in range(args.epochs):
        model.train()
        order = rng.permutation(split_indices["train"])
        train_loss = 0.0
        seen = 0
        for start in range(0, len(order), args.batch_size):
            selected = order[start:start + args.batch_size]
            inputs, labels = tensor_batch(data, selected, device)
            optimizer.zero_grad(set_to_none=True)
            output = model(**inputs)
            losses = compute_iipe_loss(output, labels)
            if not torch.isfinite(losses["total"]):
                raise RuntimeError("non-finite training loss")
            losses["total"].backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            train_loss += float(losses["total"].detach().cpu()) * len(selected)
            seen += len(selected)

        validation = evaluate(
            model, data, split_indices["validation"],
            device=device, batch_size=args.batch_size,
        )
        row = {
            "epoch": epoch + 1,
            "train_loss": train_loss / max(1, seen),
            "validation": validation,
        }
        history.append(row)
        if validation["loss_total"] < best_validation:
            best_validation = validation["loss_total"]
            best_state = {
                key: value.detach().cpu().clone()
                for key, value in model.state_dict().items()
            }
        if best_state is not None and len(history) > args.patience:
            recent = [x["validation"]["loss_total"] for x in history[-args.patience:]]
            if min(recent) > best_validation:
                break

    if best_state is None:
        raise RuntimeError("no valid checkpoint produced")
    model.load_state_dict(best_state)
    test_metrics = evaluate(
        model, data, split_indices["test"],
        device=device, batch_size=args.batch_size,
    )

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = output_dir / "iipe_event_sequence.pt"
    torch.save({
        "model_id": args.model_id,
        "model_version": args.model_version,
        "config": config.__dict__,
        "vocabularies": vocabularies,
        "state_dict": model.state_dict(),
        "authority": "none",
        "training_data_class": "adapter_feature_sequences",
    }, checkpoint_path)

    report = {
        "model_id": args.model_id,
        "model_version": args.model_version,
        "device": str(device),
        "python_version": platform.python_version(),
        "torch_version": torch.__version__,
        "numpy_version": np.__version__,
        "seed": args.seed,
        "config": config.__dict__,
        "vocabularies": vocabularies,
        "split_audit": split_report,
        "split_counts": {name: len(values) for name, values in split_indices.items()},
        "train_history": history,
        "test_diagnostic_metrics": test_metrics,
        "metric_caveat": "Diagnostic accuracy/loss only; calibration, false activation/hour, risk-coverage and task-level human study remain separate gates.",
        "training_data_sha256": sha256_file(args.dataset),
        "preprocessing_manifest_sha256": preprocessing_manifest_hash,
        "raw_participant_recordings_included": False,
    }
    report_path = output_dir / "metrics_report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")

    model_source = Path(__file__).resolve().parents[2] / "src" / "oranthra" / "iipe" / "model.py"
    model_import_shim = Path(__file__).with_name("model.py")
    packer_source = Path(__file__).with_name("pack_sequences.py")
    split_source = Path(__file__).with_name("split_audit.py")
    code_digest = sha256_bytes(
        Path(__file__).read_bytes()
        + model_source.read_bytes()
        + model_import_shim.read_bytes()
        + packer_source.read_bytes()
        + split_source.read_bytes()
    )
    config_digest = sha256_bytes(args.config.read_bytes())
    split_digest = sha256_file(args.splits)
    report_digest = sha256_file(report_path)
    weights_digest = sha256_file(checkpoint_path)
    dataset_manifest_digest = sha256_file(args.dataset_manifest)
    now = time.time_ns()
    run_manifest = {
        "run_id": f"iipe-{now}-{args.seed}",
        "model_id": args.model_id,
        "model_version": args.model_version,
        "model_role": "iipe",
        "source_commit": source_commit(),
        "architecture_config_sha256": config_digest,
        "training_code_sha256": code_digest,
        "dataset_sources": [{
            "dataset_id": source_manifest["dataset_id"],
            "version": source_manifest["version"],
            "license_ref": source_manifest["license_ref"],
            "permission_ref": source_manifest["permission_ref"],
            "manifest_sha256": dataset_manifest_digest,
        }],
        "split_manifest_sha256": split_digest,
        "seed": args.seed,
        "environment_ref": (
            f"python={platform.python_version()};torch={torch.__version__};"
            f"numpy={np.__version__};device={device}"
        ),
        "metrics_report_sha256": report_digest,
        "weights_sha256": weights_digest,
        "training_data_sha256": sha256_file(args.dataset),
        "preprocessing_manifest_sha256": preprocessing_manifest_hash,
        "permission_refs": [source_manifest["permission_ref"]],
        "status": "completed",
        "created_at_ns": now,
        "completed_at_ns": time.time_ns(),
    }
    run_manifest_path = output_dir / "model_training_run_manifest.json"
    run_manifest_path.write_text(
        json.dumps(run_manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return {
        "checkpoint": str(checkpoint_path),
        "checkpoint_sha256": weights_digest,
        "report": str(report_path),
        "run_manifest": str(run_manifest_path),
        "test_diagnostic_metrics": test_metrics,
        "split_audit": split_report,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--splits", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--dataset-manifest", type=Path, required=True)
    parser.add_argument("--preprocessing-manifest", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/iipe"))
    parser.add_argument("--split-mode", choices=("participant_disjoint", "session_forward"), default="participant_disjoint")
    parser.add_argument("--stimulus-disjoint", action="store_true")
    parser.add_argument("--commercial-training", action="store_true",
                        help="Require explicit commercial-training permission in the source manifest")
    parser.add_argument("--model-id", default="oranthra.iipe.event_sequence")
    parser.add_argument("--model-version", default="0.1.0")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--patience", type=int, default=6)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=41)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    args = parser.parse_args()
    if min(args.epochs, args.batch_size, args.patience) < 1:
        raise ValueError("epochs, batch_size and patience must be positive")
    result = run(args)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
