"""AIE sample-indexed audio assembly and streaming log-mel frontend."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import numpy as np


class AudioPacketStatus(str, Enum):
    ACCEPTED = "accepted"
    DUPLICATE = "duplicate"
    OVERLAP = "overlap"
    TOO_LATE = "too_late"
    BACKPRESSURE = "backpressure"
    INVALID = "invalid"


@dataclass(frozen=True)
class AudioPacket:
    packet_id: str
    stream_id: str
    sequence: int
    first_sample: int
    sample_rate_hz: int
    samples: np.ndarray
    clock_domain: str
    arrival_time_ns: int

    def __post_init__(self):
        if not self.packet_id or not self.stream_id or not self.clock_domain:
            raise ValueError("packet, stream and clock identifiers are required")
        if min(self.sequence, self.first_sample, self.arrival_time_ns) < 0 or self.sample_rate_hz <= 0:
            raise ValueError("invalid sequence, sample index, arrival or sample rate")
        x = np.asarray(self.samples)
        if x.ndim not in (1, 2) or not x.shape[0] or (x.ndim == 2 and not x.shape[1]):
            raise ValueError("PCM must have shape (samples,) or (samples, channels)")
        if not np.issubdtype(x.dtype, np.number) or (np.issubdtype(x.dtype, np.floating) and not np.isfinite(x).all()):
            raise ValueError("PCM must be finite numeric data")

    @property
    def end_sample(self):
        return self.first_sample + int(np.asarray(self.samples).shape[0])


@dataclass(frozen=True)
class AudioSegment:
    stream_id: str
    first_sample: int
    sample_rate_hz: int
    samples: np.ndarray
    clock_domain: str


@dataclass(frozen=True)
class AudioGap:
    stream_id: str
    first_missing_sample: int
    end_missing_sample: int
    sample_rate_hz: int


class AudioSampleAssembler:
    """Bounded packet reorderer; missing sample intervals remain explicit gaps."""
    def __init__(self, max_pending_packets=128):
        if max_pending_packets < 1:
            raise ValueError("max_pending_packets must be positive")
        self.limit = max_pending_packets
        self.pending = {}
        self.ids, self.sequences, self.cursor, self.formats = set(), set(), {}, {}

    def ingest(self, packet):
        if packet.packet_id in self.ids or (packet.stream_id, packet.sequence) in self.sequences:
            return AudioPacketStatus.DUPLICATE
        fmt = self.formats.get(packet.stream_id)
        if fmt is not None and fmt != (packet.sample_rate_hz, packet.clock_domain):
            return AudioPacketStatus.INVALID
        cursor = self.cursor.get(packet.stream_id)
        if cursor is not None and packet.first_sample < cursor:
            return AudioPacketStatus.TOO_LATE
        queue = self.pending.setdefault(packet.stream_id, [])
        if any(packet.first_sample < p.end_sample and p.first_sample < packet.end_sample for p in queue):
            return AudioPacketStatus.OVERLAP
        if len(queue) >= self.limit:
            return AudioPacketStatus.BACKPRESSURE
        queue.append(packet)
        queue.sort(key=lambda p: (p.first_sample, p.sequence, p.packet_id))
        self.ids.add(packet.packet_id)
        self.sequences.add((packet.stream_id, packet.sequence))
        self.formats[packet.stream_id] = (packet.sample_rate_hz, packet.clock_domain)
        return AudioPacketStatus.ACCEPTED

    def drain(self, stream_id, *, flush=False):
        queue = self.pending.get(stream_id, [])
        if not queue:
            return []
        cursor = self.cursor.get(stream_id, queue[0].first_sample)
        out = []
        while queue:
            p = queue[0]
            if p.first_sample > cursor:
                if not flush:
                    break
                out.append(AudioGap(stream_id, cursor, p.first_sample, p.sample_rate_hz))
                cursor = p.first_sample
            queue.pop(0)
            x = _pcm_float(p.samples)
            out.append(AudioSegment(stream_id, p.first_sample, p.sample_rate_hz, x, p.clock_domain))
            cursor = p.end_sample
        self.cursor[stream_id] = cursor
        return out


def _pcm_float(samples):
    x = np.asarray(samples)
    if np.issubdtype(x.dtype, np.signedinteger):
        i = np.iinfo(x.dtype)
        return x.astype(np.float64) / max(abs(i.min), abs(i.max))
    if np.issubdtype(x.dtype, np.unsignedinteger):
        i = np.iinfo(x.dtype)
        mid = (float(i.max) + 1.0) / 2.0
        return (x.astype(np.float64) - mid) / mid
    if np.issubdtype(x.dtype, np.floating):
        y = x.astype(np.float64)
        if not np.isfinite(y).all() or np.any(np.abs(y) > 1):
            raise ValueError("floating PCM must be finite and within [-1, 1]")
        return y
    raise ValueError("unsupported PCM dtype")


@dataclass(frozen=True)
class AIEFeatureConfig:
    sample_rate_hz: int = 16000
    frame_length: int = 400
    hop_length: int = 160
    n_fft: int = 512
    n_mels: int = 40
    f_min_hz: float = 20.0
    f_max_hz: float | None = None
    preemphasis: float = 0.97
    channel_mix: str = "mean"
    log_floor: float = 1e-10
    pad_final_frame: bool = False

    def __post_init__(self):
        upper = self.sample_rate_hz / 2 if self.f_max_hz is None else self.f_max_hz
        if self.sample_rate_hz <= 0 or self.frame_length <= 1 or self.hop_length <= 0:
            raise ValueError("invalid sample rate or frame geometry")
        if self.n_fft < self.frame_length or self.n_fft & (self.n_fft - 1):
            raise ValueError("n_fft must be a power of two >= frame_length")
        if self.n_mels < 1 or not 0 <= self.preemphasis < 1 or self.log_floor <= 0:
            raise ValueError("invalid feature configuration")
        if not 0 <= self.f_min_hz < upper <= self.sample_rate_hz / 2:
            raise ValueError("invalid frequency bounds")
        if self.channel_mix not in {"mean", "first", "left", "right"}:
            raise ValueError("invalid channel mixing policy")


@dataclass(frozen=True)
class AIEFeatureBatch:
    first_sample: int
    sample_rate_hz: int
    frame_centres_sample: np.ndarray
    log_mel: np.ndarray
    log_rms: np.ndarray
    zero_crossing_rate: np.ndarray
    clipping_fraction: np.ndarray


class AIEFeatureFrontend:
    def __init__(self, config=AIEFeatureConfig()):
        self.config = config
        self.window = np.hanning(config.frame_length)
        fmax = config.sample_rate_hz / 2 if config.f_max_hz is None else config.f_max_hz
        hz_to_mel = lambda f: 2595 * np.log10(1 + f / 700)
        mel = np.linspace(hz_to_mel(config.f_min_hz), hz_to_mel(fmax), config.n_mels + 2)
        hz = 700 * (10 ** (mel / 2595) - 1)
        bins = np.clip(np.floor((config.n_fft + 1) * hz / config.sample_rate_hz).astype(int), 0, config.n_fft // 2)
        self.bank = np.zeros((config.n_mels, config.n_fft // 2 + 1))
        for m in range(config.n_mels):
            left, centre, right = bins[m:m+3]
            if centre > left:
                self.bank[m, left:centre] = (np.arange(left, centre) - left) / (centre-left)
            if right > centre:
                self.bank[m, centre:right] = (right - np.arange(centre, right)) / (right-centre)

    def transform(self, samples, *, first_sample=0):
        if first_sample < 0:
            raise ValueError("first_sample must be non-negative")
        x = _pcm_float(samples)
        if x.ndim == 2:
            if self.config.channel_mix == "mean":
                x = x.mean(axis=1)
            elif self.config.channel_mix in {"first", "left"}:
                x = x[:, 0]
            elif x.shape[1] < 2:
                raise ValueError("right channel requested for mono PCM")
            else:
                x = x[:, 1]
        if x.ndim != 1 or not x.size:
            raise ValueError("audio must be a non-empty mono vector after mixing")
        if self.config.preemphasis:
            x = np.r_[x[:1], x[1:] - self.config.preemphasis*x[:-1]]
        n = self.config.frame_length
        starts = list(range(0, max(0, x.size-n+1), self.config.hop_length))
        if self.config.pad_final_frame and (not starts or starts[-1]+n < x.size):
            starts.append(starts[-1]+self.config.hop_length if starts else 0)
        rows, centres, rms, zcr, clip = [], [], [], [], []
        for start in starts:
            valid = x[start:min(start+n, x.size)]
            frame = np.zeros(n); frame[:valid.size] = valid
            power = abs(np.fft.rfft(frame*self.window, n=self.config.n_fft))**2 / n
            rows.append(np.log(np.maximum(self.bank @ power, self.config.log_floor)))
            rms.append(np.log(max(np.sqrt(np.mean(valid**2)), self.config.log_floor)))
            zcr.append(float(np.mean(np.signbit(valid[1:]) != np.signbit(valid[:-1]))) if valid.size > 1 else 0.0)
            clip.append(float(np.mean(abs(valid) >= .999)))
            centres.append(first_sample + start + (valid.size-1)/2)
        return AIEFeatureBatch(first_sample, self.config.sample_rate_hz, np.asarray(centres),
            np.asarray(rows, dtype=float).reshape(-1, self.config.n_mels), np.asarray(rms),
            np.asarray(zcr), np.asarray(clip))


class StreamingAIEFeatureFrontend:
    """Chunk-invariant bounded-memory wrapper; rejects gaps instead of inventing silence."""
    def __init__(self, config=AIEFeatureConfig()):
        self.config = config
        self.frontend = AIEFeatureFrontend(config)
        self.pending = np.empty(0)
        self.pending_start = 0
        self.previous_raw = None
        self.next_sample = None
        self.closed = False

    def _frame(self, raw, valid, start):
        y = raw[:valid].copy()
        a = self.config.preemphasis
        if a:
            y[1:] -= a*raw[:valid-1]
            y[0] = raw[0] if self.previous_raw is None else raw[0]-a*self.previous_raw
        frame = np.zeros(self.config.frame_length); frame[:valid] = y
        power = abs(np.fft.rfft(frame*self.frontend.window, n=self.config.n_fft))**2/self.config.frame_length
        mel = np.log(np.maximum(self.frontend.bank@power, self.config.log_floor))
        rms = np.log(max(np.sqrt(np.mean(y*y)), self.config.log_floor))
        zcr = float(np.mean(np.signbit(y[1:]) != np.signbit(y[:-1]))) if valid > 1 else 0.0
        clip = float(np.mean(abs(y) >= .999))
        return AIEFeatureBatch(start, self.config.sample_rate_hz, np.array([start+(valid-1)/2]),
                               mel[None, :], np.array([rms]), np.array([zcr]), np.array([clip]))

    def push(self, samples, *, first_sample):
        if self.closed:
            raise RuntimeError("frontend is closed")
        x = _pcm_float(samples)
        if x.ndim == 2:
            if self.config.channel_mix == "mean": x = x.mean(axis=1)
            elif self.config.channel_mix in {"first", "left"}: x = x[:, 0]
            elif x.shape[1] >= 2: x = x[:, 1]
            else: raise ValueError("right channel requested for mono PCM")
        if x.ndim != 1 or not x.size:
            raise ValueError("audio chunk must be non-empty")
        if self.next_sample is None:
            self.next_sample = first_sample
            self.pending_start = first_sample
        if first_sample != self.next_sample:
            raise ValueError("non-contiguous chunk; represent gap upstream")
        self.next_sample += x.size
        self.pending = np.r_[self.pending, x]
        out = []
        while self.pending.size >= self.config.frame_length:
            out.append(self._frame(self.pending[:self.config.frame_length], self.config.frame_length, self.pending_start))
            hop = self.config.hop_length
            self.previous_raw = float(self.pending[hop-1])
            self.pending = self.pending[hop:]
            self.pending_start += hop
        return self._join(out)

    def _join(self, out):
        if not out:
            return AIEFeatureBatch(self.pending_start, self.config.sample_rate_hz, np.empty(0),
                np.empty((0, self.config.n_mels)), np.empty(0), np.empty(0), np.empty(0))
        return AIEFeatureBatch(out[0].first_sample, self.config.sample_rate_hz,
            np.concatenate([b.frame_centres_sample for b in out]), np.concatenate([b.log_mel for b in out]),
            np.concatenate([b.log_rms for b in out]), np.concatenate([b.zero_crossing_rate for b in out]),
            np.concatenate([b.clipping_fraction for b in out]))

    def flush(self):
        if self.closed:
            raise RuntimeError("already flushed")
        self.closed = True
        if self.config.pad_final_frame and self.pending.size:
            raw = np.zeros(self.config.frame_length)
            valid = min(self.pending.size, self.config.frame_length)
            raw[:valid] = self.pending[:valid]
            return self._frame(raw, valid, self.pending_start)
        return self._join([])

    def snapshot(self):
        return {"version": "1.0", "config": self.config.__dict__, "pending": self.pending.tolist(),
                "pending_start": self.pending_start, "previous_raw": self.previous_raw,
                "next_sample": self.next_sample, "closed": self.closed}

    @classmethod
    def restore(cls, state):
        if state.get("version") != "1.0":
            raise ValueError("unsupported AIE stream snapshot")
        obj = cls(AIEFeatureConfig(**state["config"]))
        pending = np.asarray(state["pending"], dtype=float)
        if pending.ndim != 1 or not np.isfinite(pending).all() or np.any(abs(pending)>1) or pending.size >= obj.config.frame_length:
            raise ValueError("invalid pending PCM")
        obj.pending, obj.pending_start = pending, int(state["pending_start"])
        obj.previous_raw = state["previous_raw"]
        obj.next_sample, obj.closed = state["next_sample"], bool(state["closed"])
        if obj.next_sample is not None and obj.next_sample < obj.pending_start + pending.size:
            raise ValueError("invalid sample cursor")
        return obj
