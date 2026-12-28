from __future__ import annotations
import pytest
torch=pytest.importorskip("torch")

from oranthra.os_layer import CommandAuthority,EventIngress,OranthraOSLayer
from oranthra.os_runtime import ORANTHRAOSRuntime
from oranthra.rt_jepa_wsm.contracts import (
    CanonicalSourceKind,CanonicalWorldUpdate,Modality,ObservationKind,
    ObservationPacket,QualityValue,
)
from oranthra.rt_jepa_wsm.model import RTJEPAWSM,RTJEPAWSMConfig
from oranthra.rt_jepa_wsm.runtime import RTJEPAWSMRuntime
from oranthra.rt_jepa_wsm.streaming import RTJEPAStreamingService,TickStatus


DIMS={"vision":4,"gaze":2,"imu":2,"gesture":2,"optical":2}
MODS={
    "vision":Modality.VISION,"gaze":Modality.GAZE,"imu":Modality.IMU,
    "gesture":Modality.GESTURE,"optical":Modality.OPTICAL,
}


def packet(name,values):
    return ObservationPacket(
        event_id=f"ev:{name}",episode_id="ws-session",stream_id=f"stream:{name}",
        source_id=f"device:{name}",sequence=0,modality=MODS[name],
        source_clock_domain=f"{name}-clock",source_epoch="epoch-1",
        event_time_ns=100,timestamp_uncertainty_ns=1,arrival_time_ns=102,
        observation_kind=ObservationKind.MEASURED,feature_schema_id=f"{name}.v1",
        feature_values=values,feature_mask=tuple(True for _ in values),
        quality_metrics=(QualityValue("valid_fraction",1.0,"ratio"),),
        calibration_ref=f"cal:{name}",provenance_ref=f"prov:{name}",
        payload_ref=f"protected:{name}",
    )


def test_oranthra_os_root_exposes_streaming_wsm_as_an_optional_service():
    predictive=RTJEPAWSMRuntime()
    model=RTJEPAWSM(RTJEPAWSMConfig(
        modality_dims=DIMS,action_dim=2,quality_dim=4,time_feature_dim=2,
        latent_dim=12,memory_dim=16,width=24,max_horizons=2,
        observation_classes=4,successor_state_classes=4,
    ))
    service=RTJEPAStreamingService(
        model=model,runtime=predictive,
        feature_schema_ids={k:f"{k}.v1" for k in DIMS},
        model_id="rt-jepa-os",model_version="test-1",checkpoint_sha256="d"*64,
    )
    devices=type("DeviceRegistryStub",(),{"resolve":lambda *args,**kwargs:None})()
    layer=OranthraOSLayer(EventIngress(capacity=32),devices,CommandAuthority(audit_journal=None))
    os_runtime=ORANTHRAOSRuntime(
        os_layer=layer,predictive_runtime=predictive,streaming_wsm_service=service,
    )
    os_runtime.create_wsm_session("ws-session","world:workspace")
    refs=[]
    for name,values in {
        "vision":(0.1,0.2,0.0,0.0),"gaze":(0.1,0.2),
        "imu":(0.0,0.0),"gesture":(0.0,0.0),"optical":(0.1,0.2),
    }.items():
        item=packet(name,values)
        refs.extend((item.event_id,item.provenance_ref))
        assert os_runtime.submit_wsm_observation(item,now_ns=110).status.value=="accepted"
    os_runtime.apply_canonical_world_update(
        CanonicalWorldUpdate(
            update_id="ws-world-seed",subject_id="world:workspace",
            state_vector=(0.0,0.0,0.0,0.0),event_time_ns=90,
            source_kind=CanonicalSourceKind.DIRECT_OBSERVATION,
            evidence_refs=tuple(refs),calibration_refs=tuple(f"cal:{k}" for k in DIMS),
            topology_epoch=1,
        ),
        expected_version=0,now_ns=95,
    )
    result=os_runtime.advance_wsm_session(
        "ws-session",watermark_ns=102,
        candidate_action_sequences=torch.zeros(1,2,2),
        candidate_action_refs=("candidate:place-window",),
        horizon_ns=(40_000_000,80_000_000),
    )
    assert result.status is TickStatus.PREDICTED
    assert result.prediction.canonical_state_version==1
    assert predictive.canonical.snapshot("world:workspace").version==1
