from __future__ import annotations
import pytest
torch=pytest.importorskip("torch")

from oranthra.coupling import TaskCapsule
from oranthra.os_layer import CommandAuthority,EventIngress,OranthraOSLayer
from oranthra.os_runtime import ORANTHRAOSRuntime
from oranthra.rt_jepa_wsm.adapter import RTJEPAWSMModelAdapter
from oranthra.rt_jepa_wsm.contracts import (
    CanonicalSourceKind,CanonicalWorldUpdate,Modality,ObservationKind,
    ObservationPacket,QualityValue,
)
from oranthra.rt_jepa_wsm.model import RTJEPAWSM,RTJEPAWSMConfig
from synthetic_spatial import make_synthetic_spatial_batch


def make_os_runtime():
    devices=type("DeviceRegistryStub",(),{"resolve":lambda *args,**kwargs:None})()
    layer=OranthraOSLayer(EventIngress(capacity=16),devices,CommandAuthority(audit_journal=None))
    return ORANTHRAOSRuntime(os_layer=layer)


def test_os_runtime_owns_canonical_and_predictive_paths_separately():
    os_runtime=make_os_runtime()
    snapshot=os_runtime.apply_canonical_world_update(
        CanonicalWorldUpdate(
            update_id="seed-1",subject_id="world:desk",state_vector=(0.0,0.0,0.0,0.0),
            event_time_ns=900,source_kind=CanonicalSourceKind.DIRECT_OBSERVATION,
            evidence_refs=("obs:1","obs:2"),calibration_refs=("cal:1",),topology_epoch=2,
        ),
        expected_version=0,now_ns=910,
    )
    batch=make_synthetic_spatial_batch(episodes=1,horizon=5,seed=93,max_horizons=2)
    model=RTJEPAWSM(RTJEPAWSMConfig(
        modality_dims={"vision":4,"gaze":2,"imu":2,"gesture":2,"optical":2},
        action_dim=2,quality_dim=4,time_feature_dim=2,latent_dim=12,
        memory_dim=16,width=24,max_horizons=2,observation_classes=4,
        successor_state_classes=4,
    ))
    adapter=RTJEPAWSMModelAdapter(
        model,model_id="rt-jepa-wsm",model_version="0.1-test",checkpoint_sha256="b"*64,
    )
    event_times={name:(100,200,300,400,500,600) for name in model.modalities}
    uncertainty={name:(1,1,1,1,1,1) for name in model.modalities}
    prediction,admission=os_runtime.predict_world_state(
        adapter,subject_id="world:desk",now_ns=1000,
        episode_id="ep-os-1",valid_until_ns=2_000_000_000,
        modalities=batch.modalities,valid_masks=batch.valid_masks,
        quality_features=batch.quality_features,time_features=batch.time_features,
        past_actions=batch.past_actions,
        candidate_action_sequences=torch.zeros(1,2,2),
        horizon_ns=(40_000_000,80_000_000),
        context_evidence_refs=("obs:1","obs:2"),
        context_event_times_ns=event_times,
        context_event_uncertainty_ns=uncertainty,
        action_condition_refs=("counterfactual:handoff-plan",),
    )
    assert admission.accepted
    assert prediction.canonical_state_version==snapshot.version
    assert os_runtime.predictive_runtime.canonical.snapshot("world:desk").version==1

    packet=ObservationPacket(
        event_id="obs-gaze-1",episode_id="ep-os-1",stream_id="visor-gaze",
        source_id="visor",sequence=0,modality=Modality.GAZE,
        source_clock_domain="visor-clock",source_epoch="epoch-1",
        event_time_ns=950,timestamp_uncertainty_ns=1,arrival_time_ns=960,
        observation_kind=ObservationKind.MEASURED,feature_schema_id="gaze.v1",
        feature_values=(0.2,0.1),feature_mask=(True,True),
        quality_metrics=(QualityValue("valid_fraction",0.98,"ratio"),),
        calibration_ref="cal:1",provenance_ref="prov:gaze",payload_ref="protected:gaze",
    )
    assert os_runtime.submit_predictive_observation(packet,now_ns=970).status.value=="accepted"
    drained=os_runtime.drain_predictive_inputs(watermark_ns=950)
    assert len(drained)==0
    drained=os_runtime.drain_predictive_inputs(watermark_ns=951)
    assert len(drained)==1
