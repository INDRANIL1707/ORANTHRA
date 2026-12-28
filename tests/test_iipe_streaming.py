from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from oranthra.iipe.model import IIPEConfig, IIPEStreamModel
from oranthra.iipe.streaming import IIPEInputEvent, IIPEStreamingService


VOCAB = {
    "source": ("UNKNOWN", "gaze", "voice"),
    "event_type": ("UNKNOWN", "gaze_fixation", "voice_command"),
    "evidence_role": ("UNKNOWN", "target", "command"),
    "intent": ("NO_INTENT", "window.open", "window.close"),
    "target": ("NO_TARGET", "window-a", "window-b"),
    "interaction_state": ("IDLE", "TARGETING", "COMMAND_CANDIDATE"),
}


def make_service(**overrides):
    model = IIPEStreamModel(IIPEConfig(
        feature_dim=3,
        source_count=len(VOCAB["source"]),
        event_type_count=len(VOCAB["event_type"]),
        role_count=len(VOCAB["evidence_role"]),
        intent_count=len(VOCAB["intent"]),
        target_count=len(VOCAB["target"]),
        state_count=len(VOCAB["interaction_state"]),
        quality_dim=5,
        time_dim=3,
        hidden_dim=16,
        dropout=0.0,
    ))
    options = dict(
        model=model,
        vocabularies=VOCAB,
        model_id="oranthra.iipe.test",
        model_version="test-1",
        checkpoint_sha256="a" * 64,
        max_pending_events=8,
        max_recent_events=32,
        max_event_age_ns=1_000_000,
        max_clock_uncertainty_ns=10_000,
    )
    options.update(overrides)
    service = IIPEStreamingService(**options)
    service.create_session("session-1", started_at_ns=0)
    return service


def event(
    event_id="event-1",
    *,
    candidate_id="candidate-1",
    stream_id="gaze-stream",
    sequence=0,
    event_time_ns=100,
    uncertainty_ns=2,
    expires_at_ns=1_000_000,
    quality_state="valid",
    feature_mask=(True, True, True),
    source_id="gaze",
    event_type="gaze_fixation",
    evidence_role="target",
):
    return IIPEInputEvent(
        event_id=event_id,
        session_id="session-1",
        candidate_id=candidate_id,
        stream_id=stream_id,
        sequence=sequence,
        source_id=source_id,
        event_type=event_type,
        evidence_role=evidence_role,
        event_time_ns=event_time_ns,
        source_clock_domain="visor-clock",
        source_clock_epoch="epoch-1",
        clock_mapping_ref="clock-map-1",
        timestamp_uncertainty_ns=uncertainty_ns,
        feature_schema_id="interaction.features.v1",
        features=(0.1, 0.2, 0.3),
        feature_mask=feature_mask,
        quality=(1.0, 0.0, 0.8, 1.0, 0.001),
        quality_state=quality_state,
        calibration_ref="calibration-1",
        provenance_ref=f"provenance:{event_id}",
        expires_at_ns=expires_at_ns,
    )


def test_service_emits_uncalibrated_non_authoritative_assessment():
    service = make_service()
    assert service.ingest(event()) == "accepted"
    result = service.advance("session-1", watermark_ns=102)
    assert len(result.assessments) == 1
    assessment = result.assessments[0]
    assert assessment.candidate_id == "candidate-1"
    assert assessment.calibration_status == "uncalibrated"
    assert assessment.decision_status == "shadow_only"
    assert assessment.authority == "none"
    assert "clock-map-1" in assessment.evidence_refs
    assert len(assessment.intent_scores_uncalibrated) == len(VOCAB["intent"])


def test_watermark_holds_back_events_until_uncertainty_interval_is_closed():
    service = make_service()
    service.ingest(event())
    first = service.advance("session-1", watermark_ns=101)
    assert not first.assessments
    assert first.pending_count == 1
    second = service.advance("session-1", watermark_ns=102)
    assert len(second.assessments) == 1


def test_duplicate_event_and_duplicate_stream_sequence_are_rejected():
    service = make_service()
    first = event()
    assert service.ingest(first) == "accepted"
    assert service.ingest(first) == "duplicate"
    duplicate_sequence = event(
        event_id="event-duplicate-sequence",
        sequence=0,
        event_time_ns=101,
    )
    assert service.ingest(duplicate_sequence) == "duplicate"


def test_event_after_committed_watermark_is_rejected_as_late():
    service = make_service()
    service.advance("session-1", watermark_ns=200)
    assert service.ingest(event(event_time_ns=100)) == "late_after_watermark"


def test_watermark_cannot_move_backwards():
    service = make_service()
    service.advance("session-1", watermark_ns=200)
    with pytest.raises(ValueError, match="monotonic"):
        service.advance("session-1", watermark_ns=199)


def test_clock_uncertainty_above_budget_is_rejected_at_ingress():
    service = make_service(max_clock_uncertainty_ns=5)
    assert service.ingest(event(uncertainty_ns=6)) == "clock_uncertainty_exceeded"


def test_invalid_or_empty_feature_window_abstains_from_recurrent_update():
    service = make_service()
    invalid = event(feature_mask=(False, False, False))
    assert service.ingest(invalid) == "accepted"
    before = service._sessions["session-1"].hidden.clone()
    result = service.advance("session-1", watermark_ns=102)
    assert not result.assessments
    assert result.rejected[0].reason == "invalid_or_empty_feature_window"
    assert torch.equal(before, service._sessions["session-1"].hidden)


def test_expired_input_is_rejected_without_model_assessment():
    service = make_service()
    service.ingest(event(expires_at_ns=150))
    result = service.advance("session-1", watermark_ns=150)
    assert not result.assessments
    assert result.rejected[0].reason == "expired_before_inference"


def test_queue_capacity_applies_backpressure_without_silent_overwrite():
    service = make_service(max_pending_events=1)
    assert service.ingest(event()) == "accepted"
    assert service.ingest(event(
        event_id="event-2", stream_id="voice-stream", sequence=0,
        event_time_ns=101, source_id="voice", event_type="voice_command",
        evidence_role="command",
    )) == "backpressure"
    assert service.advance("session-1", watermark_ns=102).pending_count == 0


def test_model_failure_restores_selected_events_and_does_not_commit_state(monkeypatch):
    service = make_service()
    service.ingest(event())
    session = service._sessions["session-1"]
    before = session.hidden.clone()
    original = service.model.forward_step

    def fail(*args, **kwargs):
        raise RuntimeError("injected model failure")

    monkeypatch.setattr(service.model, "forward_step", fail)
    with pytest.raises(RuntimeError, match="injected"):
        service.advance("session-1", watermark_ns=102)
    assert session.last_watermark_ns == -1
    assert session.assessment_sequence == 0
    assert torch.equal(session.hidden, before)
    assert service._pending["session-1"][0].event_id == "event-1"

    monkeypatch.setattr(service.model, "forward_step", original)
    retry = service.advance("session-1", watermark_ns=102)
    assert len(retry.assessments) == 1


def test_reset_clears_queue_state_and_starts_a_new_session_epoch():
    service = make_service()
    service.ingest(event())
    service.advance("session-1", watermark_ns=102)
    service.reset_session("session-1", reason="user-requested-reset", now_ns=500)
    session = service._sessions["session-1"]
    assert session.last_watermark_ns == -1
    assert session.last_event_time_ns == -1
    assert session.started_at_ns == 500
    assert service._pending["session-1"] == []
    assert service.ingest(event(event_id="event-after-reset", event_time_ns=510)) == "accepted"


def test_assessment_carries_bounded_candidate_evidence_history():
    service = make_service(max_evidence_history=16)
    assert service.ingest(event(event_id="event-a", sequence=0, event_time_ns=100)) == "accepted"
    assert service.ingest(event(
        event_id="event-b",
        stream_id="voice-stream",
        sequence=0,
        event_time_ns=101,
        source_id="voice",
        event_type="voice_command",
        evidence_role="command",
    )) == "accepted"
    result = service.advance("session-1", watermark_ns=110)
    assert len(result.assessments) == 2
    first, second = result.assessments
    assert "event-a" in first.evidence_refs
    assert "event-a" in second.evidence_refs
    assert "event-b" in second.evidence_refs
    assert "provenance:event-a" in second.evidence_refs
    assert first.candidate_id == second.candidate_id == "candidate-1"


def test_invalid_quality_vector_is_rejected_before_ingress():
    with pytest.raises(ValueError, match="normalized to"):
        event().__class__(
            event_id="bad-quality",
            session_id="session-1",
            candidate_id="candidate-1",
            stream_id="gaze-stream",
            sequence=1,
            source_id="gaze",
            event_type="gaze_fixation",
            evidence_role="target",
            event_time_ns=100,
            source_clock_domain="visor-clock",
            source_clock_epoch="epoch-1",
            clock_mapping_ref="clock-map-1",
            timestamp_uncertainty_ns=2,
            feature_schema_id="interaction.features.v1",
            features=(0.1, 0.2, 0.3),
            feature_mask=(True, True, True),
            quality=(1.2, 0.0, 0.8, 1.0, 0.001),
            quality_state="valid",
            calibration_ref="calibration-1",
            provenance_ref="provenance:bad-quality",
            expires_at_ns=1_000_000,
        )


def test_reset_rejects_event_whose_uncertainty_interval_predates_new_session():
    service = make_service()
    service.reset_session(
        "session-1", reason="new-calibration-session", now_ns=500
    )
    old_event = event(
        event_id="old-event",
        event_time_ns=490,
        uncertainty_ns=5,
    )
    assert service.ingest(old_event) == "pre_session_event"
