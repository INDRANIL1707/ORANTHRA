from __future__ import annotations
import pytest
torch=pytest.importorskip("torch")

from oranthra.rt_jepa_wsm.contracts import (
    ActionKind,ActionRecord,CanonicalSourceKind,CanonicalWorldUpdate,
    Modality,ObservationKind,ObservationPacket,QualityValue,
)
from oranthra.rt_jepa_wsm.model import RTJEPAWSM,RTJEPAWSMConfig
from oranthra.rt_jepa_wsm.runtime import RTJEPAWSMRuntime
from oranthra.rt_jepa_wsm.streaming import RTJEPAStreamingService,TickStatus


DIMS={"vision":4,"gaze":2,"imu":2,"gesture":2,"optical":2}
MODALITIES={
    "vision":Modality.VISION,"gaze":Modality.GAZE,"imu":Modality.IMU,
    "gesture":Modality.GESTURE,"optical":Modality.OPTICAL,
}


def make_service(**overrides):
    model=RTJEPAWSM(RTJEPAWSMConfig(
        modality_dims=DIMS,action_dim=2,quality_dim=4,time_feature_dim=2,
        latent_dim=12,memory_dim=16,width=24,max_horizons=3,
        observation_classes=4,successor_state_classes=4,
    ))
    options=dict(
        model=model,runtime=RTJEPAWSMRuntime(),
        feature_schema_ids={name:f"{name}.features.v1" for name in DIMS},
        model_id="rt-jepa-stream-test",model_version="test-1",
        checkpoint_sha256="c"*64,max_modality_age_ns=100_000_000,
        max_cross_modal_skew_ns=10_000_000,
    )
    options.update(overrides)
    service=RTJEPAStreamingService(**options)
    return service


def packet(name, values, seq=0, time_ns=100):
    return ObservationPacket(
        event_id=f"event:{name}:{seq}",episode_id="session-1",
        stream_id=f"stream:{name}",source_id=f"device:{name}",sequence=seq,
        modality=MODALITIES[name],source_clock_domain=f"{name}-clock",
        source_epoch="epoch-1",event_time_ns=time_ns,timestamp_uncertainty_ns=1,
        arrival_time_ns=time_ns+2,observation_kind=ObservationKind.MEASURED,
        feature_schema_id=f"{name}.features.v1",feature_values=tuple(values),
        feature_mask=tuple(True for _ in values),
        quality_metrics=(QualityValue("valid_fraction",1.0,"ratio"),),
        calibration_ref=f"cal:{name}",provenance_ref=f"prov:{name}",
        payload_ref=f"protected:{name}",
    )


def populate(service, *, now_ns=110):
    refs=[]
    for name,values in {
        "vision":(0.1,0.2,0.0,0.0),"gaze":(0.1,0.2),
        "imu":(0.0,0.0),"gesture":(0.0,0.0),"optical":(0.1,0.2),
    }.items():
        packet_value=packet(name,values)
        assert service.submit_observation(packet_value,now_ns=now_ns).status.value=="accepted"
        refs.extend((packet_value.event_id,packet_value.provenance_ref))
    service.runtime.canonical.apply(
        CanonicalWorldUpdate(
            update_id="canonical-seed",subject_id="world:visor",
            state_vector=(0.0,0.0,0.0,0.0),event_time_ns=90,
            source_kind=CanonicalSourceKind.DIRECT_OBSERVATION,
            evidence_refs=tuple(refs),calibration_refs=tuple(f"cal:{n}" for n in DIMS),
            topology_epoch=1,
        ),
        expected_version=0,
    )


def test_streaming_service_updates_recurrent_memory_and_emits_prediction():
    service=make_service()
    populate(service)
    service.create_session("session-1","world:visor")
    result=service.advance(
        "session-1",watermark_ns=102,
        candidate_action_sequences=torch.zeros(1,3,2),
        candidate_action_refs=("candidate:spatial-select",),
        horizon_ns=(40_000_000,80_000_000,120_000_000),
    )
    assert result.status is TickStatus.PREDICTED
    assert len(result.prediction.horizons)==3
    assert result.prediction.canonical_state_version==1
    assert service.runtime.canonical.snapshot("world:visor").version==1
    assert service._sessions["session-1"].last_tick_ns==100


def test_streaming_service_checks_freshness_and_cross_modal_skew():
    service=make_service(max_modality_age_ns=20,max_cross_modal_skew_ns=5)
    service.create_session("session-1","world:visor")
    service.submit_observation(packet("vision",(0.1,0.2,0.0,0.0),time_ns=100),now_ns=110)
    service.submit_observation(packet("gaze",(0.1,0.2),time_ns=90),now_ns=110)
    # The production path drains causal records before assembly. Exercise
    # that same ordering here instead of reading an empty assembler directly.
    pending=service.runtime.drain_causal_inputs(110,max_items=16)
    for record in pending:
        service.assembler.ingest(record)
    frame=service.assembler.assemble(as_of_ns=110,episode_id="session-1")
    assert frame is not None
    assert frame.anchor_time_ns==100
    assert frame.valid_masks["vision"].item() is True
    assert frame.valid_masks["gaze"].item() is False


def test_candidate_counterfactual_action_is_not_admitted_as_executed_history():
    service=make_service()
    candidate=ActionRecord(
        action_id="candidate-1",episode_id="session-1",sequence=1,
        action_kind=ActionKind.CANDIDATE_COUNTERFACTUAL,action_schema_id="interaction.action.v1",
        action_values=(0.1,0.2),created_at_ns=100,valid_until_ns=500,
    )
    with pytest.raises(ValueError,match="counterfactual candidate"):
        service.submit_action(candidate,now_ns=110)


def test_streaming_service_checks_action_schema_and_dimension():
    service=make_service()
    action=ActionRecord(
        action_id="executed-1",episode_id="session-1",sequence=1,
        action_kind=ActionKind.EXECUTED,action_schema_id="wrong.schema",
        action_values=(0.1,0.2),created_at_ns=100,valid_until_ns=500,
        execution_receipt_ref="receipt:1",executed_at_ns=110,
    )
    with pytest.raises(ValueError,match="action schema"):
        service.submit_action(action,now_ns=120)
