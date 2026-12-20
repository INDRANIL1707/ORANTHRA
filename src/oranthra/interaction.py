"""Typed gesture/conventional-input adapters and bounded HCI observation ingress.

This module produces timestamped observations only. Downstream IIPE/CFR
boundaries remain responsible for hypothesis synthesis, authorization and actions.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from enum import Enum
import math
import re


class InteractionSource(str, Enum):
    GIE = "gie"
    CIE = "cie"


class InteractionKind(str, Enum):
    GESTURE_START = "gesture_start"
    GESTURE_UPDATE = "gesture_update"
    GESTURE_END = "gesture_end"
    PINCH = "pinch"
    SWIPE = "swipe"
    HOLD = "hold"
    RELEASE = "release"
    KEY_DOWN = "key_down"
    KEY_UP = "key_up"
    POINTER_MOVE = "pointer_move"
    POINTER_DOWN = "pointer_down"
    POINTER_UP = "pointer_up"
    TOUCH_START = "touch_start"
    TOUCH_MOVE = "touch_move"
    TOUCH_END = "touch_end"
    TOUCH_CANCEL = "touch_cancel"
    SCROLL = "scroll"


class AdapterStatus(str, Enum):
    ACCEPTED = "accepted"
    INVALID = "invalid"
    CLOCK_MISMATCH = "clock_mismatch"
    CLOCK_UNCERTAIN = "clock_uncertain"
    STALE_CALIBRATION = "stale_calibration"


class IngressStatus(str, Enum):
    ACCEPTED = "accepted"
    DUPLICATE = "duplicate"
    STALE_SEQUENCE = "stale_sequence"
    LATE_EVENT = "late_event"
    BACKPRESSURE = "backpressure"


@dataclass(frozen=True)
class ClockCalibration:
    """Offset source-clock to host-monotonic map with uncertainty and validity."""
    source_clock_domain: str
    host_monotonic_offset_ns: int
    uncertainty_ns: int
    calibration_version: str
    valid_from_source_ns: int = 0
    valid_until_source_ns: int | None = None

    def __post_init__(self):
        if not self.source_clock_domain.strip() or not self.calibration_version.strip():
            raise ValueError("clock domain and calibration version are required")
        if self.uncertainty_ns < 0 or self.valid_from_source_ns < 0:
            raise ValueError("uncertainty and validity start must be non-negative")
        if self.valid_until_source_ns is not None and self.valid_until_source_ns < self.valid_from_source_ns:
            raise ValueError("clock calibration validity range is inverted")

    def map_timestamp(self, timestamp_ns: int, clock_domain: str) -> tuple[int, int]:
        if clock_domain != self.source_clock_domain:
            raise ValueError("source clock domain does not match calibration")
        if timestamp_ns < self.valid_from_source_ns:
            raise ValueError("timestamp predates clock calibration validity")
        if self.valid_until_source_ns is not None and timestamp_ns > self.valid_until_source_ns:
            raise ValueError("timestamp exceeds clock calibration validity")
        mapped = timestamp_ns + self.host_monotonic_offset_ns
        if mapped < 0:
            raise ValueError("mapped host-monotonic timestamp is negative")
        return mapped, self.uncertainty_ns


@dataclass(frozen=True)
class CoordinateTransform:
    """Validated rigid 3D transform from a device frame to a named target frame."""
    source_frame: str
    target_frame: str
    matrix_4x4: tuple[tuple[float, float, float, float], ...]
    calibration_version: str
    position_uncertainty_m: float = 0.0

    def __post_init__(self):
        m = self.matrix_4x4
        if not self.source_frame.strip() or not self.target_frame.strip() or not self.calibration_version.strip():
            raise ValueError("coordinate frames and calibration version are required")
        if len(m) != 4 or any(len(row) != 4 for row in m):
            raise ValueError("coordinate transform must be 4x4")
        if any(not math.isfinite(float(v)) for row in m for v in row):
            raise ValueError("coordinate transform values must be finite")
        if any(abs(m[3][i] - v) > 1e-6 for i, v in enumerate((0.0, 0.0, 0.0, 1.0))):
            raise ValueError("last transform row must be [0, 0, 0, 1]")
        r = tuple(tuple(float(m[i][j]) for j in range(3)) for i in range(3))
        for i in range(3):
            for j in range(3):
                dot = sum(r[k][i] * r[k][j] for k in range(3))
                if abs(dot - (1.0 if i == j else 0.0)) > 1e-4:
                    raise ValueError("rotation must be orthonormal")
        det = (r[0][0] * (r[1][1]*r[2][2] - r[1][2]*r[2][1])
               - r[0][1] * (r[1][0]*r[2][2] - r[1][2]*r[2][0])
               + r[0][2] * (r[1][0]*r[2][1] - r[1][1]*r[2][0]))
        if abs(det - 1.0) > 1e-4:
            raise ValueError("rotation determinant must be +1")
        if not math.isfinite(self.position_uncertainty_m) or self.position_uncertainty_m < 0:
            raise ValueError("position uncertainty must be finite and non-negative")

    @classmethod
    def identity(cls, frame="device", calibration_version="identity-v1"):
        return cls(frame, frame, (
            (1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0),
            (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0),
        ), calibration_version)

    def apply_point(self, x, y, z):
        v = (x, y, z, 1.0)
        return tuple(sum(self.matrix_4x4[i][j] * v[j] for j in range(4)) for i in range(3))

    def apply_vector(self, x, y, z=0.0):
        v = (x, y, z)
        return tuple(sum(self.matrix_4x4[i][j] * v[j] for j in range(3)) for i in range(3))


@dataclass(frozen=True)
class RawInteractionEvent:
    """Adapter input; intentionally has no free-form raw-text field."""
    event_id: str
    stream_id: str
    device_id: str
    sequence: int
    timestamp_ns: int
    clock_domain: str
    kind: InteractionKind
    coordinate_frame: str = "native"
    confidence: float = 1.0
    gesture_label: str | None = None
    key_code: str | None = None
    x: float | None = None
    y: float | None = None
    z: float | None = None
    dx: float | None = None
    dy: float | None = None
    pressure: float | None = None

    def __post_init__(self):
        for name in ("event_id", "stream_id", "device_id", "clock_domain", "coordinate_frame"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if self.sequence < 0 or self.timestamp_ns < 0:
            raise ValueError("sequence and timestamp must be non-negative")
        if not isinstance(self.kind, InteractionKind):
            try:
                object.__setattr__(self, "kind", InteractionKind(self.kind))
            except ValueError as exc:
                raise ValueError("unsupported interaction kind") from exc
        if not math.isfinite(self.confidence) or not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be finite and in [0, 1]")
        for name in ("x", "y", "z", "dx", "dy", "pressure"):
            value = getattr(self, name)
            if value is not None and not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
        if (self.x is None) != (self.y is None):
            raise ValueError("x and y must be supplied together")
        if (self.dx is None) != (self.dy is None):
            raise ValueError("dx and dy must be supplied together")
        if self.pressure is not None and not 0 <= self.pressure <= 1:
            raise ValueError("pressure must be in [0, 1]")
        if self.gesture_label is not None and (not self.gesture_label.strip() or len(self.gesture_label) > 64):
            raise ValueError("gesture label must be 1–64 characters")
        if self.key_code is not None and (not self.key_code.strip() or len(self.key_code) > 32):
            raise ValueError("key code must be 1–32 characters")


@dataclass(frozen=True)
class InteractionObservation:
    """Calibrated observation for a downstream synthesizer, not a command."""
    event_id: str
    stream_id: str
    device_id: str
    sequence: int
    source: InteractionSource
    kind: InteractionKind
    event_time_ns: int
    timestamp_uncertainty_ns: int
    clock_calibration_version: str
    coordinate_calibration_version: str
    coordinate_frame: str
    confidence: float
    gesture_label: str | None = None
    key_code: str | None = None
    x: float | None = None
    y: float | None = None
    z: float | None = None
    dx: float | None = None
    dy: float | None = None
    pressure: float | None = None
    coordinate_uncertainty_m: float | None = None

    def __post_init__(self):
        if self.event_time_ns < 0 or self.timestamp_uncertainty_ns < 0 or self.sequence < 0:
            raise ValueError("event time, uncertainty and sequence must be non-negative")
        if not self.event_id or not self.stream_id or not self.device_id:
            raise ValueError("event, stream and device IDs are required")
        if not math.isfinite(self.confidence) or not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be finite and in [0, 1]")
        for name in ("x", "y", "z", "dx", "dy", "pressure", "coordinate_uncertainty_m"):
            value = getattr(self, name)
            if value is not None and not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
        if self.pressure is not None and not 0 <= self.pressure <= 1:
            raise ValueError("pressure must be in [0, 1]")


@dataclass(frozen=True)
class AdapterResult:
    status: AdapterStatus
    observation: InteractionObservation | None = None
    detail: str = ""


GESTURE_KINDS = frozenset({
    InteractionKind.GESTURE_START, InteractionKind.GESTURE_UPDATE, InteractionKind.GESTURE_END,
    InteractionKind.PINCH, InteractionKind.SWIPE, InteractionKind.HOLD, InteractionKind.RELEASE,
})
CONVENTIONAL_KINDS = frozenset({
    InteractionKind.KEY_DOWN, InteractionKind.KEY_UP, InteractionKind.POINTER_MOVE,
    InteractionKind.POINTER_DOWN, InteractionKind.POINTER_UP, InteractionKind.TOUCH_START,
    InteractionKind.TOUCH_MOVE, InteractionKind.TOUCH_END, InteractionKind.TOUCH_CANCEL,
    InteractionKind.SCROLL,
})
_KEY_CODE = re.compile(r"^KEY_[A-Z0-9_]{1,27}$")


class _BaseAdapter:
    def __init__(self, clock: ClockCalibration, *, max_clock_uncertainty_ns: int):
        if max_clock_uncertainty_ns < 0:
            raise ValueError("max uncertainty must be non-negative")
        self.clock = clock
        self.max_clock_uncertainty_ns = max_clock_uncertainty_ns

    def _time(self, raw: RawInteractionEvent):
        if raw.clock_domain != self.clock.source_clock_domain:
            return AdapterStatus.CLOCK_MISMATCH, None, "raw clock domain does not match calibration"
        try:
            mapped, uncertainty = self.clock.map_timestamp(raw.timestamp_ns, raw.clock_domain)
        except ValueError as exc:
            return AdapterStatus.STALE_CALIBRATION, None, str(exc)
        if uncertainty > self.max_clock_uncertainty_ns:
            return AdapterStatus.CLOCK_UNCERTAIN, None, "clock uncertainty exceeds adapter budget"
        return None, mapped, ""


class GestureInputAdapter(_BaseAdapter):
    """Normalizes gesture detector outputs and optional device-space coordinates."""
    def __init__(self, clock: ClockCalibration, coordinate_transform: CoordinateTransform | None = None,
                 *, max_clock_uncertainty_ns: int = 2_000_000):
        super().__init__(clock, max_clock_uncertainty_ns=max_clock_uncertainty_ns)
        self.coordinate_transform = coordinate_transform

    def adapt(self, raw: RawInteractionEvent) -> AdapterResult:
        if raw.kind not in GESTURE_KINDS:
            return AdapterResult(AdapterStatus.INVALID, detail="kind is not a GIE gesture event")
        if raw.kind in {InteractionKind.GESTURE_START, InteractionKind.GESTURE_UPDATE,
                        InteractionKind.GESTURE_END, InteractionKind.HOLD} and raw.gesture_label is None:
            return AdapterResult(AdapterStatus.INVALID, detail="gesture event requires a detector label")
        status, event_time, detail = self._time(raw)
        if status is not None:
            return AdapterResult(status, detail=detail)
        x, y, z, dx, dy = raw.x, raw.y, raw.z, raw.dx, raw.dy
        frame, version, coord_uncertainty = raw.coordinate_frame, "native-untransformed", None
        transform = self.coordinate_transform
        if transform is not None:
            if raw.coordinate_frame != transform.source_frame:
                return AdapterResult(AdapterStatus.INVALID, detail="coordinate frame mismatches transform source")
            if x is not None:
                x, y, z = transform.apply_point(x, y, 0.0 if z is None else z)
            if dx is not None:
                dx, dy, _ = transform.apply_vector(dx, dy)
            frame, version = transform.target_frame, transform.calibration_version
            coord_uncertainty = transform.position_uncertainty_m
        obs = InteractionObservation(
            raw.event_id, raw.stream_id, raw.device_id, raw.sequence, InteractionSource.GIE,
            raw.kind, event_time, self.clock.uncertainty_ns, self.clock.calibration_version,
            version, frame, raw.confidence, raw.gesture_label, None,
            x, y, z, dx, dy, raw.pressure, coord_uncertainty,
        )
        return AdapterResult(AdapterStatus.ACCEPTED, obs)


class ConventionalInputAdapter(_BaseAdapter):
    """Normalizes keyboard/pointer/touch/wheel events without raw text retention."""
    def __init__(self, clock: ClockCalibration, *, max_clock_uncertainty_ns: int = 500_000):
        super().__init__(clock, max_clock_uncertainty_ns=max_clock_uncertainty_ns)

    def adapt(self, raw: RawInteractionEvent) -> AdapterResult:
        if raw.kind not in CONVENTIONAL_KINDS:
            return AdapterResult(AdapterStatus.INVALID, detail="kind is not conventional input")
        if raw.gesture_label is not None:
            return AdapterResult(AdapterStatus.INVALID, detail="CIE does not accept gesture labels")
        if raw.kind in {InteractionKind.KEY_DOWN, InteractionKind.KEY_UP}:
            if raw.key_code is None or _KEY_CODE.fullmatch(raw.key_code) is None:
                return AdapterResult(AdapterStatus.INVALID, detail="keyboard input requires normalized KEY_* code; raw text is not accepted")
        elif raw.key_code is not None:
            return AdapterResult(AdapterStatus.INVALID, detail="key_code is only valid on key events")
        position_kinds = {InteractionKind.POINTER_MOVE, InteractionKind.POINTER_DOWN, InteractionKind.POINTER_UP,
                          InteractionKind.TOUCH_START, InteractionKind.TOUCH_MOVE, InteractionKind.TOUCH_END,
                          InteractionKind.TOUCH_CANCEL}
        if raw.kind in position_kinds and (raw.x is None or raw.y is None):
            return AdapterResult(AdapterStatus.INVALID, detail="pointer/touch event requires x and y")
        if raw.kind in position_kinds and not raw.coordinate_frame.startswith("screen:"):
            return AdapterResult(AdapterStatus.INVALID, detail="pointer/touch coordinates require explicit screen:* frame")
        if raw.kind == InteractionKind.SCROLL and (raw.dx is None or raw.dy is None):
            return AdapterResult(AdapterStatus.INVALID, detail="scroll requires dx and dy")
        status, event_time, detail = self._time(raw)
        if status is not None:
            return AdapterResult(status, detail=detail)
        obs = InteractionObservation(
            raw.event_id, raw.stream_id, raw.device_id, raw.sequence, InteractionSource.CIE,
            raw.kind, event_time, self.clock.uncertainty_ns, self.clock.calibration_version,
            "screen-native-v1" if raw.coordinate_frame.startswith("screen:") else "not-applicable",
            raw.coordinate_frame, raw.confidence, None, raw.key_code,
            raw.x, raw.y, raw.z, raw.dx, raw.dy, raw.pressure, None,
        )
        return AdapterResult(AdapterStatus.ACCEPTED, obs)


class InteractionIngress:
    """Bounded event-time queue with replay, sequence and lateness diagnostics."""
    def __init__(self, *, max_pending_events=4096, max_pending_per_stream=512, max_streams=64,
                 max_recent_events=8192, max_sequence_reorder=32):
        limits = (max_pending_events, max_pending_per_stream, max_streams, max_recent_events, max_sequence_reorder)
        if any(value < 1 for value in limits):
            raise ValueError("all ingress budgets must be positive")
        self.max_pending_events = max_pending_events
        self.max_pending_per_stream = max_pending_per_stream
        self.max_streams = max_streams
        self.max_recent_events = max_recent_events
        self.max_sequence_reorder = max_sequence_reorder
        self.pending: dict[str, list[InteractionObservation]] = {}
        self._active_streams: set[str] = set()
        self._highest_sequence: dict[str, int] = {}
        self._event_history: OrderedDict[str, str] = OrderedDict()
        self._sequence_history: OrderedDict[tuple[str, int], str] = OrderedDict()
        self._pending_count = 0
        self._watermark_ns = -1
        self.duplicate_count = self.stale_sequence_count = self.late_event_count = 0
        self.backpressure_count = self.sequence_gap_count = self.out_of_order_sequence_count = 0
        self.emitted_count = 0

    @property
    def pending_count(self):
        return self._pending_count

    @property
    def watermark_ns(self):
        return self._watermark_ns

    def _remember(self, event):
        self._event_history[event.event_id] = event.stream_id
        self._event_history.move_to_end(event.event_id)
        key = (event.stream_id, event.sequence)
        self._sequence_history[key] = event.event_id
        self._sequence_history.move_to_end(key)
        while len(self._event_history) > self.max_recent_events:
            self._event_history.popitem(last=False)
        while len(self._sequence_history) > self.max_recent_events:
            self._sequence_history.popitem(last=False)

    def publish(self, event: InteractionObservation) -> IngressStatus:
        sequence_key = (event.stream_id, event.sequence)
        if event.event_id in self._event_history or sequence_key in self._sequence_history:
            self.duplicate_count += 1
            if event.event_id in self._event_history:
                self._event_history.move_to_end(event.event_id)
            if sequence_key in self._sequence_history:
                self._sequence_history.move_to_end(sequence_key)
            return IngressStatus.DUPLICATE
        if event.event_time_ns - event.timestamp_uncertainty_ns <= self._watermark_ns:
            self.late_event_count += 1
            return IngressStatus.LATE_EVENT
        if event.stream_id not in self._active_streams and len(self._active_streams) >= self.max_streams:
            self.backpressure_count += 1
            return IngressStatus.BACKPRESSURE
        queue = self.pending.get(event.stream_id, [])
        if len(queue) >= self.max_pending_per_stream or self._pending_count >= self.max_pending_events:
            self.backpressure_count += 1
            return IngressStatus.BACKPRESSURE
        highest = self._highest_sequence.get(event.stream_id)
        if highest is not None and event.sequence < highest - self.max_sequence_reorder:
            self.stale_sequence_count += 1
            return IngressStatus.STALE_SEQUENCE
        if highest is not None:
            if event.sequence > highest + 1:
                self.sequence_gap_count += event.sequence - highest - 1
            elif event.sequence < highest:
                self.out_of_order_sequence_count += 1
        self._highest_sequence[event.stream_id] = event.sequence if highest is None else max(highest, event.sequence)
        self._active_streams.add(event.stream_id)
        self.pending.setdefault(event.stream_id, []).append(event)
        self._pending_count += 1
        self._remember(event)
        return IngressStatus.ACCEPTED

    def drain_ready(self, watermark_ns: int, *, max_events: int | None = None) -> list[InteractionObservation]:
        if watermark_ns < 0 or watermark_ns < self._watermark_ns:
            raise ValueError("watermark must be non-negative and monotonic")
        if max_events is not None and max_events < 1:
            raise ValueError("max_events must be positive")
        ready = [e for queue in self.pending.values() for e in queue
                 if e.event_time_ns + e.timestamp_uncertainty_ns <= watermark_ns]
        ready.sort(key=lambda e: (e.event_time_ns, e.stream_id, e.sequence, e.event_id))
        if max_events is not None:
            ready = ready[:max_events]
        chosen = {e.event_id for e in ready}
        for stream_id, queue in list(self.pending.items()):
            if queue:
                self.pending[stream_id] = [e for e in queue if e.event_id not in chosen]
        self._pending_count -= len(ready)
        self._watermark_ns = watermark_ns
        self.emitted_count += len(ready)
        return ready

    def close_stream(self, stream_id: str):
        if self.pending.get(stream_id):
            raise ValueError("cannot close stream with pending events")
        self.pending.pop(stream_id, None)
        self._active_streams.discard(stream_id)
        self._highest_sequence.pop(stream_id, None)
        for event_id, owner in list(self._event_history.items()):
            if owner == stream_id:
                del self._event_history[event_id]
        for key in list(self._sequence_history):
            if key[0] == stream_id:
                del self._sequence_history[key]

    def snapshot(self):
        return {
            "pending_count": self._pending_count, "pending_limit": self.max_pending_events,
            "active_streams": len(self._active_streams), "stream_limit": self.max_streams,
            "event_history_size": len(self._event_history), "sequence_history_size": len(self._sequence_history),
            "watermark_ns": self._watermark_ns, "duplicates": self.duplicate_count,
            "stale_sequences": self.stale_sequence_count, "late_events": self.late_event_count,
            "backpressure": self.backpressure_count, "sequence_gaps": self.sequence_gap_count,
            "out_of_order_sequences": self.out_of_order_sequence_count, "emitted": self.emitted_count,
        }
