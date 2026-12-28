from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from oranthra.iipe.model import IIPEConfig, IIPEStreamModel
from oranthra.iipe.nira_adapter import NIRAIIPEFeatureAdapter
from oranthra.iipe.streaming import IIPEStreamingService
from oranthra.nira.model import NIRAConfig, NIRAWindowModel
from oranthra.nira.runtime import NIRAInferenceService, NIRAResultStatus, NIRAWindowInput


def make_nira_assessment():
    model = NIRAWindowModel(NIRAConfig(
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
    service = NIRAInferenceService(
        model=model,
        model_id="nira.eeg",
        model_version="0.1.0",
        checkpoint_sha256="c" * 64,
        device="cpu",
    )
    service.create_session(
        "session-1", calibration_ref="cal-1", started_at_ns=0
    )
    window = NIRAWindowInput(
        window_id="nira-window-1",
        session_id="session-1",
        candidate_id="candidate-1",
        source_id="visor-eeg",
        stream_id="eeg-stream",
        source_clock_domain="eeg-clock",
        source_clock_epoch="epoch-1",
        clock_mapping_ref="clock-map-1",
        sequence=3,
        event_time_ns=100,
        timestamp_uncertainty_ns=2,
        expires_at_ns=1_000_000,
        modality="eeg",
        channel_names=("C3", "Cz", "C4"),
        sampling_rate_hz=250.0,
        preprocessing_ref="eeg-preprocess-v1",
        calibration_ref="cal-1",
        provenance_ref="protected-recording-1",
        quality_state="valid",
        quality_feature_names=("finite_fraction", "artifact_proxy", "snr_proxy", "saturation_proxy"),
        signal=torch.randn(3, 64),
        channel_mask=(True, True, True),
        sample_mask=tuple(True for _ in range(64)),
        quality=(0.99, 0.01, 0.8, 0.0),
    )
    result = service.process_window(window, now_ns=102)
    assert result.status is NIRAResultStatus.SHADOW_ASSESSMENT
    return result.assessment


def test_nira_adapter_emits_only_neural_evidence_with_provenance():
    assessment = make_nira_assessment()
    bridge = NIRAIIPEFeatureAdapter(
        source_label="nira_eeg",
        event_type_label="nira_signal_window",
        feature_schema_id="nira-to-iipe.eeg-projection.v1",
        feature_dim=4,
    )
    event = bridge.adapt(
        assessment,
        projected_features=(0.1, 0.2, 0.3, 0.4),
        feature_mask=(True, True, True, True),
    )
    assert event.evidence_role == "neural_evidence"
    assert event.candidate_id == "candidate-1"
    assert event.sequence == 3
    assert event.clock_mapping_ref == "clock-map-1"
    assert event.calibration_ref == "cal-1"
    assert event.provenance_ref == "protected-recording-1"
    assert event.features == (0.1, 0.2, 0.3, 0.4)
    assert event.quality_schema_id.startswith("oranthra.nira.eeg.quality.")
    assert event.quality_feature_names == (
        "finite_fraction", "artifact_proxy", "snr_proxy", "saturation_proxy"
    )


def test_nira_adapter_masks_invalid_dimensions_without_zero_value_ambiguity():
    bridge = NIRAIIPEFeatureAdapter(
        source_label="nira_eeg",
        event_type_label="nira_signal_window",
        feature_schema_id="nira-to-iipe.eeg-projection.v1",
        feature_dim=3,
    )
    event = bridge.adapt(
        make_nira_assessment(),
        projected_features=(0.1, 999.0, 0.3),
        feature_mask=(True, False, True),
    )
    assert event.features == (0.1, 0.0, 0.3)
    assert event.feature_mask == (True, False, True)


def test_nira_adapter_rejects_unversioned_dimensions_or_invalid_projection():
    assessment = make_nira_assessment()
    bridge = NIRAIIPEFeatureAdapter(
        source_label="nira_eeg",
        event_type_label="nira_signal_window",
        feature_schema_id="nira-to-iipe.eeg-projection.v1",
        feature_dim=3,
    )
    with pytest.raises(ValueError, match="feature_dim"):
        bridge.adapt(
            assessment,
            projected_features=(0.1, 0.2),
            feature_mask=(True, True),
        )
    with pytest.raises(ValueError, match="at least one"):
        bridge.adapt(
            assessment,
            projected_features=(0.1, 0.2, 0.3),
            feature_mask=(False, False, False),
        )
    with pytest.raises(ValueError, match="finite"):
        bridge.adapt(
            assessment,
            projected_features=(0.1, float("nan"), 0.3),
            feature_mask=(True, True, True),
        )


def test_nira_neural_evidence_enters_iipe_stream_without_becoming_command():
    assessment = make_nira_assessment()
    bridge = NIRAIIPEFeatureAdapter(
        source_label="nira_eeg",
        event_type_label="nira_signal_window",
        feature_schema_id="nira-to-iipe.eeg-projection.v1",
        feature_dim=4,
    )
    event = bridge.adapt(
        assessment,
        projected_features=(0.1, 0.2, 0.3, 0.4),
        feature_mask=(True, True, True, True),
    )
    vocab = {
        "source": ("UNKNOWN", "nira_eeg"),
        "event_type": ("UNKNOWN", "nira_signal_window"),
        "evidence_role": ("UNKNOWN", "neural_evidence"),
        "intent": ("NO_INTENT", "window.open"),
        "target": ("NO_TARGET", "window-a"),
        "interaction_state": ("IDLE", "TARGETING"),
    }
    model = IIPEStreamModel(IIPEConfig(
        feature_dim=4,
        source_count=2,
        event_type_count=2,
        role_count=2,
        intent_count=2,
        target_count=2,
        state_count=2,
        quality_dim=5,
        time_dim=3,
        hidden_dim=8,
        dropout=0.0,
    ))
    iipe = IIPEStreamingService(
        model=model,
        vocabularies=vocab,
        model_id="oranthra.iipe",
        model_version="test-1",
        checkpoint_sha256="d" * 64,
        max_event_age_ns=1_000_000,
        max_clock_uncertainty_ns=10,
    )
    iipe.create_session("session-1", started_at_ns=0)
    assert event.evidence_role == "neural_evidence"
    assert iipe.ingest(event) == "accepted"
    result = iipe.advance("session-1", watermark_ns=102)
    assert len(result.assessments) == 1
    assert result.assessments[0].candidate_id == "candidate-1"
    assert result.assessments[0].authority == "none"


def test_nira_adapter_rejects_segmented_task_model_not_eligible_for_interaction():
    model = NIRAWindowModel(NIRAConfig(
        modality="semg",
        channel_names=("EMG1", "EMG2"),
        sampling_rate_hz=512.0,
        bandpass_hz=(20.0, 210.0),
        preprocessing_ref="segmented-sem-windows-v1",
        class_names=("NO_CONTROL", "word-001", "word-002"),
        observed_class_ids=(1, 2),
        quality_feature_names=("finite_fraction", "artifact_proxy", "snr_proxy", "saturation_proxy"),
        interaction_evidence_eligible=False,
        hidden_dim=8,
        kernel_size=5,
        dilations=(1,),
    ))
    service = NIRAInferenceService(
        model=model,
        model_id="nira.segmented.word",
        model_version="test-1",
        checkpoint_sha256="f" * 64,
    )
    service.create_session(
        "session-1", calibration_ref="cal-1", started_at_ns=0
    )
    window = NIRAWindowInput(
        window_id="semg-window-1",
        session_id="session-1",
        candidate_id="candidate-1",
        source_id="test-sem",
        stream_id="semg-stream",
        source_clock_domain="semg-clock",
        source_clock_epoch="epoch-1",
        clock_mapping_ref="clock-map-1",
        sequence=0,
        event_time_ns=100,
        timestamp_uncertainty_ns=2,
        expires_at_ns=1_000_000,
        modality="semg",
        channel_names=("EMG1", "EMG2"),
        sampling_rate_hz=512.0,
        preprocessing_ref="segmented-sem-windows-v1",
        calibration_ref="cal-1",
        provenance_ref="protected-recording-1",
        quality_state="valid",
        quality_feature_names=("finite_fraction", "artifact_proxy", "snr_proxy", "saturation_proxy"),
        signal=torch.randn(2, 128),
        channel_mask=(True, True),
        sample_mask=tuple(True for _ in range(128)),
        quality=(1.0, 0.0, 0.01, 0.0),
    )
    result = service.process_window(window, now_ns=102)
    assert result.assessment.interaction_evidence_eligible is False
    bridge = NIRAIIPEFeatureAdapter(
        source_label="nira_semg",
        event_type_label="nira_semg_window",
        feature_schema_id="nira-to-iipe.sem-g-projection.v1",
        feature_dim=3,
    )
    with pytest.raises(ValueError, match="not approved as IIPE"):
        bridge.adapt(
            result.assessment,
            projected_features=(0.1, 0.2, 0.3),
            feature_mask=(True, True, True),
        )
