import numpy as np
import pytest

import oranthra.aie as aie_module

from oranthra.aie import (
    AIEFeatureConfig, AIEFeatureFrontend, AdaptiveEnergyVAD,
    AudioPacket, AudioPacketStatus, AudioSampleAssembler,
    StreamingLinearResampler, measure_aie_frontend,
)


def pkt(pid, seq, start, data, stream_id="mic"):
    return AudioPacket(
        pid, stream_id, seq, start, 16000,
        np.asarray(data, dtype=np.int16), "host-monotonic", seq * 1000,
    )


def test_resampler_chunk_invariance_and_provenance():
    x = 0.5 * np.sin(2*np.pi*440*np.arange(97)/48000)
    whole = StreamingLinearResampler(48000, 16000)
    expected = np.concatenate([whole.process(x), whole.flush()])
    split = StreamingLinearResampler(48000, 16000)
    actual = np.concatenate([split.process(x[:7]), split.process(x[7:8]),
                             split.process(x[8:61]), split.process(x[61:]), split.flush()])
    assert np.allclose(actual, expected, atol=1e-12)
    p = split.provenance
    assert p.input_samples_total == len(x)
    assert p.output_samples_total == len(actual)
    assert p.input_rate_hz == 48000 and p.output_rate_hz == 16000
    assert p.lookahead_samples == 1


def test_resampler_snapshot_restore_retains_phase():
    x = np.linspace(-0.8, 0.8, 101)
    a = StreamingLinearResampler(16000, 24000)
    a.process(x[:37])
    restored = StreamingLinearResampler.restore(a.snapshot())
    tail_a = np.concatenate([a.process(x[37:]), a.flush()])
    tail_b = np.concatenate([restored.process(x[37:]), restored.flush()])
    assert np.allclose(tail_a, tail_b, atol=1e-12)
    assert a.provenance.output_samples_total == restored.provenance.output_samples_total


def test_resampler_rejects_invalid_samples_and_input_after_flush():
    resampler = StreamingLinearResampler(16000, 8000)
    with pytest.raises(ValueError):
        resampler.process(np.array([0.0, np.nan]))
    resampler.process(np.array([0.0, 0.5, -0.5]))
    resampler.flush()
    with pytest.raises(RuntimeError):
        resampler.process(np.array([0.0]))


def test_energy_vad_hysteresis_and_noise_floor():
    vad = AdaptiveEnergyVAD(initial_noise_floor_rms=0.002, minimum_speech_rms=0.01)
    quiet = vad.process(np.full(160, 0.001))
    start = vad.process(np.full(160, 0.08))
    during = vad.process(np.full(160, 0.03))
    stop = vad.process(np.full(160, 0.001))
    assert quiet.transition == "noise" and not quiet.speech_active
    assert start.transition == "start" and start.speech_active
    assert during.transition == "continue" and during.speech_active
    assert stop.transition == "stop" and not stop.speech_active


def test_vad_rejects_invalid_configuration_and_empty_input():
    with pytest.raises(ValueError):
        AdaptiveEnergyVAD(speech_enter_ratio=1.5, speech_exit_ratio=1.8)
    with pytest.raises(ValueError):
        AdaptiveEnergyVAD().process(np.empty(0))


def test_timing_hook_separates_cpu_duration_from_capture_latency():
    config = AIEFeatureConfig(frame_length=64, hop_length=16, n_fft=64, n_mels=12,
                              sample_rate_hz=16000, f_min_hz=0)
    frontend = AIEFeatureFrontend(config)
    x = np.zeros(96)
    batch, timing = measure_aie_frontend(frontend, x, first_sample=120)
    assert batch.log_mel.shape[0] > 0
    assert timing.processing_duration_ns >= 0
    assert timing.capture_to_processing_start_ns is None
    with pytest.raises(ValueError):
        measure_aie_frontend(frontend, x, captured_at_ns=1, clock_domain="device-clock")


def test_assembler_global_sample_packet_and_stream_budgets():
    a = AudioSampleAssembler(max_pending_packets=4, max_total_pending_packets=2,
                             max_pending_samples=5, max_streams=2, max_recent_packets=4)
    assert a.ingest(pkt("m0", 0, 0, [0, 1, 2])) == AudioPacketStatus.ACCEPTED
    assert a.ingest(pkt("m1", 1, 5, [5, 6])) == AudioPacketStatus.ACCEPTED
    assert a.pending_packet_count == 2 and a.pending_sample_count == 5
    assert a.ingest(pkt("m2", 2, 8, [8])) == AudioPacketStatus.BACKPRESSURE
    # Rejection is atomic: neither packet nor sample accounting changes.
    assert a.pending_packet_count == 2 and a.pending_sample_count == 5

    b = AudioSampleAssembler(max_pending_packets=4, max_total_pending_packets=10,
                             max_pending_samples=20, max_streams=2, max_recent_packets=4)
    assert b.ingest(pkt("one", 0, 0, [0])) == AudioPacketStatus.ACCEPTED
    assert b.ingest(AudioPacket("two", "second", 0, 0, 16000, np.array([1], dtype=np.int16),
                               "host-monotonic", 1)) == AudioPacketStatus.ACCEPTED
    assert b.ingest(AudioPacket("three", "third", 0, 0, 16000, np.array([2], dtype=np.int16),
                               "host-monotonic", 2)) == AudioPacketStatus.BACKPRESSURE


def test_assembler_replay_history_is_bounded_and_close_releases_stream_state():
    a = AudioSampleAssembler(max_pending_packets=4, max_total_pending_packets=8,
                             max_pending_samples=64, max_streams=1, max_recent_packets=2)
    for sequence in range(5):
        p = pkt(f"id-{sequence}", sequence, sequence * 2, [sequence, sequence + 1])
        assert a.ingest(p) == AudioPacketStatus.ACCEPTED
        assert len(a.drain("mic")) == 1
        assert len(a.ids) <= 2 and len(a.sequences) <= 2
    a.close_stream("mic")
    assert "mic" not in a.cursor and "mic" not in a.formats and "mic" not in a.pending
    # Reopening the same ID is a new epoch after explicit close.
    assert a.ingest(pkt("id-new", 0, 0, [0, 1])) == AudioPacketStatus.ACCEPTED



def test_capture_to_start_uses_host_monotonic_capture_boundary(monkeypatch):
    config = AIEFeatureConfig(frame_length=64, hop_length=16, n_fft=64, n_mels=12,
                              sample_rate_hz=16000, f_min_hz=0)
    frontend = AIEFeatureFrontend(config)
    monotonic_values = iter([1000])
    perf_values = iter([2000, 2500])
    monkeypatch.setattr(aie_module.time, "monotonic_ns", lambda: next(monotonic_values))
    monkeypatch.setattr(aie_module.time, "perf_counter_ns", lambda: next(perf_values))
    _, timing = measure_aie_frontend(
        frontend, np.zeros(96), captured_at_ns=500, clock_domain="host-monotonic"
    )
    assert timing.capture_to_processing_start_ns == 500
    assert timing.processing_duration_ns == 500
