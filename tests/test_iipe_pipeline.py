from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from oranthra.hypothesis_runtime import (
    HypothesisAdmission,
    HypothesisAdmissionStatus,
    IntentHypothesis,
    IntentHypothesisStore,
)
from oranthra.iipe.hypothesis import (
    IIPEIntentBinding,
    IIPEIntentHypothesisAdapter,
)
from oranthra.iipe.model import IIPEConfig, IIPEStreamModel
from oranthra.iipe.pipeline import (
    IdentityNIRAEmbeddingProjector,
    ORANTHRAInteractionPipeline,
)
from oranthra.iipe.streaming import IIPEInputEvent, IIPEStreamingService
from oranthra.nira.model import NIRAConfig, NIRAWindowModel
from oranthra.nira.runtime import NIRAInferenceService, NIRAResultStatus, NIRAWindowInput


class StoreSink:
    def __init__(self):
        self.store = IntentHypothesisStore()

    def submit_intent_hypothesis(
        self, hypothesis: IntentHypothesis, *, now_ns: int
    ) -> HypothesisAdmission:
        return self.store.submit(hypothesis, now_ns=now_ns)


def make_pipeline(*, sink=None, projector_dim=8, projector=None, iipe_queue_size=2048):
    nira_model = NIRAWindowModel(NIRAConfig(
        modality="eeg",
        channel_names=("C3", "Cz", "C4"),
        sampling_rate_hz=250.0,
        bandpass_hz=(0.5, 40.0),
        preprocessing_ref="eeg-preprocess-v1",
        class_names=("NO_CONTROL", "left", "right"),
        observed_class_ids=(0, 1, 2),
        interaction_evidence_eligible=True,
        quality_feature_names=("finite_fraction", "artifact_proxy", "snr_proxy", "saturation_proxy"),
        quality_dim=4,
        hidden_dim=8,
        kernel_size=5,
        dilations=(1, 2),
        dropout=0.0,
    ))
    nira = NIRAInferenceService(
        model=nira_model,
        model_id="oranthra.nira.eeg",
        model_version="test-1",
        checkpoint_sha256="a" * 64,
    )

    vocab = {
        "source": ("UNKNOWN", "nira_eeg", "voice"),
        "event_type": ("UNKNOWN", "nira_eeg_window", "voice_command"),
        "evidence_role": ("UNKNOWN", "neural_evidence", "command"),
        "intent": ("NO_INTENT", "window.open"),
        "target": ("NO_TARGET", "window-a"),
        "interaction_state": ("IDLE", "TARGETING"),
    }
    iipe_model = IIPEStreamModel(IIPEConfig(
        feature_dim=8,
        source_count=len(vocab["source"]),
        event_type_count=len(vocab["event_type"]),
        role_count=len(vocab["evidence_role"]),
        intent_count=len(vocab["intent"]),
        target_count=len(vocab["target"]),
        state_count=len(vocab["interaction_state"]),
        quality_dim=5,
        time_dim=3,
        hidden_dim=12,
        dropout=0.0,
    ))
    iipe = IIPEStreamingService(
        model=iipe_model,
        vocabularies=vocab,
        model_id="oranthra.iipe",
        model_version="test-1",
        checkpoint_sha256="b" * 64,
        max_event_age_ns=1_000_000,
        max_clock_uncertainty_ns=10,
        max_pending_events=iipe_queue_size,
    )
    actual_projector = projector or IdentityNIRAEmbeddingProjector(
        feature_dim=projector_dim,
        feature_schema_id="nira.eeg.identity.v1",
        projection_ref="identity:eeg-embedding-v1",
    )
    pipeline = ORANTHRAInteractionPipeline(
        nira_services={"eeg": nira},
        projectors={"eeg": actual_projector},
        iipe_service=iipe,
        hypothesis_adapter=IIPEIntentHypothesisAdapter(
            intent_bindings={
                "window.open": IIPEIntentBinding(
                    "window.open", "Open workspace", "window.open"
                )
            },
            target_refs={"window-a": "spatial:window:a"},
        ),
        run_id="run-pipeline-1",
        hypothesis_sink=sink,
    )
    pipeline.create_session(
        "session-1",
        calibration_refs={"eeg": "calibration-1"},
        started_at_ns=0,
    )
    return pipeline


def nira_window(window_id="window-1", *, sequence=0, event_time_ns=100):
    return NIRAWindowInput(
        window_id=window_id,
        session_id="session-1",
        candidate_id="candidate-1",
        source_id="visor-eeg",
        stream_id="eeg-stream",
        source_clock_domain="eeg-clock",
        source_clock_epoch="epoch-1",
        clock_mapping_ref="clock-map-1",
        sequence=sequence,
        event_time_ns=event_time_ns,
        timestamp_uncertainty_ns=2,
        expires_at_ns=1_000_000,
        modality="eeg",
        channel_names=("C3", "Cz", "C4"),
        sampling_rate_hz=250.0,
        preprocessing_ref="eeg-preprocess-v1",
        calibration_ref="calibration-1",
        provenance_ref=f"protected:{window_id}",
        quality_state="valid",
        quality_feature_names=("finite_fraction", "artifact_proxy", "snr_proxy", "saturation_proxy"),
        signal=torch.randn(3, 64),
        channel_mask=(True, True, True),
        sample_mask=tuple(True for _ in range(64)),
        quality=(0.99, 0.01, 0.8, 0.0),
    )


def test_pipeline_routes_nira_to_iipe_and_os_proposal_inbox():
    sink = StoreSink()
    pipeline = make_pipeline(sink=sink)
    ingested = pipeline.process_nira_window(nira_window(), now_ns=102)
    assert ingested.nira_result.status is NIRAResultStatus.SHADOW_ASSESSMENT
    assert ingested.iipe_ingest_status == "accepted"
    assert ingested.input_event.evidence_role == "neural_evidence"
    assert ingested.projection_ref == "identity:eeg-embedding-v1"

    tick = pipeline.advance("session-1", watermark_ns=102)
    assert len(tick.iipe_result.assessments) == 1
    assert len(tick.hypotheses) == 1
    assert len(tick.admissions) == 1
    assert tick.hypotheses[0].candidate_id == "candidate-1"
    assert tick.admissions[0].status is HypothesisAdmissionStatus.ACCEPTED
    assert sink.store.active_for_candidate("candidate-1", now_ns=103)


def test_pipeline_rejects_projector_dimension_mismatch_before_session_creation():
    nira_model = NIRAWindowModel(NIRAConfig(
        modality="eeg",
        channel_names=("C3",),
        sampling_rate_hz=250.0,
        bandpass_hz=(0.5, 40.0),
        preprocessing_ref="eeg-preprocess-v1",
        class_names=("NO_CONTROL", "left"),
        observed_class_ids=(0, 1),
        interaction_evidence_eligible=True,
        quality_feature_names=("finite_fraction", "artifact_proxy", "snr_proxy", "saturation_proxy"),
        hidden_dim=8,
        kernel_size=5,
        dilations=(1,),
    ))
    nira = NIRAInferenceService(
        model=nira_model,
        model_id="nira",
        model_version="test-1",
        checkpoint_sha256="c" * 64,
    )
    iipe_model = IIPEStreamModel(IIPEConfig(
        feature_dim=8,
        source_count=2,
        event_type_count=2,
        role_count=2,
        intent_count=2,
        target_count=2,
        state_count=2,
        hidden_dim=8,
    ))
    iipe = IIPEStreamingService(
        model=iipe_model,
        vocabularies={
            "source": ("UNKNOWN", "nira_eeg"),
            "event_type": ("UNKNOWN", "nira_eeg_window"),
            "evidence_role": ("UNKNOWN", "neural_evidence"),
            "intent": ("NO_INTENT", "open"),
            "target": ("NO_TARGET", "a"),
            "interaction_state": ("IDLE", "TARGETING"),
        },
        model_id="iipe",
        model_version="test-1",
        checkpoint_sha256="d" * 64,
    )
    with pytest.raises(ValueError, match="output dimension"):
        ORANTHRAInteractionPipeline(
            nira_services={"eeg": nira},
            projectors={"eeg": IdentityNIRAEmbeddingProjector(
                feature_dim=4,
                feature_schema_id="nira.eeg.identity.v1",
            )},
            iipe_service=iipe,
            hypothesis_adapter=IIPEIntentHypothesisAdapter(
                {"open": IIPEIntentBinding("open", "Open", "window.open")},
                target_refs={"a": "spatial:a"},
            ),
            run_id="run-1",
        )


def test_pipeline_does_not_create_hypotheses_from_rejected_nira_windows():
    pipeline = make_pipeline()
    rejected = nira_window()
    object.__setattr__(rejected, "calibration_ref", "stale-calibration")
    result = pipeline.process_nira_window(rejected, now_ns=102)
    assert result.nira_result.status is NIRAResultStatus.REJECTED
    assert result.input_event is None
    assert result.iipe_ingest_status is None


def test_failed_projection_is_retained_and_can_be_retried_without_replaying_nira():
    class FailOnceProjector:
        feature_dim = 8
        feature_schema_id = "nira.eeg.linear-projection.v1"
        projection_ref = "weights:linear-proj-sha256-abc"
        calls = 0

        def project(self, embedding):
            self.calls += 1
            if self.calls == 2:
                raise RuntimeError("temporary projector process failure")
            return IdentityNIRAEmbeddingProjector(
                feature_dim=8,
                feature_schema_id=self.feature_schema_id,
                projection_ref=self.projection_ref,
            ).project(embedding)

    projector = FailOnceProjector()
    pipeline = make_pipeline(projector=projector)
    first = pipeline.process_nira_window(nira_window(), now_ns=102)
    assert first.nira_result.status is NIRAResultStatus.SHADOW_ASSESSMENT
    assert first.projection_pending is True
    assert first.projection_error == "temporary projector process failure"
    assert pipeline.pending_projection_count == 1

    retry = pipeline.retry_projection(
        "session-1", "window-1", now_ns=103
    )
    assert retry.iipe_ingest_status == "accepted"
    assert retry.projection_pending is False
    assert pipeline.pending_projection_count == 0
    tick = pipeline.advance("session-1", watermark_ns=103)
    assert len(tick.iipe_result.assessments) == 1


def test_pipeline_close_session_releases_resident_session_state():
    pipeline = make_pipeline()
    pipeline.close_session("session-1")
    assert "session-1" not in pipeline._sessions
    assert "session-1" not in pipeline.iipe_service._sessions
    assert "session-1" not in pipeline.nira_services["eeg"]._sessions


def test_iipe_backpressure_is_retained_and_watermark_cannot_skip_pending_neural_evidence():
    pipeline = make_pipeline(iipe_queue_size=1)
    conventional_event = IIPEInputEvent(
        event_id="voice-event-1",
        session_id="session-1",
        candidate_id="candidate-1",
        stream_id="voice-stream",
        sequence=0,
        source_id="voice",
        event_type="voice_command",
        evidence_role="command",
        event_time_ns=40,
        source_clock_domain="host-monotonic",
        source_clock_epoch="epoch-1",
        clock_mapping_ref="clock-map-voice",
        timestamp_uncertainty_ns=2,
        feature_schema_id="voice.features.v1",
        features=tuple(0.0 for _ in range(8)),
        feature_mask=tuple(True for _ in range(8)),
        quality=(1.0, 0.0, 0.8, 1.0, 0.001),
        quality_state="valid",
        calibration_ref="voice-calibration",
        provenance_ref="voice-provenance",
        expires_at_ns=1_000_000,
    )
    assert pipeline.ingest_interaction_event(conventional_event) == "accepted"

    nira_result = pipeline.process_nira_window(
        nira_window(event_time_ns=200),
        now_ns=202,
    )
    assert nira_result.iipe_ingest_status == "backpressure"
    assert nira_result.projection_pending is True
    assert pipeline.pending_projection_count == 1

    with pytest.raises(RuntimeError, match="still awaiting IIPE ingress"):
        pipeline.advance("session-1", watermark_ns=202)
    assert pipeline.iipe_service._sessions["session-1"].last_watermark_ns == -1

    earlier = pipeline.advance("session-1", watermark_ns=100)
    assert len(earlier.iipe_result.assessments) == 1
    assert pipeline.iipe_service._sessions["session-1"].last_watermark_ns == 100

    retry = pipeline.retry_projection("session-1", "window-1", now_ns=202)
    assert retry.iipe_ingest_status == "accepted"
    assert retry.projection_pending is False
    assert pipeline.pending_projection_count == 0

    later = pipeline.advance("session-1", watermark_ns=202)
    assert len(later.iipe_result.assessments) == 1


def test_pipeline_rejects_nira_model_marked_non_interaction_eligible():
    nira_model = NIRAWindowModel(NIRAConfig(
        modality="semg",
        channel_names=("EMG1",),
        sampling_rate_hz=512.0,
        bandpass_hz=(20.0, 210.0),
        preprocessing_ref="segmented-sem-windows-v1",
        class_names=("NO_CONTROL", "word-001"),
        observed_class_ids=(1,),
        interaction_evidence_eligible=False,
        quality_feature_names=("finite_fraction", "artifact_proxy", "snr_proxy", "saturation_proxy"),
        hidden_dim=8,
        kernel_size=5,
        dilations=(1,),
    ))
    nira = NIRAInferenceService(
        model=nira_model,
        model_id="oranthra.nira.segmented-word",
        model_version="test-1",
        checkpoint_sha256="e" * 64,
    )
    vocab = {
        "source": ("UNKNOWN", "nira_semg"),
        "event_type": ("UNKNOWN", "nira_semg_window"),
        "evidence_role": ("UNKNOWN", "neural_evidence"),
        "intent": ("NO_INTENT", "window.open"),
        "target": ("NO_TARGET", "window-a"),
        "interaction_state": ("IDLE", "TARGETING"),
    }
    iipe_model = IIPEStreamModel(IIPEConfig(
        feature_dim=8,
        source_count=2,
        event_type_count=2,
        role_count=2,
        intent_count=2,
        target_count=2,
        state_count=2,
        quality_dim=5,
        time_dim=3,
        hidden_dim=8,
    ))
    iipe = IIPEStreamingService(
        model=iipe_model,
        vocabularies=vocab,
        model_id="oranthra.iipe",
        model_version="test-1",
        checkpoint_sha256="f" * 64,
    )
    with pytest.raises(ValueError, match="not approved for IIPE"):
        ORANTHRAInteractionPipeline(
            nira_services={"semg": nira},
            projectors={"semg": IdentityNIRAEmbeddingProjector(
                feature_dim=8,
                feature_schema_id="nira.sem-g.identity.v1",
            )},
            iipe_service=iipe,
            hypothesis_adapter=IIPEIntentHypothesisAdapter(
                {"window.open": IIPEIntentBinding(
                    "window.open", "Open window", "window.open"
                )},
                target_refs={"window-a": "spatial:window:a"},
            ),
            run_id="run-ineligible",
        )
