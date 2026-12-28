from __future__ import annotations

import pytest

from oranthra.rt_jepa_wsm.presentation_actions import (
    CandidatePresentationAction,
    ExecutedPresentationEffect,
    CANDIDATE_ACTION_DIM,
    EXECUTED_EFFECT_DIM,
    encode_candidate_action,
    encode_executed_effect,
)


def candidate(**overrides):
    values = dict(
        modality="VISUAL",
        anchor_mode="WORLD_LOCKED",
        region="FOVEAL",
        detail_class="NORMAL",
        focus_class="FIXED_FOCUS",
        priority=5,
        requested_duration_ms=250.0,
        requires_user_attention=True,
        has_nonvisual_fallback=True,
        target_u=0.1,
        target_v=-0.2,
        target_depth_m=1.5,
        content_ref="content:task-guidance",
        plan_id="plan:1",
    )
    values.update(overrides)
    return CandidatePresentationAction(**values)


def effect(**overrides):
    values = dict(
        candidate=candidate(),
        admission_state="ADMITTED",
        output_state="SCANNED_OUT",
        optical_quality="QUALIFIED",
        pose_state="VALID",
        calibration_state="CURRENT",
        actual_latency_ms=32.0,
        eye_box_coverage=0.92,
        optical_measurement_available=False,
        event_id="event:scanout:1",
        provider_receipt_ref="display-receipt:1",
    )
    values.update(overrides)
    return ExecutedPresentationEffect(**values)


def test_candidate_and_executed_effect_have_distinct_feature_spaces():
    candidate_vector = encode_candidate_action(candidate())
    effect_vector = encode_executed_effect(effect())
    assert len(candidate_vector) == CANDIDATE_ACTION_DIM == 32
    assert len(effect_vector) == EXECUTED_EFFECT_DIM == 62
    assert effect_vector[:CANDIDATE_ACTION_DIM] == candidate_vector


def test_candidate_action_contains_no_admission_or_scanout_outcome():
    record = candidate()
    vector = encode_candidate_action(record)
    changed = effect(output_state="NOT_PRESENTED", admission_state="REJECTED")
    # Candidate encoding depends only on semantic request, not later effects.
    assert vector == encode_candidate_action(record)
    assert len(encode_executed_effect(changed)) == EXECUTED_EFFECT_DIM


def test_candidate_action_is_deterministic_and_one_hot_fields_are_valid():
    vector = encode_candidate_action(candidate())
    assert vector == encode_candidate_action(candidate())
    # Five leading entries encode the modality and are one-hot.
    assert sum(vector[:5]) == pytest.approx(1.0)
    # The next five entries encode the anchor mode.
    assert sum(vector[5:10]) == pytest.approx(1.0)


def test_unpresented_rejected_action_is_encoded_as_an_effect_not_as_scanout():
    record = effect(
        admission_state="REJECTED",
        output_state="NOT_PRESENTED",
        optical_quality="NOT_MEASURED",
        pose_state="INVALID",
        calibration_state="STALE",
        actual_latency_ms=None,
        eye_box_coverage=None,
        optical_measurement_available=False,
        provider_receipt_ref=None,
    )
    features = encode_executed_effect(record)
    assert len(features) == EXECUTED_EFFECT_DIM
    # NOT_PRESENTED is the first output-state category in the appended block.
    output_start = CANDIDATE_ACTION_DIM + len(("ADMITTED", "REJECTED", "DEFERRED", "NOT_CHECKED"))
    assert features[output_start] == 1.0
    assert sum(features[output_start:output_start + 6]) == pytest.approx(1.0)


def test_measured_output_requires_optical_measurement_and_receipt():
    with pytest.raises(ValueError, match="requires an optical measurement"):
        encode_executed_effect(effect(
            output_state="MEASURED",
            optical_measurement_available=False,
        ))
    with pytest.raises(ValueError, match="provider_receipt_ref"):
        encode_executed_effect(effect(
            output_state="MEASURED",
            optical_measurement_available=True,
            provider_receipt_ref=None,
        ))


def test_rejected_or_deferred_action_cannot_claim_a_physical_output():
    with pytest.raises(ValueError, match="cannot have physical output"):
        encode_executed_effect(effect(
            admission_state="REJECTED",
            output_state="SCANNED_OUT",
        ))


def test_invalid_category_or_nonfinite_numeric_values_are_rejected():
    with pytest.raises(ValueError, match="modality"):
        encode_candidate_action(candidate(modality="UNKNOWN_MODALITY"))
    with pytest.raises(ValueError, match="requested_duration_ms"):
        encode_candidate_action(candidate(requested_duration_ms=float("nan")))
    with pytest.raises(ValueError, match="target_u"):
        encode_candidate_action(candidate(target_u=2.0))
    with pytest.raises(ValueError, match="eye_box_coverage"):
        encode_executed_effect(effect(eye_box_coverage=1.1))


def test_candidate_rejects_partial_target_geometry():
    with pytest.raises(ValueError, match="supplied together"):
        encode_candidate_action(candidate(target_u=0.1, target_v=None, target_depth_m=1.0))


def test_boolean_is_not_accepted_as_numeric_duration_or_latency():
    with pytest.raises(ValueError, match="not boolean"):
        encode_candidate_action(candidate(requested_duration_ms=True))
    with pytest.raises(ValueError, match="not boolean"):
        encode_executed_effect(effect(actual_latency_ms=True))


def test_nonvisual_provider_output_has_distinct_state_and_no_optical_measurement():
    audio_candidate = candidate(
        modality="AUDIO",
        anchor_mode="NOT_APPLICABLE",
        region="NOT_APPLICABLE",
        detail_class="NOT_APPLICABLE",
        focus_class="NOT_APPLICABLE",
        target_u=None,
        target_v=None,
        target_depth_m=None,
    )
    record = ExecutedPresentationEffect(
        candidate=audio_candidate,
        admission_state="ADMITTED",
        output_state="NONVISUAL_OUTPUT_REPORTED",
        optical_quality="NOT_APPLICABLE",
        pose_state="NOT_APPLICABLE",
        calibration_state="NOT_APPLICABLE",
        actual_latency_ms=12.0,
        eye_box_coverage=None,
        optical_measurement_available=False,
        event_id="event:audio-output:1",
        provider_receipt_ref="audio-provider-receipt:1",
    )
    features = encode_executed_effect(record)
    assert len(features) == 62
    output_start = CANDIDATE_ACTION_DIM + 4
    output = features[output_start:output_start + 6]
    assert output[-1] == 1.0
    assert sum(output) == pytest.approx(1.0)


def test_nonvisual_provider_output_requires_provider_receipt_and_nonvisual_candidate():
    audio_candidate = candidate(
        modality="AUDIO",
        anchor_mode="NOT_APPLICABLE",
        region="NOT_APPLICABLE",
        detail_class="NOT_APPLICABLE",
        focus_class="NOT_APPLICABLE",
        target_u=None,
        target_v=None,
        target_depth_m=None,
    )
    record = ExecutedPresentationEffect(
        candidate=audio_candidate,
        admission_state="ADMITTED",
        output_state="NONVISUAL_OUTPUT_REPORTED",
        optical_quality="NOT_APPLICABLE",
        pose_state="NOT_APPLICABLE",
        calibration_state="NOT_APPLICABLE",
        actual_latency_ms=12.0,
        eye_box_coverage=None,
        optical_measurement_available=False,
        event_id="event:audio-output:2",
        provider_receipt_ref=None,
    )
    with pytest.raises(ValueError, match="provider_receipt_ref"):
        encode_executed_effect(record)

    visual_record = effect(output_state="NONVISUAL_OUTPUT_REPORTED")
    with pytest.raises(ValueError, match="nonvisual output requires"):
        encode_executed_effect(visual_record)
