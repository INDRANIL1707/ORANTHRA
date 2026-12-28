import pytest

from training.iipe.compare_paired_runs import compare_paired_runs


def make_pair():
    common_manifest = {
        "model_role": "iipe",
        "status": "completed",
        "architecture_config_sha256": "a" * 64,
        "training_code_sha256": "b" * 64,
        "preprocessing_manifest_sha256": "f" * 64,
        "split_manifest_sha256": "c" * 64,
        "seed": 41,
        "environment_ref": "python=3.12;torch=2.6;numpy=1.26;device=cpu",
        "dataset_sources": [{
            "dataset_id": "study-dataset",
            "version": "1.0",
            "permission_ref": "review-1",
        }],
    }
    with_manifest = {
        **common_manifest,
        "model_id": "oranthra.iipe.with_neural",
        "training_data_sha256": "1" * 64,
        "weights_sha256": "2" * 64,
    }
    non_manifest = {
        **common_manifest,
        "model_id": "oranthra.iipe.non_neural",
        "training_data_sha256": "3" * 64,
        "weights_sha256": "4" * 64,
    }
    config = {
        "feature_dim": 8,
        "source_count": 4,
        "hidden_dim": 16,
    }
    vocab = {
        "intent": ["NO_INTENT", "window.open"],
        "target": ["NO_TARGET", "window-a"],
    }

    def report(manifest):
        return {
            "model_id": manifest["model_id"],
            "training_data_sha256": manifest["training_data_sha256"],
            "seed": 41,
            "config": config,
            "vocabularies": vocab,
            "split_counts": {"train": 20, "validation": 5, "test": 5},
            "split_audit": {"split_manifest_sha256": "c" * 64},
            "test_diagnostic_metrics": {
                "intent_label_count": 100,
                "intent_accuracy": 0.8,
                "intent_macro_precision_supported_classes": 0.75,
                "intent_macro_recall_supported_classes": 0.7,
                "intent_macro_f1_supported_classes": 0.72,
                "target_label_count": 80,
                "target_accuracy": 0.9,
                "target_macro_precision_supported_classes": 0.9,
                "target_macro_recall_supported_classes": 0.9,
                "target_macro_f1_supported_classes": 0.9,
                "state_label_count": 80,
                "state_accuracy": 0.85,
                "state_macro_precision_supported_classes": 0.8,
                "state_macro_recall_supported_classes": 0.82,
                "state_macro_f1_supported_classes": 0.81,
                "abstain_label_count": 100,
                "abstain_accuracy": 0.95,
                "abstain_macro_precision_supported_classes": 0.9,
                "abstain_macro_recall_supported_classes": 0.9,
                "abstain_macro_f1_supported_classes": 0.9,
            },
        }

    return report(with_manifest), with_manifest, report(non_manifest), non_manifest


def test_paired_run_comparison_requires_matched_controls_and_reports_deltas():
    with_report, with_manifest, non_report, non_manifest = make_pair()
    result = compare_paired_runs(
        with_report, with_manifest, non_report, non_manifest
    )
    assert result["status"] == "COMPARABLE_DIAGNOSTIC_RUNS"
    assert result["test_metrics"]["intent"]["label_count"] == 100
    assert result["test_metrics"]["intent"]["accuracy"]["delta_with_minus_non_neural"] == pytest.approx(0.0)


def test_paired_comparison_rejects_different_split_or_code_hash():
    with_report, with_manifest, non_report, non_manifest = make_pair()
    non_manifest["split_manifest_sha256"] = "d" * 64
    with pytest.raises(ValueError, match="split manifest hash"):
        compare_paired_runs(
            with_report, with_manifest, non_report, non_manifest
        )

    with_report, with_manifest, non_report, non_manifest = make_pair()
    non_manifest["training_code_sha256"] = "e" * 64
    with pytest.raises(ValueError, match="training implementation hash"):
        compare_paired_runs(
            with_report, with_manifest, non_report, non_manifest
        )


def test_paired_comparison_rejects_unmatched_test_label_counts():
    with_report, with_manifest, non_report, non_manifest = make_pair()
    non_report["test_diagnostic_metrics"]["intent_label_count"] = 99
    with pytest.raises(ValueError, match="intent test label count"):
        compare_paired_runs(
            with_report, with_manifest, non_report, non_manifest
        )
