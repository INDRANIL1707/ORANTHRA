"""AIE sample-indexed audio assembly and streaming log-mel frontend."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from collections import OrderedDict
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
    """Bounded packet reorderer; replay metadata and stream registry are bounded too.

    `max_pending_packets` is per stream; the global pending packet/sample budgets
    prevent aggregate growth across many streams. Replay detection is exact within
    the recent history window. `close_stream` closes the identity epoch and releases
    per-stream cursor/format state after pending packets have been drained.
    """
    def __init__(
        self,
        max_pending_packets=128,
        *,
        max_total_pending_packets=512,
        max_pending_samples=1_048_576,
        max_streams=64,
        max_recent_packets=4096,
    ):
        limits = (max_pending_packets, max_total_pending_packets, max_pending_samples,
                  max_streams, max_recent_packets)
        if any(value < 1 for value in limits):
            raise ValueError("all packet, sample, stream and history budgets must be positive")
        self.limit = int(max_pending_packets)
        self.max_total_pending_packets = int(max_total_pending_packets)
        self.max_pending_samples = int(max_pending_samples)
        self.max_streams = int(max_streams)
        self.max_recent_packets = int(max_recent_packets)
        self.pending = {}
        self.ids = OrderedDict()  # packet_id -> stream_id
        self.sequences = OrderedDict()  # (stream_id, sequence) -> packet_id
        self.cursor, self.formats = {}, {}
        self._pending_packet_total = 0
        self._pending_sample_total = 0

    @property
    def pending_packet_count(self):
        return self._pending_packet_total

    @property
    def pending_sample_count(self):
        return self._pending_sample_total

    def _remember(self, packet):
        self.ids[packet.packet_id] = packet.stream_id
        self.ids.move_to_end(packet.packet_id)
        key = (packet.stream_id, packet.sequence)
        self.sequences[key] = packet.packet_id
        self.sequences.move_to_end(key)
        while len(self.ids) > self.max_recent_packets:
            self.ids.popitem(last=False)
        while len(self.sequences) > self.max_recent_packets:
            self.sequences.popitem(last=False)

    def ingest(self, packet):
        sequence_key = (packet.stream_id, packet.sequence)
        if packet.packet_id in self.ids or sequence_key in self.sequences:
            if packet.packet_id in self.ids:
                self.ids.move_to_end(packet.packet_id)
            if sequence_key in self.sequences:
                self.sequences.move_to_end(sequence_key)
            return AudioPacketStatus.DUPLICATE

        fmt = self.formats.get(packet.stream_id)
        if fmt is not None and fmt != (packet.sample_rate_hz, packet.clock_domain):
            return AudioPacketStatus.INVALID
        cursor = self.cursor.get(packet.stream_id)
        if cursor is not None and packet.first_sample < cursor:
            return AudioPacketStatus.TOO_LATE

        is_new_stream = packet.stream_id not in self.formats
        if is_new_stream and len(self.formats) >= self.max_streams:
            return AudioPacketStatus.BACKPRESSURE
        queue = self.pending.get(packet.stream_id, [])
        if any(packet.first_sample < p.end_sample and p.first_sample < packet.end_sample for p in queue):
            return AudioPacketStatus.OVERLAP
        sample_count = int(np.asarray(packet.samples).shape[0])
        if len(queue) >= self.limit:
            return AudioPacketStatus.BACKPRESSURE
        if self._pending_packet_total >= self.max_total_pending_packets:
            return AudioPacketStatus.BACKPRESSURE
        if self._pending_sample_total + sample_count > self.max_pending_samples:
            return AudioPacketStatus.BACKPRESSURE

        queue = self.pending.setdefault(packet.stream_id, [])
        queue.append(packet)
        queue.sort(key=lambda p: (p.first_sample, p.sequence, p.packet_id))
        self._pending_packet_total += 1
        self._pending_sample_total += sample_count
        self._remember(packet)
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
            self._pending_packet_total -= 1
            self._pending_sample_total -= int(np.asarray(p.samples).shape[0])
            x = _pcm_float(p.samples)
            out.append(AudioSegment(stream_id, p.first_sample, p.sample_rate_hz, x, p.clock_domain))
            cursor = p.end_sample
        self.cursor[stream_id] = cursor
        return out

    def close_stream(self, stream_id):
        """Release stream-specific state when no pending packet remains.

        Closing ends the stream's replay identity epoch. Callers should use a new
        stream_id for a reconnect whenever they need to distinguish old device data.
        """
        if self.pending.get(stream_id):
            raise ValueError("cannot close stream with pending packets; drain or flush first")
        self.pending.pop(stream_id, None)
        self.cursor.pop(stream_id, None)
        self.formats.pop(stream_id, None)
        for packet_id, owner in list(self.ids.items()):
            if owner == stream_id:
                del self.ids[packet_id]
        for key in list(self.sequences):
            if key[0] == stream_id:
                del self.sequences[key]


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


# Streaming DSP extensions (v0.12 reference): independent of intent inference.
import time


@dataclass(frozen=True)
class AIEResamplingProvenance:
    method: str
    input_rate_hz: int
    output_rate_hz: int
    input_samples_total: int
    output_samples_total: int
    first_output_source_position: float | None
    next_output_source_position: float
    lookahead_samples: int
    implementation_version: str = "linear-stream-v0.1"


class StreamingLinearResampler:
    """Stateful mono linear resampler with persistent phase and explicit edge policy.

    Emits interpolated samples only when right-hand lookahead is available.
    Flush emits the last endpoint only if the resampling grid lands on it.
    This is a correctness baseline; production speech use needs a validated
    anti-aliased resampler.
    """
    def __init__(self, input_rate_hz: int, output_rate_hz: int):
        if not 1_000 <= input_rate_hz <= 384_000 or not 1_000 <= output_rate_hz <= 384_000:
            raise ValueError("input/output rates must be in [1000, 384000]")
        self.input_rate_hz, self.output_rate_hz = int(input_rate_hz), int(output_rate_hz)
        self._step = self.input_rate_hz / self.output_rate_hz
        self._buffer = np.empty(0, dtype=np.float64)
        self._buffer_start = self._input_total = self._output_total = 0
        self._next_pos = 0.0
        self._first_output_pos = None
        self._flushed = False

    def process(self, samples):
        if self._flushed:
            raise RuntimeError("resampler cannot accept input after flush")
        x = _pcm_float(samples)
        if x.ndim != 1:
            raise ValueError("resampler requires mono samples; mix channels upstream")
        if not x.size:
            return np.empty(0, dtype=np.float64)
        self._buffer = np.concatenate((self._buffer, x))
        self._input_total += int(x.size)
        output = []
        while self._next_pos < self._input_total - 1:
            left_idx = int(np.floor(self._next_pos))
            right_idx = left_idx + 1
            left = self._buffer[left_idx - self._buffer_start]
            right = self._buffer[right_idx - self._buffer_start]
            fraction = self._next_pos - left_idx
            output.append(left + (right-left) * fraction)
            if self._first_output_pos is None:
                self._first_output_pos = self._next_pos
            self._output_total += 1
            self._next_pos += self._step
        self._discard_consumed_prefix()
        return np.asarray(output, dtype=np.float64)

    def _discard_consumed_prefix(self):
        keep_from = max(self._buffer_start, int(np.floor(self._next_pos)))
        discard = min(self._buffer.size, keep_from - self._buffer_start)
        if discard:
            self._buffer = self._buffer[discard:]
            self._buffer_start += int(discard)

    def flush(self):
        if self._flushed:
            return np.empty(0, dtype=np.float64)
        output = []
        last_idx = self._input_total - 1
        if self._input_total and abs(self._next_pos-last_idx) < 1e-12:
            offset = last_idx - self._buffer_start
            if 0 <= offset < self._buffer.size:
                output.append(float(self._buffer[offset]))
                if self._first_output_pos is None:
                    self._first_output_pos = self._next_pos
                self._output_total += 1
                self._next_pos += self._step
        self._flushed = True
        return np.asarray(output, dtype=np.float64)

    @property
    def provenance(self):
        return AIEResamplingProvenance(
            "linear interpolation with persistent source phase",
            self.input_rate_hz, self.output_rate_hz,
            self._input_total, self._output_total,
            self._first_output_pos, self._next_pos,
            1 if self.input_rate_hz != self.output_rate_hz else 0,
        )

    def snapshot(self):
        return {
            "version": "1.0", "input_rate_hz": self.input_rate_hz,
            "output_rate_hz": self.output_rate_hz, "buffer": self._buffer.tolist(),
            "buffer_start": self._buffer_start, "input_total": self._input_total,
            "output_total": self._output_total, "next_pos": self._next_pos,
            "first_output_pos": self._first_output_pos, "flushed": self._flushed,
        }

    @classmethod
    def restore(cls, state):
        if state.get("version") != "1.0":
            raise ValueError("unsupported resampler snapshot")
        obj = cls(state["input_rate_hz"], state["output_rate_hz"])
        buf = np.asarray(state["buffer"], dtype=np.float64)
        if buf.ndim != 1 or not np.isfinite(buf).all() or np.any(np.abs(buf) > 1):
            raise ValueError("invalid resampler buffer")
        obj._buffer = buf
        obj._buffer_start = int(state["buffer_start"])
        obj._input_total = int(state["input_total"])
        obj._output_total = int(state["output_total"])
        obj._next_pos = float(state["next_pos"])
        obj._first_output_pos = state["first_output_pos"]
        obj._flushed = bool(state["flushed"])
        if obj._buffer_start < 0 or obj._input_total < obj._buffer_start + buf.size:
            raise ValueError("invalid resampler counters")
        if obj._output_total < 0 or obj._next_pos < 0 or not np.isfinite(obj._next_pos):
            raise ValueError("invalid resampler phase")
        return obj


@dataclass(frozen=True)
class AIEVADDecision:
    speech_active: bool
    rms: float
    noise_floor_rms: float
    speech_to_noise_ratio: float
    transition: str
    algorithm: str = "adaptive-energy-hysteresis-v0.1"


class AdaptiveEnergyVAD:
    """Interpretable energy-VAD baseline. Not a trained detector or denoiser."""
    def __init__(self, *, initial_noise_floor_rms=0.005, noise_update_alpha=0.92,
                 speech_enter_ratio=3.0, speech_exit_ratio=1.8, minimum_speech_rms=0.012):
        if initial_noise_floor_rms <= 0 or minimum_speech_rms <= 0:
            raise ValueError("RMS thresholds must be positive")
        if not 0 <= noise_update_alpha < 1:
            raise ValueError("noise_update_alpha must be in [0, 1)")
        if speech_enter_ratio <= speech_exit_ratio or speech_exit_ratio < 1:
            raise ValueError("speech enter ratio must exceed exit ratio >= 1")
        self.noise_floor_rms = float(initial_noise_floor_rms)
        self.noise_update_alpha = float(noise_update_alpha)
        self.speech_enter_ratio = float(speech_enter_ratio)
        self.speech_exit_ratio = float(speech_exit_ratio)
        self.minimum_speech_rms = float(minimum_speech_rms)
        self.speech_active = False

    def process(self, samples):
        x = _pcm_float(samples)
        if x.ndim == 2:
            x = x.mean(axis=1)
        if x.ndim != 1 or not x.size or not np.isfinite(x).all():
            raise ValueError("VAD requires non-empty finite mono or interleaved audio")
        rms = float(np.sqrt(np.mean(x*x)))
        previous = self.speech_active
        ratio = rms / max(self.noise_floor_rms, 1e-9)
        if not previous:
            self.speech_active = rms >= self.minimum_speech_rms and ratio >= self.speech_enter_ratio
        else:
            self.speech_active = rms >= self.minimum_speech_rms * 0.65 and ratio >= self.speech_exit_ratio
        transition = ("start" if self.speech_active and not previous else
                      "stop" if previous and not self.speech_active else
                      "continue" if self.speech_active else "noise")
        if not self.speech_active and ratio <= self.speech_enter_ratio:
            a = self.noise_update_alpha
            self.noise_floor_rms = max(1e-5, a*self.noise_floor_rms + (1-a)*rms)
        ratio = rms / max(self.noise_floor_rms, 1e-9)
        return AIEVADDecision(self.speech_active, rms, self.noise_floor_rms, ratio, transition)


@dataclass(frozen=True)
class AIEProcessingTiming:
    processing_duration_ns: int
    capture_to_processing_start_ns: int | None
    input_sample_count: int
    sample_rate_hz: int
    clock_domain: str | None


def measure_aie_frontend(frontend, samples, *, first_sample=0, captured_at_ns=None, clock_domain=None):
    """Measure CPU frontend duration; capture delay requires a host-monotonic timestamp."""
    if captured_at_ns is not None and (captured_at_ns < 0 or clock_domain != "host-monotonic"):
        raise ValueError("capture timestamp must be non-negative and explicitly host-monotonic")
    capture_start = time.monotonic_ns()
    start = time.perf_counter_ns()
    result = frontend.transform(samples, first_sample=first_sample)
    end = time.perf_counter_ns()
    capture_delay = None if captured_at_ns is None else max(0, capture_start-captured_at_ns)
    timing = AIEProcessingTiming(
        end-start, capture_delay, int(np.asarray(samples).shape[0]),
        frontend.config.sample_rate_hz, clock_domain,
    )
    return result, timing
