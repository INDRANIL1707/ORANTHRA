"""Reference IIPE hypothesis scoring, explicit abstention and evaluation utilities.

This module returns hypotheses only; it is not an authorization engine and never
executes commands. Scores are an interpretable CPU baseline, not trained fusion.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Iterable, Mapping, Sequence


class InferenceStatus(str, Enum):
    ACCEPTED = "accepted"
    ABSTAINED = "abstained"
    INSUFFICIENT_SUPPORT = "insufficient_support"
    TEMPORAL_MISMATCH = "temporal_mismatch"
    LABEL_SET_MISMATCH = "label_set_mismatch"
    DUPLICATE_EVIDENCE = "duplicate_evidence"
    ZERO_RELIABILITY = "zero_reliability"


@dataclass(frozen=True)
class ModalityEvidence:
    """Calibrated, timestamped logits from one upstream modality/source."""
    event_id: str
    source_id: str
    modality: str
    event_time_ns: int
    timestamp_uncertainty_ns: int
    calibration_version: str
    logits: tuple[tuple[str, float], ...]
    reliability: float = 1.0
    clock_domain: str = "host-monotonic"

    def __post_init__(self) -> None:
        for name in ("event_id", "source_id", "modality", "calibration_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if self.event_time_ns < 0 or self.timestamp_uncertainty_ns < 0:
            raise ValueError("event time and uncertainty must be non-negative")
        if self.clock_domain != "host-monotonic":
            raise ValueError("event time must be explicitly mapped to host-monotonic")
        if not math.isfinite(self.reliability) or not 0.0 <= self.reliability <= 1.0:
            raise ValueError("reliability must be finite and in [0, 1]")
        if len(self.logits) < 2:
            raise ValueError("at least two class logits are required")
        names = []
        for label, value in self.logits:
            if not isinstance(label, str) or not label.strip():
                raise ValueError("class labels must be non-empty strings")
            if not math.isfinite(value):
                raise ValueError("logits must be finite")
            names.append(label)
        if len(set(names)) != len(names):
            raise ValueError("class labels must be unique")


@dataclass(frozen=True)
class IIPEConfig:
    temperature: float = 1.0
    minimum_modalities: int = 2
    max_event_span_ns: int = 20_000_000
    minimum_top_probability: float = 0.70
    minimum_margin: float = 0.15
    maximum_normalized_entropy: float = 0.72

    def __post_init__(self) -> None:
        if not math.isfinite(self.temperature) or self.temperature <= 0:
            raise ValueError("temperature must be finite and positive")
        if self.minimum_modalities < 1 or self.max_event_span_ns < 0:
            raise ValueError("minimum modalities must be positive and event span non-negative")
        if not 0.0 <= self.minimum_top_probability <= 1.0:
            raise ValueError("minimum_top_probability must be in [0, 1]")
        if not 0.0 <= self.minimum_margin <= 1.0:
            raise ValueError("minimum_margin must be in [0, 1]")
        if not 0.0 <= self.maximum_normalized_entropy <= 1.0:
            raise ValueError("maximum_normalized_entropy must be in [0, 1]")


@dataclass(frozen=True)
class RankedHypothesis:
    label: str
    probability: float


@dataclass(frozen=True)
class InferenceDecision:
    status: InferenceStatus
    hypothesis: str | None
    ranked_hypotheses: tuple[RankedHypothesis, ...]
    top_probability: float
    probability_margin: float
    normalized_entropy: float
    event_time_ns: int | None
    timestamp_uncertainty_ns: int | None
    modalities: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    reason: str
    model_version: str = "iipe-weighted-softmax-v0.1"


def _softmax(logits: Sequence[float], temperature: float) -> list[float]:
    scaled = [v / temperature for v in logits]
    high = max(scaled)
    exps = [math.exp(v - high) for v in scaled]
    total = sum(exps)
    return [v / total for v in exps]


def infer_hypothesis(
    evidence: Sequence[ModalityEvidence],
    config: IIPEConfig = IIPEConfig(),
) -> InferenceDecision:
    """Fuse timestamp-compatible evidence with reliability-weighted probabilities.

    The function abstains explicitly on missing support, temporal mismatch,
    incompatible class vocabularies, zero reliability, or low confidence/margin.
    It does not commit or authorize the returned hypothesis.
    """
    items = tuple(evidence)
    distinct_modalities = {x.modality for x in items}
    if len(items) < config.minimum_modalities or len(distinct_modalities) < config.minimum_modalities:
        return InferenceDecision(
            InferenceStatus.INSUFFICIENT_SUPPORT, None, (), 0.0, 0.0, 1.0,
            None, None, tuple(sorted(distinct_modalities)),
            tuple(x.event_id for x in items), "not enough distinct modality evidence",
        )
    event_ids = [x.event_id for x in items]
    source_modality = [(x.source_id, x.modality) for x in items]
    if len(set(event_ids)) != len(event_ids) or len(set(source_modality)) != len(source_modality):
        return InferenceDecision(
            InferenceStatus.DUPLICATE_EVIDENCE, None, (), 0.0, 0.0, 1.0,
            None, None, tuple(sorted({x.modality for x in items})),
            tuple(event_ids), "duplicate event ID or repeated source/modality",
        )
    vocab = tuple(sorted(label for label, _ in items[0].logits))
    if any(tuple(sorted(label for label, _ in item.logits)) != vocab for item in items[1:]):
        return InferenceDecision(
            InferenceStatus.LABEL_SET_MISMATCH, None, (), 0.0, 0.0, 1.0,
            None, None, tuple(sorted({x.modality for x in items})),
            tuple(event_ids), "modality class label sets do not match",
        )
    earliest = min(x.event_time_ns - x.timestamp_uncertainty_ns for x in items)
    latest = max(x.event_time_ns + x.timestamp_uncertainty_ns for x in items)
    span = latest - earliest
    if span > config.max_event_span_ns:
        return InferenceDecision(
            InferenceStatus.TEMPORAL_MISMATCH, None, (), 0.0, 0.0, 1.0,
            None, span // 2, tuple(sorted({x.modality for x in items})),
            tuple(event_ids), f"event-time uncertainty span {span} ns exceeds limit",
        )
    weight_sum = sum(item.reliability for item in items)
    if weight_sum <= 0:
        return InferenceDecision(
            InferenceStatus.ZERO_RELIABILITY, None, (), 0.0, 0.0, 1.0,
            None, span // 2, tuple(sorted({x.modality for x in items})),
            tuple(event_ids), "all evidence has zero reliability",
        )
    probability_sum = {label: 0.0 for label in vocab}
    for item in items:
        raw_scores = dict(item.logits)
        probabilities = _softmax([raw_scores[label] for label in vocab], config.temperature)
        for label, probability in zip(vocab, probabilities):
            probability_sum[label] += item.reliability * probability
    probabilities = {label: score / weight_sum for label, score in probability_sum.items()}
    # Deterministic lexical tie-break makes results reproducible.
    ranked = sorted(probabilities.items(), key=lambda pair: (-pair[1], pair[0]))
    top_label, top_probability = ranked[0]
    second_probability = ranked[1][1]
    margin = top_probability - second_probability
    entropy = -sum(p * math.log(max(p, 1e-15)) for p in probabilities.values())
    normalized_entropy = entropy / math.log(len(vocab)) if len(vocab) > 1 else 0.0
    status = InferenceStatus.ACCEPTED
    reason = "confidence, margin and entropy gates passed"
    if (top_probability < config.minimum_top_probability
            or margin < config.minimum_margin
            or normalized_entropy > config.maximum_normalized_entropy):
        status = InferenceStatus.ABSTAINED
        reason = "one or more confidence/margin/entropy gates failed"
    weighted_time = round(sum(x.reliability * x.event_time_ns for x in items) / weight_sum)
    # Uncertainty must cover every contributing evidence interval around the weighted timestamp.
    combined_uncertainty = max(weighted_time - earliest, latest - weighted_time)
    decision = InferenceDecision(
        status, top_label if status is InferenceStatus.ACCEPTED else None,
        tuple(RankedHypothesis(label, probability) for label, probability in ranked),
        top_probability, margin, normalized_entropy, weighted_time, combined_uncertainty,
        tuple(sorted({x.modality for x in items})), tuple(event_ids), reason,
    )
    return decision


@dataclass(frozen=True)
class DatasetProvenance:
    dataset_id: str
    provenance_uri: str
    permission_reference: str
    permission_verified: bool
    allowed_purposes: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("dataset_id", "provenance_uri", "permission_reference"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if not self.allowed_purposes or any(not p.strip() for p in self.allowed_purposes):
            raise ValueError("allowed_purposes must be a non-empty tuple of non-empty names")
        if len(set(self.allowed_purposes)) != len(self.allowed_purposes):
            raise ValueError("allowed_purposes must be unique")

    def require_eligible(self, purpose: str) -> None:
        if not self.permission_verified:
            raise PermissionError("dataset permission has not been verified")
        if purpose not in self.allowed_purposes:
            raise PermissionError(f"dataset is not cleared for purpose {purpose!r}")


@dataclass(frozen=True)
class EvaluationRecord:
    participant_group: str
    true_label: str
    probabilities: tuple[tuple[str, float], ...]
    abstained: bool = False

    def __post_init__(self) -> None:
        if not self.participant_group.strip() or not self.true_label.strip():
            raise ValueError("pseudonymous participant group and true label are required")
        if len(self.probabilities) < 2:
            raise ValueError("at least two class probabilities are required")
        labels = [label for label, _ in self.probabilities]
        if len(labels) != len(set(labels)) or any(not label for label in labels):
            raise ValueError("probability labels must be unique and non-empty")
        values = [p for _, p in self.probabilities]
        if any(not math.isfinite(p) or p < 0 or p > 1 for p in values):
            raise ValueError("probabilities must be finite and in [0, 1]")
        if abs(sum(values) - 1.0) > 1e-6:
            raise ValueError("class probabilities must sum to one")
        if self.true_label not in labels:
            raise ValueError("true label must be included in probability classes")


def assert_group_disjoint(splits: Mapping[str, Iterable[str]]) -> None:
    """Raise on participant-group leakage across train/validation/test splits."""
    required = {"train", "validation", "test"}
    if not required.issubset(splits):
        raise ValueError("splits must include train, validation and test")
    normalized = {}
    for name in required:
        ids = list(splits[name])
        if any(not isinstance(x, str) or not x.strip() for x in ids):
            raise ValueError(f"{name} participant groups must be non-empty strings")
        if len(ids) != len(set(ids)):
            raise ValueError(f"duplicate participant group within {name} split")
        normalized[name] = set(ids)
    names = sorted(required)
    for i, left in enumerate(names):
        for right in names[i + 1:]:
            overlap = normalized[left] & normalized[right]
            if overlap:
                raise ValueError(f"participant-group leakage between {left} and {right}: {len(overlap)} overlapping group(s)")


def evaluate_predictions(
    records: Sequence[EvaluationRecord],
    *,
    labels: Sequence[str],
    calibration_bins: int = 10,
) -> dict[str, float | int | None]:
    """Compute coverage/selective accuracy, multiclass Brier score and ECE."""
    items = tuple(records)
    label_set = tuple(labels)
    if not items:
        raise ValueError("evaluation records must be non-empty")
    if len(label_set) < 2 or len(set(label_set)) != len(label_set):
        raise ValueError("labels must contain at least two unique classes")
    if calibration_bins < 1:
        raise ValueError("calibration_bins must be positive")
    for item in items:
        if set(dict(item.probabilities)) != set(label_set):
            raise ValueError("record probability labels must match evaluation labels")
    covered = [item for item in items if not item.abstained]
    correct = 0
    brier_sum = 0.0
    bins: list[list[tuple[float, float]]] = [[] for _ in range(calibration_bins)]
    for item in items:
        probs = dict(item.probabilities)
        predicted = min(label_set, key=lambda label: (-probs[label], label))
        correct_flag = float(predicted == item.true_label)
        if not item.abstained and correct_flag:
            correct += 1
        brier_sum += sum((probs[label] - float(label == item.true_label)) ** 2 for label in label_set)
        confidence = probs[predicted]
        bin_index = min(int(confidence * calibration_bins), calibration_bins - 1)
        bins[bin_index].append((confidence, correct_flag))
    ece = 0.0
    for bucket in bins:
        if bucket:
            mean_conf = sum(conf for conf, _ in bucket) / len(bucket)
            mean_accuracy = sum(acc for _, acc in bucket) / len(bucket)
            ece += len(bucket) / len(items) * abs(mean_conf - mean_accuracy)
    return {
        "sample_count": len(items),
        "coverage": len(covered) / len(items),
        "selective_accuracy": (correct / len(covered)) if covered else None,
        "brier_score": brier_sum / len(items),
        "expected_calibration_error": ece,
    }


def risk_coverage_curve(
    records: Sequence[EvaluationRecord],
    thresholds: Sequence[float] | None = None,
) -> list[dict[str, float | int]]:
    """Compute threshold-based coverage/risk without training on the test split."""
    items = tuple(records)
    if not items:
        raise ValueError("evaluation records must be non-empty")
    cuts = tuple(thresholds) if thresholds is not None else tuple(sorted(
        {dict(item.probabilities)[min(dict(item.probabilities), key=lambda label: (-dict(item.probabilities)[label], label))]
         for item in items}, reverse=True
    ))
    output = []
    for cut in cuts:
        if not math.isfinite(cut) or not 0 <= cut <= 1:
            raise ValueError("thresholds must be finite and in [0, 1]")
        accepted = []
        for item in items:
            probs = dict(item.probabilities)
            pred = min(probs, key=lambda label: (-probs[label], label))
            if probs[pred] >= cut:
                accepted.append((pred, item.true_label))
        coverage = len(accepted) / len(items)
        risk = (sum(pred != truth for pred, truth in accepted) / len(accepted)) if accepted else 0.0
        output.append({"threshold": cut, "accepted_count": len(accepted), "coverage": coverage, "risk": risk})
    return output
