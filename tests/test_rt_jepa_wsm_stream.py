from __future__ import annotations
from oranthra.rt_jepa_wsm.contracts import (
    Modality, ObservationKind, ObservationPacket, QualityValue,
)
from oranthra.rt_jepa_wsm.stream import CausalStreamBuffer, StreamStatus


def packet(seq, time, *, epoch="clock-1", event_id=None):
    return ObservationPacket(
        event_id=event_id or f"e{seq}",episode_id="ep",stream_id="camera",
        source_id="cam",sequence=seq,modality=Modality.VISION,
        source_clock_domain="cam-clock",source_epoch=epoch,event_time_ns=time,
        timestamp_uncertainty_ns=1,arrival_time_ns=time+3,
        observation_kind=ObservationKind.MEASURED,feature_schema_id="vision.v1",
        feature_values=(0.1,0.2),feature_mask=(True,True),
        quality_metrics=(QualityValue("valid_fraction",1.0,"ratio"),),
        calibration_ref="cal-1",provenance_ref="p",payload_ref="protected",
    )


def test_stream_rejects_out_of_order_sequence_and_time():
    stream=CausalStreamBuffer()
    assert stream.publish(packet(2,100),now_ns=110).status is StreamStatus.ACCEPTED
    assert stream.publish(packet(2,110,event_id="duplicate-seq"),now_ns=120).status is StreamStatus.OUT_OF_ORDER_SEQUENCE
    assert stream.publish(packet(3,90,event_id="old-time"),now_ns=120).status is StreamStatus.OUT_OF_ORDER_TIME


def test_stream_epoch_change_requires_explicit_reset():
    stream=CausalStreamBuffer()
    stream.publish(packet(0,100),now_ns=110)
    assert stream.publish(packet(0,110,epoch="clock-2",event_id="new-epoch"),now_ns=120).status is StreamStatus.EPOCH_MISMATCH
    stream.reset_stream_epoch("camera","clock-2",first_sequence=0)
    assert stream.publish(packet(0,110,epoch="clock-2",event_id="new-epoch"),now_ns=120).status is StreamStatus.ACCEPTED


def test_stream_backpressure_is_explicit_and_does_not_overwrite():
    stream=CausalStreamBuffer(capacity=1)
    assert stream.publish(packet(0,100),now_ns=110).status is StreamStatus.ACCEPTED
    assert stream.publish(packet(1,110),now_ns=120).status is StreamStatus.BACKPRESSURE
    assert stream.depth==1


def test_drain_watermark_respects_timestamp_uncertainty():
    stream=CausalStreamBuffer()
    stream.publish(packet(0,100),now_ns=110)
    assert stream.drain_until(100)==()
    assert len(stream.drain_until(101))==1


def test_future_and_stale_events_are_rejected():
    stream=CausalStreamBuffer(max_age_ns=50,max_future_skew_ns=2)
    assert stream.publish(packet(0,200),now_ns=100).status is StreamStatus.FUTURE
    assert stream.publish(packet(0,10),now_ns=100).status is StreamStatus.STALE
