import pytest

from presentation_admission import (
    AdmissionStatus, AnchorMode, Fallback, InterlockState, OpticalQuality,
    OpticalStateReport, PresentationPlan, assess_presentation,
)


def report(**overrides):
    values = dict(
        report_id="optical-report-1", configuration_sha256="a"*64,
        calibration_ids=("cal-optics-1","cal-pose-1"),
        report_time_ns=1_000_000, clock_id="device-clock", epoch=3,
        clock_uncertainty_ns=500, quality=OpticalQuality.QUALIFIED,
        calibration_current=True, interlock_state=InterlockState.CLEAR,
        scanout_period_ns=8_333_333, pose_time_ns=990_000, pose_epoch=3,
        pose_frame_id="world-frame-1", pose_error_bound_m=0.002,
        operating_mode="QUALIFIED_FULL",
    )
    values.update(overrides)
    return OpticalStateReport(**values)


def plan(**overrides):
    values = dict(
        plan_id="presentation-1", intent_id="intent-1", intent_version=4,
        content_ref="content://semantic-payload", anchor_mode=AnchorMode.WORLD_LOCKED,
        target_frame_id="world-frame-1", created_at_ns=900_000, expires_at_ns=2_000_000,
        max_optical_state_age_ns=100_000, max_pose_age_ns=50_000,
        max_clock_uncertainty_ns=1_000, max_pose_error_bound_m=0.005,
        allowed_fallbacks=(Fallback.AUDIO,Fallback.DEFER),
    )
    values.update(overrides)
    return PresentationPlan(**values)


def test_qualified_world_locked_presentation_is_admitted():
    result=assess_presentation(plan(),report(),now_ns=1_010_000)
    assert result.status is AdmissionStatus.ADMITTED_WORLD_LOCKED
    assert result.fallback is None


@pytest.mark.parametrize("overrides,reason",[
    ({"quality":OpticalQuality.STALE},"OPTICAL_QUALITY_NOT_QUALIFIED"),
    ({"calibration_current":False},"CALIBRATION_INVALID"),
    ({"interlock_state":InterlockState.INHIBITED},"OPTICAL_INTERLOCK_NOT_CLEAR"),
    ({"epoch":4,"pose_epoch":3},"POSE_EPOCH_MISMATCH"),
    ({"pose_frame_id":"other-frame"},"TARGET_FRAME_MISMATCH"),
    ({"clock_uncertainty_ns":5000},"CLOCK_UNCERTAINTY_EXCEEDED"),
    ({"pose_error_bound_m":0.02},"POSE_ERROR_BOUND_EXCEEDED"),
])
def test_world_locked_presentation_falls_back_on_invalid_optical_state(overrides,reason):
    result=assess_presentation(plan(),report(**overrides),now_ns=1_010_000)
    assert result.status is AdmissionStatus.FALLBACK
    assert reason in result.reason_codes
    assert result.fallback is Fallback.AUDIO


def test_old_pose_falls_back_even_when_latest_optical_report_is_fresh():
    r=report(pose_time_ns=800_000)
    result=assess_presentation(plan(),r,now_ns=1_010_000)
    assert result.status is AdmissionStatus.FALLBACK
    assert "POSE_STALE" in result.reason_codes


def test_stale_optical_report_falls_back():
    result=assess_presentation(plan(max_optical_state_age_ns=1000),report(),now_ns=1_010_000)
    assert result.status is AdmissionStatus.FALLBACK
    assert "OPTICAL_STATE_STALE" in result.reason_codes


def test_non_world_locked_presentation_does_not_require_world_pose_frame_match():
    p=plan(anchor_mode=AnchorMode.HEAD_LOCKED,target_frame_id="head-frame")
    r=report(pose_frame_id="world-frame-1",pose_epoch=2)
    result=assess_presentation(p,r,now_ns=1_010_000)
    assert result.status is AdmissionStatus.ADMITTED_NON_WORLD_LOCKED


def test_expired_plan_defers_when_no_nonoptical_fallback_available():
    p=plan(expires_at_ns=1_000_000,allowed_fallbacks=(Fallback.DEFER,))
    result=assess_presentation(p,report(),now_ns=1_010_000)
    assert result.status is AdmissionStatus.DEFERRED
    assert "PLAN_EXPIRED" in result.reason_codes


def test_inhibited_interlock_never_admits_optical_presentation():
    p=plan(anchor_mode=AnchorMode.HEAD_LOCKED)
    r=report(interlock_state=InterlockState.FAULT)
    result=assess_presentation(p,r,now_ns=1_010_000)
    assert result.status is AdmissionStatus.FALLBACK
    assert "OPTICAL_INTERLOCK_NOT_CLEAR" in result.reason_codes


def test_plan_future_timestamp_is_rejected_with_fallback():
    p=plan(created_at_ns=2_000_000,expires_at_ns=3_000_000)
    result=assess_presentation(p,report(),now_ns=1_010_000)
    assert "PLAN_FROM_FUTURE" in result.reason_codes


def test_missing_fallback_rejects_instead_of_fabricating_output():
    p=plan(allowed_fallbacks=())
    r=report(quality=OpticalQuality.DEGRADED)
    result=assess_presentation(p,r,now_ns=1_010_000)
    assert result.status is AdmissionStatus.REJECTED
    assert result.fallback is None


def test_time_fields_cannot_be_negative_or_boolean():
    with pytest.raises(ValueError):
        report(epoch=True)
    with pytest.raises(ValueError):
        plan(intent_version=True)


def test_interlock_unknown_is_not_a_valid_state():
    r=report(interlock_state=InterlockState.UNKNOWN)
    result=assess_presentation(plan(),r,now_ns=1_010_000)
    assert result.status is AdmissionStatus.FALLBACK
