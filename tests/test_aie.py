import numpy as np
import pytest

from oranthra.aie import (
    AIEFeatureConfig, AIEFeatureFrontend, AudioPacket, AudioPacketStatus,
    AudioSampleAssembler, AudioGap, StreamingAIEFeatureFrontend,
)


def pkt(pid, seq, start, data):
    return AudioPacket(pid, "mic", seq, start, 16000, np.asarray(data, dtype=np.int16),
                       "host-monotonic", seq * 1000)


def test_audio_packet_reorder_and_gap():
    a = AudioSampleAssembler()
    assert a.ingest(pkt("p1", 1, 4, [4, 5])) == AudioPacketStatus.ACCEPTED
    assert a.ingest(pkt("p0", 0, 0, [0, 1, 2, 3])) == AudioPacketStatus.ACCEPTED
    out = a.drain("mic")
    assert len(out) == 2
    b = AudioSampleAssembler()
    b.ingest(pkt("a", 0, 0, [0, 1]))
    b.ingest(pkt("b", 1, 5, [5, 6]))
    b.drain("mic")
    assert isinstance(b.drain("mic", flush=True)[0], AudioGap)


def test_audio_overlap_duplicate_backpressure_and_format():
    a = AudioSampleAssembler(max_pending_packets=1)
    assert a.ingest(pkt("a", 0, 0, [0, 1])) == AudioPacketStatus.ACCEPTED
    assert a.ingest(pkt("a", 0, 0, [0, 1])) == AudioPacketStatus.DUPLICATE
    assert a.ingest(pkt("b", 1, 1, [1, 2])) == AudioPacketStatus.OVERLAP
    assert a.ingest(pkt("c", 2, 4, [4, 5])) == AudioPacketStatus.BACKPRESSURE
    assert a.ingest(AudioPacket("d", "mic", 3, 2, 48000, np.ones(2), "host-monotonic", 3)) == AudioPacketStatus.INVALID


def test_batch_feature_frontend():
    cfg = AIEFeatureConfig(frame_length=64, hop_length=16, n_fft=64, n_mels=12,
                           sample_rate_hz=16000, f_min_hz=0, pad_final_frame=True)
    x = (0.3*np.sin(2*np.pi*311*np.arange(333)/16000)).astype(np.float32)
    out = AIEFeatureFrontend(cfg).transform(x, first_sample=900)
    assert out.log_mel.shape[1] == 12
    assert np.isfinite(out.log_mel).all()


def test_streaming_chunk_invariance_and_snapshot():
    cfg = AIEFeatureConfig(frame_length=64, hop_length=16, n_fft=64, n_mels=12,
                           sample_rate_hz=16000, f_min_hz=0, preemphasis=.9, pad_final_frame=True)
    x = (0.3*np.sin(2*np.pi*311*np.arange(333)/16000)).astype(np.float32)
    batch = AIEFeatureFrontend(cfg).transform(x, first_sample=900)
    stream = StreamingAIEFeatureFrontend(cfg)
    outputs = []
    for a, b in [(0, 13), (13, 107), (107, 108), (108, 260), (260, 333)]:
        outputs.append(stream.push(x[a:b], first_sample=900+a))
    state = stream.snapshot()
    restored = StreamingAIEFeatureFrontend.restore(state)
    outputs.append(restored.flush())
    mel = np.concatenate([o.log_mel for o in outputs])
    assert np.allclose(mel, batch.log_mel, atol=1e-10)
    with pytest.raises(ValueError):
        StreamingAIEFeatureFrontend(cfg).push(x[:20], first_sample=5).log_mel
        # Explicit non-contiguous chunk test below uses a fresh stream.
    s = StreamingAIEFeatureFrontend(cfg)
    s.push(x[:20], first_sample=0)
    with pytest.raises(ValueError):
        s.push(x[20:30], first_sample=21)
