from __future__ import annotations

import pytest
torch=pytest.importorskip("torch")

from oranthra.rt_jepa_wsm.adapter import RTJEPAWSMModelAdapter
from oranthra.rt_jepa_wsm.contracts import (
    CanonicalSourceKind,CanonicalWorldStateStore,CanonicalWorldUpdate,
)
from oranthra.rt_jepa_wsm.model import RTJEPAWSM,RTJEPAWSMConfig
from oranthra.rt_jepa_wsm.runtime import RTJEPAWSMRuntime
from synthetic_spatial import make_synthetic_spatial_batch


def make_components():
    batch=make_synthetic_spatial_batch(episodes=1,horizon=5,seed=91,max_horizons=2)
    config=RTJEPAWSMConfig(
        modality_dims={"vision":4,"gaze":2,"imu":2,"gesture":2,"optical":2},
        action_dim=2,quality_dim=4,time_feature_dim=2,latent_dim=12,
        memory_dim=16,width=24,max_horizons=2,
        observation_classes=4,successor_state_classes=4,
    )
    model=RTJEPAWSM(config)
    adapter=RTJEPAWSMModelAdapter(
        model,model_id="rt-jepa-wsm-test",model_version="test-1",
        checkpoint_sha256="a"*64,
    )
    canonical=CanonicalWorldStateStore()
    snapshot=canonical.apply(
        CanonicalWorldUpdate(
            update_id="seed-1",subject_id="world-1",state_vector=(0.0,0.0,0.0,0.0),
            event_time_ns=900,source_kind=CanonicalSourceKind.DIRECT_OBSERVATION,
            evidence_refs=("evidence:1","evidence:2"),
            calibration_refs=("cal:1",),topology_epoch=3,
        ),
        expected_version=0,
    )
    runtime=RTJEPAWSMRuntime(canonical_store=canonical)
    times={name:(100,200,300,400,500,600) for name in model.modalities}
    uncertainty={name:(1,1,1,1,1,1) for name in model.modalities}
    inputs={
        "episode_id":"ep-1",
        "valid_until_ns":2_000_000_000,
        "modalities":batch.modalities,
        "valid_masks":batch.valid_masks,
        "quality_features":batch.quality_features,
        "time_features":batch.time_features,
        "past_actions":batch.past_actions,
        "candidate_action_sequences":torch.zeros(1,2,2),
        "horizon_ns":(40_000_000,80_000_000),
        "context_evidence_refs":("evidence:1","evidence:2"),
        "context_event_times_ns":times,
        "context_event_uncertainty_ns":uncertainty,
        "action_condition_refs":("counterfactual:plan-1",),
    }
    return runtime,adapter,snapshot,inputs


def test_predictor_adapter_emits_horizons_tied_to_canonical_snapshot():
    runtime,adapter,snapshot,inputs=make_components()
    prediction,admission=runtime.predict_and_admit(
        adapter,subject_id="world-1",now_ns=1000,**inputs,
    )
    assert admission.accepted is True
    assert prediction.canonical_state_version==snapshot.version
    assert prediction.topology_epoch==snapshot.topology_epoch
    assert tuple(x.horizon_ns for x in prediction.horizons)==(40_000_000,80_000_000)
    assert all(x.joint_outcome is not None for x in prediction.horizons)
    assert runtime.canonical.snapshot("world-1").version==1
    assert runtime.predictions.get(prediction.prediction_id)==prediction


def test_predictor_rejects_future_or_clock_ambiguous_context():
    runtime,adapter,snapshot,inputs=make_components()
    times=dict(inputs["context_event_times_ns"])
    times["vision"]=(100,200,300,400,500,1000)
    uncertainty=dict(inputs["context_event_uncertainty_ns"])
    uncertainty["vision"]=(1,1,1,1,1,2)
    inputs["context_event_times_ns"]=times
    inputs["context_event_uncertainty_ns"]=uncertainty
    with pytest.raises(ValueError,match="future or clock-ambiguous"):
        adapter.predict_from_snapshot(snapshot,generated_at_ns=1000,**inputs)


def test_runtime_rejects_prediction_with_unregistered_context_evidence():
    runtime,adapter,snapshot,inputs=make_components()
    inputs["context_evidence_refs"]=("evidence:not-in-snapshot",)
    prediction=adapter.predict_from_snapshot(snapshot,generated_at_ns=1000,**inputs)
    admission=runtime.admit_prediction(prediction,now_ns=1000)
    assert admission.accepted is False
    assert "not present in canonical snapshot" in admission.reason
    assert runtime.canonical.snapshot("world-1").version==1


def test_runtime_rejects_forecast_from_stale_canonical_version():
    runtime,adapter,snapshot,inputs=make_components()
    prediction=adapter.predict_from_snapshot(snapshot,generated_at_ns=1000,**inputs)
    runtime.canonical.apply(
        CanonicalWorldUpdate(
            update_id="seed-2",subject_id="world-1",state_vector=(0.1,0.0,0.0,0.0),
            event_time_ns=950,source_kind=CanonicalSourceKind.MEASURED_STATE_ESTIMATE,
            evidence_refs=("evidence:3",),calibration_refs=("cal:1",),topology_epoch=3,
        ),
        expected_version=1,
    )
    admission=runtime.admit_prediction(prediction,now_ns=1000)
    assert admission.accepted is False
    assert "stale canonical state version" in admission.reason
