import numpy as np
import pytest

from oranthra.aie import (
    AIEFeatureConfig, AIEFeatureFrontend, AdaptiveEnergyVAD,
    StreamingLinearResampler, measure_aie_frontend,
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
