"""Audit and compare paired IIPE runs with and without neural evidence.

The comparator refuses to calculate deltas unless dataset permissions, exact
split manifest, architecture, vocabularies, training code, seed, environment,
sequence counts and labelled test-event counts match. It reports diagnostic
differences only; it does not estimate statistical significance.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping


def _load_json(path: Path, role: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read {role} JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{role} must contain a JSON object")
    return value


def _same(left: object, right: object, field: str) -> None:
    if left != right:
        raise ValueError(f"paired IIPE runs differ in {field}")


def _number(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("metric values must be numeric or null")
    return float(value)


def compare_paired_runs(
    with_neural_report: Mapping[str, Any],
    with_neural_manifest: Mapping[str, Any],
    non_neural_report: Mapping[str, Any],
    non_neural_manifest: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate comparability and compute diagnostic test-set metric deltas."""
    for name, report, manifest in (
        ("with_neural", with_neural_report, with_neural_manifest),
        ("non_neural", non_neural_report, non_neural_manifest),
    ):
        if not isinstance(report, Mapping) or not isinstance(manifest, Mapping):
            raise ValueError(f"{name} report and manifest must be objects")
        if manifest.get("model_role") != "iipe":
            raise ValueError(f"{name} run manifest model_role must be iipe")
        if manifest.get("status") != "completed":
            raise ValueError(f"{name} run manifest is not completed")
        if not manifest.get("training_data_sha256") or not manifest.get("weights_sha256"):
            raise ValueError(f"{name} run manifest lacks training-data or checkpoint hash")
        if not manifest.get("preprocessing_manifest_sha256"):
            raise ValueError(f"{name} run manifest lacks preprocessing-manifest hash")
        if report.get("model_id") != manifest.get("model_id"):
            raise ValueError(f"{name} report/model manifest ID mismatch")
        if report.get("training_data_sha256") != manifest.get("training_data_sha256"):
            raise ValueError(f"{name} report/model manifest data hash mismatch")
        if report.get("seed") != manifest.get("seed"):
            raise ValueError(f"{name} report/model manifest seed mismatch")

    # They must be different data products built from the same source rights.
    if with_neural_manifest["training_data_sha256"] == non_neural_manifest["training_data_sha256"]:
        raise ValueError("with-neural and non-neural training data hashes must differ")
    _same(
        with_neural_manifest.get("dataset_sources"),
        non_neural_manifest.get("dataset_sources"),
        "source datasets/license/permission lineage",
    )
    _same(
        with_neural_manifest.get("split_manifest_sha256"),
        non_neural_manifest.get("split_manifest_sha256"),
        "split manifest hash",
    )
    _same(
        with_neural_manifest.get("architecture_config_sha256"),
        non_neural_manifest.get("architecture_config_sha256"),
        "architecture/configuration hash",
    )
    _same(
        with_neural_manifest.get("training_code_sha256"),
        non_neural_manifest.get("training_code_sha256"),
        "training implementation hash",
    )
    _same(with_neural_manifest.get("seed"), non_neural_manifest.get("seed"), "random seed")
    _same(
        with_neural_manifest.get("environment_ref"),
        non_neural_manifest.get("environment_ref"),
        "training environment",
    )
    _same(with_neural_report.get("config"), non_neural_report.get("config"), "model configuration")
    _same(
        with_neural_report.get("vocabularies"),
        non_neural_report.get("vocabularies"),
        "frozen vocabularies",
    )
    _same(
        with_neural_report.get("split_counts"),
        non_neural_report.get("split_counts"),
        "train/validation/test sequence counts",
    )
    _same(
        with_neural_report.get("split_audit", {}).get("split_manifest_sha256"),
        non_neural_report.get("split_audit", {}).get("split_manifest_sha256"),
        "reported split manifest hash",
    )

    left_metrics = with_neural_report.get("test_diagnostic_metrics")
    right_metrics = non_neural_report.get("test_diagnostic_metrics")
    if not isinstance(left_metrics, Mapping) or not isinstance(right_metrics, Mapping):
        raise ValueError("both reports must include test_diagnostic_metrics")

    heads = ("intent", "target", "state", "abstain")
    per_head: dict[str, Any] = {}
    for head in heads:
        count_key = f"{head}_label_count"
        left_count = left_metrics.get(count_key)
        right_count = right_metrics.get(count_key)
        _same(left_count, right_count, f"{head} test label count")
        metrics = (
            "accuracy",
            "macro_precision_supported_classes",
            "macro_recall_supported_classes",
            "macro_f1_supported_classes",
        )
        head_result: dict[str, Any] = {"label_count": left_count}
        for metric in metrics:
            key = f"{head}_{metric}"
            left_value = _number(left_metrics.get(key))
            right_value = _number(right_metrics.get(key))
            head_result[metric] = {
                "with_neural": left_value,
                "non_neural": right_value,
                "delta_with_minus_non_neural": (
                    None if left_value is None or right_value is None
                    else left_value - right_value
                ),
            }
        per_head[head] = head_result

    if with_neural_manifest.get("weights_sha256") == non_neural_manifest.get("weights_sha256"):
        raise ValueError("paired runs unexpectedly reference identical checkpoints")

    return {
        "schema": "oranthra.iipe-paired-comparison.v1",
        "comparison_id": "non_neural_multimodal_vs_multimodal_with_neural_evidence",
        "status": "COMPARABLE_DIAGNOSTIC_RUNS",
        "with_neural": {
            "model_id": with_neural_manifest["model_id"],
            "training_data_sha256": with_neural_manifest["training_data_sha256"],
            "preprocessing_manifest_sha256": with_neural_manifest["preprocessing_manifest_sha256"],
            "weights_sha256": with_neural_manifest["weights_sha256"],
        },
        "non_neural": {
            "model_id": non_neural_manifest["model_id"],
            "training_data_sha256": non_neural_manifest["training_data_sha256"],
            "preprocessing_manifest_sha256": non_neural_manifest["preprocessing_manifest_sha256"],
            "weights_sha256": non_neural_manifest["weights_sha256"],
        },
        "matched_controls": [
            "source dataset/license/permission lineage",
            "participant/session/task/candidate split manifest",
            "architecture and frozen vocabularies",
            "training code",
            "random seed",
            "Python/Torch/NumPy/device environment",
            "sequence counts by split",
            "labelled test-event count for every output head",
        ],
        "test_metrics": per_head,
        "interpretation_limits": [
            "This is a diagnostic run comparison, not a statistical significance test.",
            "No participant-level confidence interval or paired permutation/bootstrap test is computed.",
            "No false activations per hour are computed because timed no-intent exposure is not yet a validated model-ready target.",
            "No calibrated risk-coverage claim is made.",
            "A causal gain claim requires repeated participant-level trials, a pre-registered analysis and external replication.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-neural-report", type=Path, required=True)
    parser.add_argument("--with-neural-manifest", type=Path, required=True)
    parser.add_argument("--non-neural-report", type=Path, required=True)
    parser.add_argument("--non-neural-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    comparison = compare_paired_runs(
        _load_json(args.with_neural_report, "with-neural report"),
        _load_json(args.with_neural_manifest, "with-neural run manifest"),
        _load_json(args.non_neural_report, "non-neural report"),
        _load_json(args.non_neural_manifest, "non-neural run manifest"),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(comparison, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(comparison, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
