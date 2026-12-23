import math
import pytest

from oranthra.inference import (
    DatasetProvenance, EvaluationRecord, IIPEConfig, InferenceStatus,
    ModalityEvidence, assert_group_disjoint, evaluate_predictions,
    infer_hypothesis, risk_coverage_curve,
)


def evidence(event_id, modality, logits, *, source=None, t=1_000_000, uncertainty=100_000, reliability=1.0):
    return ModalityEvidence(event_id, source or modality, modality, t, uncertainty, "cal-v1",
                            tuple(logits.items()), reliability)



def test_iipe_weighted_fusion_returns_hypothesis_not_command():
    result = infer_hypothesis([
        evidence("g1", "gesture", {"select": 2.8, "ignore": 0.1}),
        evidence("p1", "pointer", {"select": 2.1, "ignore": 0.0}, t=1_050_000, reliability=0.8),
    ])
    assert result.status is InferenceStatus.ACCEPTED
    assert result.hypothesis == "select"
    assert result.ranked_hypotheses[0].label == "select"
    assert result.timestamp_uncertainty_ns is not None
    assert result.model_version == "iipe-weighted-softmax-v0.1"
    assert not hasattr(result, "execute") and not hasattr(result, "authorized")


def test_iipe_abstains_on_low_confidence_or_margin():
    result = infer_hypothesis([
        evidence("a", "gesture", {"left": 0.1, "right": 0.0}),
        evidence("b", "pointer", {"left": 0.0, "right": 0.1}),
    ], IIPEConfig(minimum_top_probability=0.95, minimum_margin=0.5))
    assert result.status is InferenceStatus.ABSTAINED
    assert result.hypothesis is None
    assert result.ranked_hypotheses


def test_iipe_requires_minimum_support_compatible_labels_and_unique_events():
    assert infer_hypothesis([evidence("a", "gesture", {"a": 1, "b": 0})]).status is InferenceStatus.INSUFFICIENT_SUPPORT
    assert infer_hypothesis([
        evidence("a", "gesture", {"a": 1, "b": 0}),
        evidence("b", "pointer", {"a": 1, "c": 0}),
    ]).status is InferenceStatus.LABEL_SET_MISMATCH
    assert infer_hypothesis([
        evidence("same", "gesture", {"a": 1, "b": 0}),
        evidence("same", "pointer", {"a": 1, "b": 0}),
    ]).status is InferenceStatus.DUPLICATE_EVIDENCE


def test_iipe_rejects_temporal_mismatch_clock_domain_and_zero_reliability():
    assert infer_hypothesis([
        evidence("a", "gesture", {"a": 1, "b": 0}, t=0, uncertainty=1),
        evidence("b", "pointer", {"a": 1, "b": 0}, t=100_000_000, uncertainty=1),
    ]).status is InferenceStatus.TEMPORAL_MISMATCH
    with pytest.raises(ValueError):
        ModalityEvidence("a", "s", "gesture", 1, 0, "c", (("a", 1), ("b", 0)), clock_domain="device-ticks")
    assert infer_hypothesis([
        evidence("a", "gesture", {"a": 1, "b": 0}, reliability=0),
        evidence("b", "pointer", {"a": 1, "b": 0}, reliability=0),
    ]).status is InferenceStatus.ZERO_RELIABILITY


def test_iipe_config_rejects_invalid_temperature():
    with pytest.raises(ValueError):
        IIPEConfig(temperature=0)


def test_dataset_provenance_requires_permission_and_allowed_purpose():
    provenance = DatasetProvenance("synthetic-v1", "https://example.invalid/datasets/synthetic-v1",
                                   "synthetic-fixture-license", True, ("research-eval",))
    provenance.require_eligible("research-eval")
    with pytest.raises(PermissionError):
        provenance.require_eligible("production-training")
    blocked = DatasetProvenance("unknown", "local://unknown", "pending-review", False, ("research-eval",))
    with pytest.raises(PermissionError):
        blocked.require_eligible("research-eval")


def test_group_split_disjointness_detects_participant_leakage():
    assert_group_disjoint({"train": ["p1"], "validation": ["p2"], "test": ["p3"]})
    with pytest.raises(ValueError, match="leakage"):
        assert_group_disjoint({"train": ["p1", "p2"], "validation": ["p2"], "test": ["p3"]})


def test_evaluation_reports_coverage_selective_accuracy_brier_and_ece():
    rows = [
        EvaluationRecord("p1", "tap", (("tap", 0.9), ("swipe", 0.1)), False),
        EvaluationRecord("p2", "swipe", (("tap", 0.8), ("swipe", 0.2)), True),
        EvaluationRecord("p3", "swipe", (("tap", 0.1), ("swipe", 0.9)), False),
    ]
    metrics = evaluate_predictions(rows, labels=("tap", "swipe"), calibration_bins=5)
    assert metrics["sample_count"] == 3
    assert metrics["coverage"] == pytest.approx(2/3)
    assert metrics["selective_accuracy"] == pytest.approx(1.0)
    assert metrics["brier_score"] > 0
    assert 0 <= metrics["expected_calibration_error"] <= 1
    curve = risk_coverage_curve(rows, thresholds=(0.5, 0.85, 0.95))
    assert curve[0]["coverage"] == pytest.approx(1.0)
    assert curve[-1]["coverage"] == pytest.approx(0.0)



def test_iipe_minimum_support_requires_distinct_modalities():
    same_modality = [
        evidence("e1", "gesture", {"tap": 3.0, "swipe": 0.0}, source="hand-a"),
        evidence("e2", "gesture", {"tap": 3.0, "swipe": 0.0}, source="hand-b"),
    ]
    result = infer_hypothesis(same_modality, IIPEConfig(minimum_modalities=2))
    assert result.status is InferenceStatus.INSUFFICIENT_SUPPORT


def test_iipe_combined_time_uncertainty_covers_all_evidence_intervals():
    result = infer_hypothesis([
        evidence("early", "gesture", {"tap": 3.0, "swipe": 0.0}, t=1_000_000, uncertainty=100, reliability=1.0),
        evidence("late", "pointer", {"tap": 3.0, "swipe": 0.0}, t=8_000_000, uncertainty=200, reliability=0.1),
    ])
    assert result.event_time_ns is not None and result.timestamp_uncertainty_ns is not None
    lower = result.event_time_ns - result.timestamp_uncertainty_ns
    upper = result.event_time_ns + result.timestamp_uncertainty_ns
    assert lower <= 1_000_000 - 100
    assert upper >= 8_000_000 + 200
