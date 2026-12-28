from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from oranthra.nira.model import NIRAConfig, NIRAWindowModel
from oranthra.nira.runtime import (
    NIRAInferenceService,
    NIRAResultStatus,
    NIRAWindowInput,
)


def make_model(modality="eeg"):
    return NIRAWindowModel(NIRAConfig(
        modality=modality,
        channel_names=("C3", "Cz", "C4"),
        sampling_rate_hz=250.0,
        bandpass_hz=(0.5, 40.0),
        preprocessing_ref="eeg-preprocess-v1",
        class_names=("NO_CONTROL", "left", "right"),
        observed_class_ids=(0, 1, 2),
        quality_feature_names=("q0", "q1", "q2", "q3"),
        quality_dim=4,
        hidden_dim=16,
        kernel_size=5,
        dilations=(1, 2),
        dropout=0.0,
    ))


def make_service(**overrides):
    options = dict(
        model=make_model(),
        model_id="oranthra.nira.eeg",
        model_version="test-1",
        checkpoint_sha256="b" * 64,
        device="cpu",
        max_window_age_ns=1_000_000,
        max_clock_uncertainty_ns=10,
        max_recent_window_ids=8,
    )
    options.update(overrides)
    service = NIRAInferenceService(**options)
    service.create_session(
        "session-1",
        calibration_ref="calibration-1",
        started_at_ns=0,
    )
    return service


def window(
    window_id="window-1",
    *,
    sequence=0,
    event_time_ns=100,
    uncertainty_ns=2,
    expires_at_ns=1_000_000,
    modality="eeg",
    channel_names=("C3", "Cz", "C4"),
    sampling_rate_hz=250.0,
    preprocessing_ref="eeg-preprocess-v1",
    calibration_ref="calibration-1",
    quality_state="valid",
    channel_mask=(True, True, True),
    sample_mask=None,
    signal=None,
    stream_id="eeg-stream",
):
    sample_count = 64
    return NIRAWindowInput(
        window_id=window_id,
        session_id="session-1",
        candidate_id="candidate-1",
        source_id="device:visor-eeg",
        stream_id=stream_id,
        source_clock_domain="visor-eeg-clock",
        source_clock_epoch="epoch-1",
        clock_mapping_ref="clock-map-1",
        sequence=sequence,
        event_time_ns=event_time_ns,
        timestamp_uncertainty_ns=uncertainty_ns,
        expires_at_ns=expires_at_ns,
        modality=modality,
        channel_names=channel_names,
        sampling_rate_hz=sampling_rate_hz,
        preprocessing_ref=preprocessing_ref,
        calibration_ref=calibration_ref,
        provenance_ref=f"protected-recording:{window_id}",
        quality_state=quality_state,
        quality_feature_names=("q0", "q1", "q2", "q3"),
        signal=(
            torch.randn(3, sample_count)
            if signal is None else signal
        ),
        channel_mask=channel_mask,
        sample_mask=(
            tuple(True for _ in range(sample_count))
            if sample_mask is None else sample_mask
        ),
        quality=(0.99, 0.01, 0.8, 0.0),
    )


def test_nira_service_emits_uncalibrated_non_authoritative_assessment():
    service = make_service()
    result = service.process_window(window(), now_ns=102)
    assert result.status is NIRAResultStatus.SHADOW_ASSESSMENT
    assessment = result.assessment
    assert assessment is not None
    assert assessment.modality == "eeg"
    assert assessment.candidate_id == "candidate-1"
    assert assessment.calibration_status == "uncalibrated"
    assert assessment.decision_status == "shadow_only"
    assert assessment.authority == "none"
    assert len(assessment.class_scores_uncalibrated) == 3
    assert "clock-map-1" in assessment.evidence_refs
    assert "protected-recording:window-1" in assessment.evidence_refs


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"modality": "semg"}, "modality_mismatch"),
        ({"channel_names": ("Cz", "C3", "C4")}, "ordered_channel_map_mismatch"),
        ({"sampling_rate_hz": 512.0}, "sampling_rate_mismatch"),
        ({"preprocessing_ref": "different-pipeline"}, "preprocessing_revision_mismatch"),
        ({"calibration_ref": "old-calibration"}, "calibration_reference_mismatch"),
        ({"uncertainty_ns": 11}, "clock_uncertainty_exceeded"),
    ],
)
def test_nira_service_rejects_incompatible_acquisition_contract(changes, reason):
    service = make_service()
    result = service.process_window(window(**changes), now_ns=200)
    assert result.status is NIRAResultStatus.REJECTED
    assert result.reason == reason
    assert service.accepted_count == 0


def test_nira_service_requires_event_time_interval_to_be_final():
    service = make_service()
    result = service.process_window(
        window(event_time_ns=100, uncertainty_ns=10), now_ns=109
    )
    assert result.status is NIRAResultStatus.REJECTED
    assert result.reason == "event_time_interval_not_final"
    assert service.accepted_count == 0


def test_nira_service_rejects_future_and_pre_session_windows():
    service = make_service()
    future = service.process_window(
        window(event_time_ns=200, uncertainty_ns=2), now_ns=201
    )
    assert future.reason == "event_time_interval_not_final"

    later = make_service()
    later.reset_session(
        "session-1", calibration_ref="calibration-2", now_ns=500
    )
    pre_session = later.process_window(
        window(
            window_id="before-session",
            event_time_ns=490,
            uncertainty_ns=2,
            calibration_ref="calibration-2",
        ),
        now_ns=510,
    )
    assert pre_session.status is NIRAResultStatus.REJECTED
    assert pre_session.reason == "window_predates_session"


def test_nira_service_rejects_expired_stale_and_out_of_order_windows():
    service = make_service()
    expired = service.process_window(
        window(expires_at_ns=101, uncertainty_ns=0), now_ns=101
    )
    assert expired.reason == "window_expired"

    stale = service.process_window(
        window(event_time_ns=100, uncertainty_ns=2, expires_at_ns=10_000_000), now_ns=2_000_000
    )
    assert stale.reason == "window_exceeds_maximum_age"

    accepted = service.process_window(
        window(window_id="newer", sequence=1, event_time_ns=200),
        now_ns=202,
    )
    assert accepted.status is NIRAResultStatus.SHADOW_ASSESSMENT
    late = service.process_window(
        window(window_id="older", sequence=0, event_time_ns=150),
        now_ns=210,
    )
    assert late.reason == "late_window"


def test_nira_service_rejects_duplicate_window_and_non_monotonic_sequence():
    service = make_service()
    first = service.process_window(window(sequence=4), now_ns=102)
    assert first.status is NIRAResultStatus.SHADOW_ASSESSMENT

    duplicate_id = service.process_window(
        window(window_id="window-1", sequence=5, event_time_ns=110),
        now_ns=112,
    )
    assert duplicate_id.reason == "duplicate_window"

    duplicate_sequence = service.process_window(
        window(window_id="window-2", sequence=4, event_time_ns=120),
        now_ns=122,
    )
    assert duplicate_sequence.reason == "sequence_not_monotonic"


def test_nira_service_rejects_invalid_or_non_finite_windows():
    service = make_service()
    empty = service.process_window(
        window(channel_mask=(False, False, False)), now_ns=102
    )
    assert empty.reason == "invalid_or_empty_window"

    invalid_quality = service.process_window(
        window(window_id="invalid", sequence=1, event_time_ns=110,
               quality_state="invalid"),
        now_ns=112,
    )
    assert invalid_quality.reason == "invalid_or_empty_window"

    non_finite = service.process_window(
        window(
            window_id="nan",
            sequence=2,
            event_time_ns=120,
            signal=torch.full((3, 64), float("nan")),
        ),
        now_ns=122,
    )
    assert non_finite.reason == "non_finite_signal"


def test_nira_service_bounds_recent_duplicate_cache_in_fifo_order():
    service = make_service(max_recent_window_ids=2)
    for index in range(3):
        result = service.process_window(
            window(
                window_id=f"window-{index}",
                sequence=index,
                event_time_ns=100 + 10 * index,
            ),
            now_ns=102 + 10 * index,
        )
        assert result.status is NIRAResultStatus.SHADOW_ASSESSMENT
    session = service._sessions["session-1"]
    assert list(session.recent_window_ids) == ["window-1", "window-2"]


def test_nira_session_reset_requires_new_calibration_and_clears_replay_state():
    service = make_service()
    service.process_window(window(), now_ns=102)
    service.reset_session(
        "session-1", calibration_ref="calibration-2", now_ns=500
    )
    rejected = service.process_window(
        window(
            window_id="old-calibration",
            event_time_ns=510,
            uncertainty_ns=2,
        ),
        now_ns=512,
    )
    assert rejected.reason == "calibration_reference_mismatch"
    accepted = service.process_window(
        window(
            window_id="new-calibration",
            sequence=0,
            event_time_ns=510,
            uncertainty_ns=2,
            calibration_ref="calibration-2",
        ),
        now_ns=512,
    )
    assert accepted.status is NIRAResultStatus.SHADOW_ASSESSMENT
    assert accepted.assessment.assessment_id == "nira:session-1:1"


def test_nira_resident_service_rejects_unregistered_quality_contract():
    model = NIRAWindowModel(NIRAConfig(
        modality="eeg",
        channel_names=("C3", "Cz", "C4"),
        sampling_rate_hz=250.0,
        bandpass_hz=(0.5, 40.0),
        preprocessing_ref="eeg-preprocess-v1",
        class_names=("NO_CONTROL", "left"),
        observed_class_ids=(0, 1),
        quality_feature_names=("q0", "q1", "q2", "q3", "q4"),
        quality_dim=5,
        hidden_dim=8,
        kernel_size=5,
        dilations=(1, 2),
        dropout=0.0,
    ))
    with pytest.raises(ValueError, match="quality_dim=4"):
        NIRAInferenceService(
            model=model,
            model_id="oranthra.nira.eeg",
            model_version="0.1.0",
            checkpoint_sha256="e" * 64,
        )


def test_nira_runtime_rejects_same_dimension_but_different_quality_semantics():
    service = make_service()
    mismatched = window()
    object.__setattr__(
        mismatched,
        "quality_feature_names",
        ("snr", "clipping", "contact", "artifact"),
    )
    result = service.process_window(mismatched, now_ns=102)
    assert result.status is NIRAResultStatus.REJECTED
    assert result.reason == "quality_feature_schema_mismatch"
