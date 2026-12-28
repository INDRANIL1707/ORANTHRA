"""Optical-to-HCI presentation admission reference.

This component decides whether a presentation plan is physically admissible.
It does not turn on an optical source, control a laser/LED driver, authorize
external side effects or prove optical safety.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class OpticalQuality(str, Enum):
    QUALIFIED = "QUALIFIED"
    DEGRADED = "DEGRADED"
    STALE = "STALE"
    INVALID = "INVALID"
    NOT_MEASURED = "NOT_MEASURED"


class AnchorMode(str, Enum):
    WORLD_LOCKED = "WORLD_LOCKED"
    HEAD_LOCKED = "HEAD_LOCKED"
    EYE_RELATIVE = "EYE_RELATIVE"
    SCREEN_FIXED = "SCREEN_FIXED"


class Fallback(str, Enum):
    AUDIO = "AUDIO"
    HAPTIC = "HAPTIC"
    CONVENTIONAL_UI = "CONVENTIONAL_UI"
    DEFER = "DEFER"
    NO_OP = "NO_OP"


class InterlockState(str, Enum):
    CLEAR = "CLEAR"
    INHIBITED = "INHIBITED"
    FAULT = "FAULT"
    UNKNOWN = "UNKNOWN"


class AdmissionStatus(str, Enum):
    ADMITTED_WORLD_LOCKED = "ADMITTED_WORLD_LOCKED"
    ADMITTED_NON_WORLD_LOCKED = "ADMITTED_NON_WORLD_LOCKED"
    FALLBACK = "FALLBACK"
    DEFERRED = "DEFERRED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class OpticalStateReport:
    report_id: str
    configuration_sha256: str
    calibration_ids: tuple[str, ...]
    report_time_ns: int
    clock_id: str
    epoch: int
    clock_uncertainty_ns: int
    quality: OpticalQuality
    calibration_current: bool
    interlock_state: InterlockState
    scanout_period_ns: int
    pose_time_ns: int
    pose_epoch: int
    pose_frame_id: str
    pose_error_bound_m: float
    operating_mode: str

    def __post_init__(self) -> None:
        for name in ("report_id", "clock_id", "pose_frame_id", "operating_mode"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if len(self.configuration_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.configuration_sha256):
            raise ValueError("configuration_sha256 must be a lowercase SHA-256 digest")
        if len(self.calibration_ids) != len(set(self.calibration_ids)) or any(not x.strip() for x in self.calibration_ids):
            raise ValueError("calibration_ids must be unique non-empty values")
        for name in ("report_time_ns", "epoch", "clock_uncertainty_ns", "scanout_period_ns", "pose_time_ns", "pose_epoch"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.scanout_period_ns < 1:
            raise ValueError("scanout_period_ns must be positive")
        if self.pose_time_ns > self.report_time_ns:
            raise ValueError("pose_time_ns cannot be later than report_time_ns")
        if isinstance(self.pose_error_bound_m, bool) or not isinstance(self.pose_error_bound_m, (int, float)) or self.pose_error_bound_m < 0:
            raise ValueError("pose_error_bound_m must be non-negative")
        if not isinstance(self.quality, OpticalQuality) or not isinstance(self.interlock_state, InterlockState):
            raise ValueError("quality and interlock_state must be declared enums")
        if not isinstance(self.calibration_current, bool):
            raise ValueError("calibration_current must be boolean")


@dataclass(frozen=True)
class PresentationPlan:
    plan_id: str
    intent_id: str
    intent_version: int
    content_ref: str
    anchor_mode: AnchorMode
    target_frame_id: str
    created_at_ns: int
    expires_at_ns: int
    max_optical_state_age_ns: int
    max_pose_age_ns: int
    max_clock_uncertainty_ns: int
    max_pose_error_bound_m: float
    allowed_fallbacks: tuple[Fallback, ...]

    def __post_init__(self) -> None:
        for name in ("plan_id", "intent_id", "content_ref", "target_frame_id"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        for name in ("intent_version", "created_at_ns", "expires_at_ns", "max_optical_state_age_ns",
                     "max_pose_age_ns", "max_clock_uncertainty_ns"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.intent_version < 1 or self.expires_at_ns <= self.created_at_ns:
            raise ValueError("presentation intent version or validity interval is invalid")
        if isinstance(self.max_pose_error_bound_m, bool) or not isinstance(self.max_pose_error_bound_m, (int,float)) or self.max_pose_error_bound_m < 0:
            raise ValueError("max_pose_error_bound_m must be non-negative")
        if not isinstance(self.anchor_mode, AnchorMode):
            raise ValueError("anchor_mode must be AnchorMode")
        if not isinstance(self.allowed_fallbacks, tuple) or any(not isinstance(x, Fallback) for x in self.allowed_fallbacks):
            raise ValueError("allowed_fallbacks must be a tuple of Fallback")
        if len(self.allowed_fallbacks) != len(set(self.allowed_fallbacks)):
            raise ValueError("allowed_fallbacks must be unique")


@dataclass(frozen=True)
class PresentationDecision:
    status: AdmissionStatus
    reason_codes: tuple[str, ...]
    fallback: Fallback | None
    report_id: str
    plan_id: str


def _fallback(plan: PresentationPlan) -> tuple[AdmissionStatus, Fallback | None]:
    for choice in plan.allowed_fallbacks:
        if choice in {Fallback.AUDIO, Fallback.HAPTIC, Fallback.CONVENTIONAL_UI}:
            return AdmissionStatus.FALLBACK, choice
        if choice is Fallback.DEFER:
            return AdmissionStatus.DEFERRED, choice
        if choice is Fallback.NO_OP:
            return AdmissionStatus.REJECTED, choice
    return AdmissionStatus.REJECTED, None


def assess_presentation(
    plan: PresentationPlan,
    optical: OpticalStateReport,
    *,
    now_ns: int,
) -> PresentationDecision:
    """Evaluate physical and temporal validity; never actuates optical hardware."""
    if isinstance(now_ns, bool) or not isinstance(now_ns, int) or now_ns < 0:
        raise ValueError("now_ns must be a non-negative integer")
    reasons: list[str] = []
    if now_ns < plan.created_at_ns:
        reasons.append("PLAN_FROM_FUTURE")
    if now_ns >= plan.expires_at_ns:
        reasons.append("PLAN_EXPIRED")
    if now_ns < optical.report_time_ns:
        reasons.append("OPTICAL_REPORT_FROM_FUTURE")
    if now_ns - optical.report_time_ns > plan.max_optical_state_age_ns:
        reasons.append("OPTICAL_STATE_STALE")
    if optical.quality is not OpticalQuality.QUALIFIED:
        reasons.append("OPTICAL_QUALITY_NOT_QUALIFIED")
    if not optical.calibration_current:
        reasons.append("CALIBRATION_INVALID")
    if optical.interlock_state is not InterlockState.CLEAR:
        reasons.append("OPTICAL_INTERLOCK_NOT_CLEAR")
    if optical.clock_uncertainty_ns > plan.max_clock_uncertainty_ns:
        reasons.append("CLOCK_UNCERTAINTY_EXCEEDED")

    if plan.anchor_mode is AnchorMode.WORLD_LOCKED:
        if optical.pose_epoch != optical.epoch:
            reasons.append("POSE_EPOCH_MISMATCH")
        if optical.pose_frame_id != plan.target_frame_id:
            reasons.append("TARGET_FRAME_MISMATCH")
        if now_ns - optical.pose_time_ns > plan.max_pose_age_ns:
            reasons.append("POSE_STALE")
        if optical.pose_error_bound_m > plan.max_pose_error_bound_m:
            reasons.append("POSE_ERROR_BOUND_EXCEEDED")

    if reasons:
        status, choice = _fallback(plan)
        return PresentationDecision(status, tuple(reasons), choice, optical.report_id, plan.plan_id)
    if plan.anchor_mode is AnchorMode.WORLD_LOCKED:
        return PresentationDecision(AdmissionStatus.ADMITTED_WORLD_LOCKED, (), None,
                                    optical.report_id, plan.plan_id)
    return PresentationDecision(AdmissionStatus.ADMITTED_NON_WORLD_LOCKED, (), None,
                                optical.report_id, plan.plan_id)
