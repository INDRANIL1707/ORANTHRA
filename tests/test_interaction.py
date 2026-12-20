from __future__ import annotations

import pytest

from oranthra.interaction import (
    AdapterStatus, ClockCalibration, ConventionalInputAdapter, CoordinateTransform,
    GestureInputAdapter, IngressStatus, InteractionIngress, InteractionKind,
    InteractionObservation, InteractionSource, RawInteractionEvent,
)


def clock(*, domain="device-clock", offset=10_000, uncertainty=100, version="clock-v1", start=0, end=None):
    return ClockCalibration(domain, offset, uncertainty, version, start, end)


def raw(event_id="e1", stream="s1", device="dev1", seq=0, ts=1_000,
        domain="device-clock", kind=InteractionKind.PINCH, **kwargs):
    return RawInteractionEvent(event_id, stream, device, seq, ts, domain, kind, **kwargs)


def make_observation(event_id, stream="s", seq=0, time_ns=1000, uncertainty=0,
                     source=InteractionSource.GIE, kind=InteractionKind.PINCH):
    return InteractionObservation(event_id, stream, "dev", seq, source, kind, time_ns, uncertainty,
                                  "clock-v1", "coord-v1", "world", 0.9)


def rigid_transform():
    return CoordinateTransform("imu", "world", (
        (0.0, -1.0, 0.0, 1.0), (1.0, 0.0, 0.0, 2.0),
        (0.0, 0.0, 1.0, 3.0), (0.0, 0.0, 0.0, 1.0),
    ), "rigid-v1", 0.01)


def test_clock_calibration_maps_host_time_with_uncertainty():
    assert clock(offset=50_000, uncertainty=250).map_timestamp(2_000, "device-clock") == (52_000, 250)


def test_clock_calibration_rejects_domain_mismatch_and_invalid_range():
    c = clock(start=100, end=200)
    with pytest.raises(ValueError):
        c.map_timestamp(150, "host-monotonic")
    with pytest.raises(ValueError):
        c.map_timestamp(99, "device-clock")
    with pytest.raises(ValueError):
        c.map_timestamp(201, "device-clock")


def test_coordinate_transform_validates_rigid_matrix_and_maps_points_vectors():
    t = rigid_transform()
    assert t.apply_point(2, 3, 4) == pytest.approx((-2, 4, 7))
    assert t.apply_vector(2, 3) == pytest.approx((-3, 2, 0))
    with pytest.raises(ValueError):
        CoordinateTransform("a", "b", (
            (2, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)
        ), "bad")


def test_gesture_adapter_maps_clock_and_transforms_coordinates():
    adapter = GestureInputAdapter(clock(), rigid_transform())
    result = adapter.adapt(raw(kind=InteractionKind.PINCH, coordinate_frame="imu",
                               gesture_label="pinch", confidence=0.8, x=2, y=3, z=4, dx=2, dy=3))
    assert result.status is AdapterStatus.ACCEPTED
    obs = result.observation
    assert obs is not None and obs.source is InteractionSource.GIE
    assert obs.event_time_ns == 11_000 and obs.timestamp_uncertainty_ns == 100
    assert (obs.x, obs.y, obs.z) == pytest.approx((-2, 4, 7))
    assert (obs.dx, obs.dy) == pytest.approx((-3, 2))
    assert obs.coordinate_frame == "world" and obs.coordinate_calibration_version == "rigid-v1"


def test_gesture_adapter_checks_kind_clock_uncertainty_and_frame():
    adapter = GestureInputAdapter(clock(), rigid_transform(), max_clock_uncertainty_ns=50)
    assert adapter.adapt(raw(kind=InteractionKind.KEY_DOWN)).status is AdapterStatus.INVALID
    assert adapter.adapt(raw(domain="other")).status is AdapterStatus.CLOCK_MISMATCH
    assert adapter.adapt(raw()).status is AdapterStatus.CLOCK_UNCERTAIN
    assert GestureInputAdapter(clock(), rigid_transform()).adapt(
        raw(coordinate_frame="camera", x=1, y=2, z=3)).status is AdapterStatus.INVALID


def test_conventional_input_uses_key_codes_not_raw_text():
    adapter = ConventionalInputAdapter(clock(domain="host-monotonic", offset=0, uncertainty=50))
    ok = raw(domain="host-monotonic", kind=InteractionKind.KEY_DOWN, key_code="KEY_ENTER")
    assert adapter.adapt(ok).status is AdapterStatus.ACCEPTED
    bad = raw(event_id="e2", seq=1, domain="host-monotonic", kind=InteractionKind.KEY_DOWN, key_code="hello world")
    assert adapter.adapt(bad).status is AdapterStatus.INVALID


def test_conventional_pointer_requires_screen_frame():
    adapter = ConventionalInputAdapter(clock(domain="host-monotonic", offset=0, uncertainty=10))
    assert adapter.adapt(raw(domain="host-monotonic", kind=InteractionKind.POINTER_MOVE, x=10, y=20)).status is AdapterStatus.INVALID
    ok = raw(event_id="pointer", seq=1, domain="host-monotonic", kind=InteractionKind.POINTER_MOVE,
             x=10, y=20, coordinate_frame="screen:primary")
    result = adapter.adapt(ok)
    assert result.status is AdapterStatus.ACCEPTED
    assert result.observation.coordinate_frame == "screen:primary"


def test_raw_event_rejects_nonfinite_and_incomplete_vectors():
    with pytest.raises(ValueError):
        raw(confidence=float("nan"))
    with pytest.raises(ValueError):
        raw(x=1.0)
    with pytest.raises(ValueError):
        raw(dx=1.0)


def test_ingress_deduplicates_counts_sequence_gaps_and_reordering():
    bus = InteractionIngress(max_pending_events=16, max_pending_per_stream=8,
                             max_streams=2, max_recent_events=4, max_sequence_reorder=3)
    assert bus.publish(make_observation("e0", seq=10, time_ns=100)) is IngressStatus.ACCEPTED
    assert bus.publish(make_observation("e0", seq=10, time_ns=100)) is IngressStatus.DUPLICATE
    assert bus.publish(make_observation("e3", seq=13, time_ns=300)) is IngressStatus.ACCEPTED
    assert bus.sequence_gap_count == 2
    assert bus.publish(make_observation("e2", seq=12, time_ns=200)) is IngressStatus.ACCEPTED
    assert bus.out_of_order_sequence_count == 1
    assert bus.publish(make_observation("stale", seq=7, time_ns=400)) is IngressStatus.STALE_SEQUENCE


def test_ingress_bounds_per_stream_global_events_and_active_streams():
    bus = InteractionIngress(max_pending_events=3, max_pending_per_stream=2, max_streams=2, max_recent_events=4)
    assert bus.publish(make_observation("a1", "a", 0, 10)) is IngressStatus.ACCEPTED
    assert bus.publish(make_observation("a2", "a", 1, 20)) is IngressStatus.ACCEPTED
    assert bus.publish(make_observation("a3", "a", 2, 30)) is IngressStatus.BACKPRESSURE
    assert bus.publish(make_observation("b1", "b", 0, 40)) is IngressStatus.ACCEPTED
    assert bus.publish(make_observation("c1", "c", 0, 50)) is IngressStatus.BACKPRESSURE
    assert bus.pending_count == 3 and bus.snapshot()["active_streams"] == 2


def test_watermark_waits_for_uncertainty_and_sorts_by_event_time():
    bus = InteractionIngress()
    assert bus.publish(make_observation("later", seq=2, time_ns=200, uncertainty=20)) is IngressStatus.ACCEPTED
    assert bus.publish(make_observation("earlier", stream="other", seq=0, time_ns=100, uncertainty=10)) is IngressStatus.ACCEPTED
    assert bus.drain_ready(105) == []
    ready = bus.drain_ready(220)
    assert [x.event_id for x in ready] == ["earlier", "later"]


def test_ingress_rejects_events_behind_committed_watermark():
    bus = InteractionIngress()
    assert bus.drain_ready(100) == []
    assert bus.publish(make_observation("late", time_ns=100)) is IngressStatus.LATE_EVENT
    assert bus.snapshot()["late_events"] == 1


def test_watermark_is_monotonic_and_close_requires_empty_stream():
    bus = InteractionIngress()
    bus.publish(make_observation("x", time_ns=100))
    with pytest.raises(ValueError):
        bus.close_stream("s")
    assert len(bus.drain_ready(100)) == 1
    bus.close_stream("s")
    assert bus.snapshot()["active_streams"] == 0
    with pytest.raises(ValueError):
        bus.drain_ready(99)


def test_replay_history_is_bounded_and_close_releases_stream_state():
    bus = InteractionIngress(max_pending_events=32, max_pending_per_stream=16,
                             max_streams=2, max_recent_events=3)
    for n in range(6):
        assert bus.publish(make_observation(f"event-{n}", seq=n, time_ns=10+n)) is IngressStatus.ACCEPTED
        bus.drain_ready(10+n)
        assert len(bus._event_history) <= 3
        assert len(bus._sequence_history) <= 3
    bus.close_stream("s")
    assert "s" not in bus._highest_sequence
    assert not any(owner == "s" for owner in bus._event_history.values())


def test_command_is_not_a_valid_input_kind():
    with pytest.raises(ValueError):
        InteractionKind("command")



def test_conventional_input_preserves_caller_supplied_confidence():
    adapter = ConventionalInputAdapter(clock(domain="host-monotonic", offset=0, uncertainty=10))
    event = raw(domain="host-monotonic", kind=InteractionKind.POINTER_MOVE,
                x=10, y=20, coordinate_frame="screen:primary", confidence=0.73)
    result = adapter.adapt(event)
    assert result.status is AdapterStatus.ACCEPTED
    assert result.observation.confidence == pytest.approx(0.73)
