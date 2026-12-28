"""Typed semantic and realized ODE presentation-action feature adapters.

Candidate requests and executed physical effects intentionally have different
feature dimensions. The model must not receive future admission/scanout/
metrology fields as part of a candidate-action forecast.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any


MODALITIES = ("VISUAL", "AUDIO", "HAPTIC", "CONVENTIONAL", "NONE")
ANCHORS = ("WORLD_LOCKED", "HEAD_LOCKED", "EYE_RELATIVE", "SCREEN_FIXED", "NOT_APPLICABLE")
REGIONS = ("FOVEAL", "PERIPHERAL", "FULL_FIELD", "SYSTEM_OVERLAY", "NOT_APPLICABLE")
DETAILS = ("LOW", "NORMAL", "HIGH", "NOT_APPLICABLE")
FOCUS = ("FIXED_FOCUS", "MULTI_PLANE", "VARIFOCAL", "HOLOGRAPHIC", "NOT_APPLICABLE")

ADMISSION_STATES = ("ADMITTED", "REJECTED", "DEFERRED", "NOT_CHECKED")
OUTPUT_STATES = ("NOT_PRESENTED", "COMMITTED", "SCANNED_OUT", "MEASURED", "UNKNOWN", "NONVISUAL_OUTPUT_REPORTED")
OPTICAL_QUALITY = ("QUALIFIED", "DEGRADED", "STALE", "INVALID", "NOT_MEASURED", "NOT_APPLICABLE")
POSE_STATES = ("VALID", "DEGRADED", "INVALID", "NOT_APPLICABLE")
CALIBRATION_STATES = ("CURRENT", "STALE", "INVALID", "UNKNOWN", "NOT_APPLICABLE")

CANDIDATE_ACTION_DIM = 32
EXECUTED_EFFECT_DIM = 62
CANDIDATE_ACTION_SCHEMA = "oranthra.presentation.candidate-features.v1"
EXECUTED_EFFECT_SCHEMA = "oranthra.presentation.executed-effect-features.v1"


def _category(value: str, choices: tuple[str, ...], name: str) -> str:
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"{name} must be one of {choices}")
    return value


def _unit_interval(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be numeric")
    value = float(value)
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be finite and in [0,1]")
    return value


def _one_hot(value: str, choices: tuple[str, ...]) -> list[float]:
    return [1.0 if value == choice else 0.0 for choice in choices]


@dataclass(frozen=True)
class CandidatePresentationAction:
    """Semantic plan only. No admission, scanout or measurement result fields."""

    modality: str
    anchor_mode: str
    region: str
    detail_class: str
    focus_class: str
    priority: int
    requested_duration_ms: float
    requires_user_attention: bool
    has_nonvisual_fallback: bool
    target_u: float | None = None
    target_v: float | None = None
    target_depth_m: float | None = None
    content_ref: str = ""
    plan_id: str = ""


@dataclass(frozen=True)
class ExecutedPresentationEffect:
    """Observed disposition/effect of a candidate presentation plan."""

    candidate: CandidatePresentationAction
    admission_state: str
    output_state: str
    optical_quality: str
    pose_state: str
    calibration_state: str
    actual_latency_ms: float | None
    eye_box_coverage: float | None
    optical_measurement_available: bool
    event_id: str
    provider_receipt_ref: str | None = None


def encode_candidate_action(action: CandidatePresentationAction) -> tuple[float, ...]:
    """Encode only information available before admission/physical output.

    Output layout:
    modality one-hot, anchor one-hot, region one-hot, detail one-hot, focus
    one-hot, normalized priority, log-duration, attention flag, fallback flag,
    target-u, target-v, log-depth, and target-valid flag.
    """
    if not isinstance(action, CandidatePresentationAction):
        raise ValueError("action must be CandidatePresentationAction")
    modality = _category(action.modality, MODALITIES, "modality")
    anchor = _category(action.anchor_mode, ANCHORS, "anchor_mode")
    region = _category(action.region, REGIONS, "region")
    detail = _category(action.detail_class, DETAILS, "detail_class")
    focus = _category(action.focus_class, FOCUS, "focus_class")

    if isinstance(action.priority, bool) or not isinstance(action.priority, int) or not 0 <= action.priority <= 10:
        raise ValueError("priority must be an integer in [0,10]")
    if isinstance(action.requested_duration_ms, bool):
        raise ValueError("requested_duration_ms must be numeric, not boolean")
    duration = float(action.requested_duration_ms)
    if not math.isfinite(duration) or not 0.0 < duration <= 600_000.0:
        raise ValueError("requested_duration_ms must be finite and in (0,600000]")
    if not isinstance(action.requires_user_attention, bool) or not isinstance(action.has_nonvisual_fallback, bool):
        raise ValueError("attention and fallback flags must be boolean")
    target_values = (action.target_u, action.target_v, action.target_depth_m)
    target_valid = all(x is not None for x in target_values)
    if any(x is not None for x in target_values) and not target_valid:
        raise ValueError("target_u, target_v and target_depth_m must be supplied together")
    if not isinstance(action.content_ref, str) or not action.content_ref.strip():
        raise ValueError("content_ref is required")
    if not isinstance(action.plan_id, str) or not action.plan_id.strip():
        raise ValueError("plan_id is required")
    if target_valid:
        if any(isinstance(x, bool) for x in target_values):
            raise ValueError("target coordinates/depth must be numeric, not boolean")
        u = float(action.target_u)
        v = float(action.target_v)
        depth = float(action.target_depth_m)
        if not math.isfinite(u) or not -1.0 <= u <= 1.0:
            raise ValueError("target_u must be finite and in [-1,1]")
        if not math.isfinite(v) or not -1.0 <= v <= 1.0:
            raise ValueError("target_v must be finite and in [-1,1]")
        if not math.isfinite(depth) or depth <= 0:
            raise ValueError("target_depth_m must be finite and positive")
        log_depth = math.log1p(depth) / math.log1p(100.0)
    else:
        u, v, log_depth = 0.0, 0.0, 0.0

    features = (
        _one_hot(modality, MODALITIES)
        + _one_hot(anchor, ANCHORS)
        + _one_hot(region, REGIONS)
        + _one_hot(detail, DETAILS)
        + _one_hot(focus, FOCUS)
        + [
            action.priority / 10.0,
            math.log1p(duration) / math.log1p(600_000.0),
            float(action.requires_user_attention),
            float(action.has_nonvisual_fallback),
            u, v, log_depth, float(target_valid),
        ]
    )
    if len(features) != CANDIDATE_ACTION_DIM or not all(math.isfinite(x) for x in features):
        raise RuntimeError("candidate action feature layout invariant failed")
    return tuple(features)


def encode_executed_effect(effect: ExecutedPresentationEffect) -> tuple[float, ...]:
    """Encode the semantic request plus the *observed* disposition and effect.

    This vector is valid only for the history/action stream after the relevant
    execution stage is known. It must never be used as a hypothetical future
    candidate action because it includes admission, output, metrology and
    response-independent hardware status.
    """
    if not isinstance(effect, ExecutedPresentationEffect):
        raise ValueError("effect must be ExecutedPresentationEffect")
    candidate = encode_candidate_action(effect.candidate)
    admission = _category(effect.admission_state, ADMISSION_STATES, "admission_state")
    output = _category(effect.output_state, OUTPUT_STATES, "output_state")
    quality = _category(effect.optical_quality, OPTICAL_QUALITY, "optical_quality")
    pose = _category(effect.pose_state, POSE_STATES, "pose_state")
    calibration = _category(effect.calibration_state, CALIBRATION_STATES, "calibration_state")
    if not isinstance(effect.optical_measurement_available, bool):
        raise ValueError("optical_measurement_available must be boolean")
    if not isinstance(effect.event_id, str) or not effect.event_id.strip():
        raise ValueError("event_id is required")
    if effect.actual_latency_ms is None:
        latency, latency_valid = 0.0, 0.0
    else:
        if isinstance(effect.actual_latency_ms, bool):
            raise ValueError("actual_latency_ms must be numeric, not boolean")
        raw_latency = float(effect.actual_latency_ms)
        if not math.isfinite(raw_latency) or not 0.0 <= raw_latency <= 600_000.0:
            raise ValueError("actual_latency_ms must be finite and in [0,600000]")
        latency, latency_valid = math.log1p(raw_latency) / math.log1p(600_000.0), 1.0
    if effect.eye_box_coverage is None:
        coverage, coverage_valid = 0.0, 0.0
    else:
        coverage = _unit_interval(effect.eye_box_coverage, "eye_box_coverage")
        coverage_valid = 1.0
    if output in {"COMMITTED", "SCANNED_OUT", "MEASURED", "NONVISUAL_OUTPUT_REPORTED"} and admission != "ADMITTED":
        raise ValueError("physical output requires an admitted presentation")
    if output in {"SCANNED_OUT", "MEASURED", "NONVISUAL_OUTPUT_REPORTED"} and (
        not isinstance(effect.provider_receipt_ref, str) or not effect.provider_receipt_ref.strip()
    ):
        raise ValueError("reported physical output requires provider_receipt_ref")
    if output == "MEASURED" and not effect.optical_measurement_available:
        raise ValueError("MEASURED output requires an optical measurement")
    if effect.optical_measurement_available and output not in {"MEASURED", "UNKNOWN"}:
        raise ValueError("optical measurement availability conflicts with output_state")
    if output == "NONVISUAL_OUTPUT_REPORTED":
        if effect.candidate.modality not in {"AUDIO", "HAPTIC", "CONVENTIONAL"}:
            raise ValueError("nonvisual output requires an AUDIO, HAPTIC or CONVENTIONAL candidate")
        if effect.optical_measurement_available or effect.eye_box_coverage is not None:
            raise ValueError("nonvisual output cannot carry optical measurement or eye-box coverage")
    if output in {"COMMITTED", "SCANNED_OUT", "MEASURED"} and effect.candidate.modality != "VISUAL":
        raise ValueError("visual scanout output requires a VISUAL candidate")
    if effect.candidate.modality == "VISUAL" and output == "NONVISUAL_OUTPUT_REPORTED":
        raise ValueError("visual candidate cannot use nonvisual output state")
    if admission in {"REJECTED", "DEFERRED"} and output not in {"NOT_PRESENTED", "UNKNOWN"}:
        raise ValueError("rejected/deferred presentation cannot have physical output")
    features = (
        list(candidate)
        + _one_hot(admission, ADMISSION_STATES)
        + _one_hot(output, OUTPUT_STATES)
        + _one_hot(quality, OPTICAL_QUALITY)
        + _one_hot(pose, POSE_STATES)
        + _one_hot(calibration, CALIBRATION_STATES)
        + [latency, latency_valid, coverage, coverage_valid,
           float(effect.optical_measurement_available)]
    )
    if len(features) != EXECUTED_EFFECT_DIM or not all(math.isfinite(x) for x in features):
        raise RuntimeError("executed effect feature layout invariant failed")
    return tuple(features)


__all__ = [
    "CandidatePresentationAction", "ExecutedPresentationEffect",
    "encode_candidate_action", "encode_executed_effect",
    "CANDIDATE_ACTION_DIM", "EXECUTED_EFFECT_DIM",
    "CANDIDATE_ACTION_SCHEMA", "EXECUTED_EFFECT_SCHEMA",
]
