"""Bounded causal event-time ingress for RT-JEPA–WSM observations and actions."""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from enum import Enum
import threading
from .contracts import ActionKind, ActionRecord, ObservationPacket


class StreamStatus(str, Enum):
    ACCEPTED="accepted"
    DUPLICATE="duplicate"
    EVENT_ID_CONFLICT="event_id_conflict"
    OUT_OF_ORDER_SEQUENCE="out_of_order_sequence"
    OUT_OF_ORDER_TIME="out_of_order_time"
    EPOCH_MISMATCH="epoch_mismatch"
    STALE="stale"
    FUTURE="future"
    BACKPRESSURE="backpressure"


@dataclass(frozen=True)
class StreamResult:
    status: StreamStatus
    record_id: str
    queue_depth: int
    detail: str = ""


class CausalStreamBuffer:
    """Bounded event-time buffer; clock resets require explicit epoch reset."""

    def __init__(self, *, capacity: int = 8192, max_age_ns: int = 2_000_000_000,
                 max_future_skew_ns: int = 2_000_000, dedupe_window: int = 16_384) -> None:
        if min(capacity, dedupe_window, max_age_ns) < 1 or max_future_skew_ns < 0:
            raise ValueError("invalid causal buffer limits")
        self.capacity, self.max_age_ns = capacity, max_age_ns
        self.max_future_skew_ns, self.dedupe_window = max_future_skew_ns, dedupe_window
        self._queue: list[ObservationPacket | ActionRecord] = []
        self._ids: dict[str, str] = {}
        self._id_order: deque[str] = deque()
        self._stream_state: dict[str, tuple[str, int, int]] = {}
        self._lock = threading.RLock()

    @property
    def depth(self) -> int:
        with self._lock:
            return len(self._queue)

    def reset_stream_epoch(self, stream_id: str, new_epoch: str, *, first_sequence: int = 0) -> None:
        if not stream_id.strip() or not new_epoch.strip() or first_sequence < 0:
            raise ValueError("invalid stream epoch reset")
        with self._lock:
            self._stream_state[stream_id] = (new_epoch, first_sequence - 1, -1)

    @staticmethod
    def _id(record):
        return record.event_id if isinstance(record, ObservationPacket) else record.action_id

    @staticmethod
    def _fingerprint(record):
        return repr(record)

    @staticmethod
    def _stream_key(record):
        return record.stream_id if isinstance(record, ObservationPacket) else "actions:" + record.episode_id

    @staticmethod
    def _epoch(record):
        return record.source_epoch if isinstance(record, ObservationPacket) else "action-epoch:0"

    @staticmethod
    def _time(record):
        if isinstance(record, ObservationPacket):
            return record.event_time_ns
        return record.executed_at_ns if record.executed_at_ns is not None else record.created_at_ns

    def publish(self, record, *, now_ns: int) -> StreamResult:
        if not isinstance(record, (ObservationPacket, ActionRecord)) or now_ns < 0:
            raise ValueError("invalid stream record or now_ns")
        if isinstance(record, ActionRecord) and record.action_kind is ActionKind.CANDIDATE_COUNTERFACTUAL:
            raise ValueError("counterfactual candidate actions are model inputs, not causal stream events")
        identity, fingerprint, event_time = self._id(record), self._fingerprint(record), self._time(record)
        with self._lock:
            previous = self._ids.get(identity)
            if previous is not None:
                status = StreamStatus.DUPLICATE if previous == fingerprint else StreamStatus.EVENT_ID_CONFLICT
                return StreamResult(status, identity, len(self._queue), "record identity already seen")
            if event_time > now_ns + self.max_future_skew_ns:
                return StreamResult(StreamStatus.FUTURE, identity, len(self._queue), "event time ahead of runtime clock")
            if now_ns - event_time > self.max_age_ns:
                return StreamResult(StreamStatus.STALE, identity, len(self._queue), "record exceeds event-age budget")
            key, epoch, sequence = self._stream_key(record), self._epoch(record), record.sequence
            state = self._stream_state.get(key)
            if state is not None:
                expected_epoch, last_sequence, last_time = state
                if epoch != expected_epoch:
                    return StreamResult(StreamStatus.EPOCH_MISMATCH, identity, len(self._queue), "explicit epoch reset required")
                if sequence <= last_sequence:
                    return StreamResult(StreamStatus.OUT_OF_ORDER_SEQUENCE, identity, len(self._queue), "sequence must advance")
                if event_time < last_time:
                    return StreamResult(StreamStatus.OUT_OF_ORDER_TIME, identity, len(self._queue), "event time regressed")
            if len(self._queue) >= self.capacity:
                return StreamResult(StreamStatus.BACKPRESSURE, identity, len(self._queue), "queue full; no silent overwrite")
            self._ids[identity] = fingerprint
            self._id_order.append(identity)
            while len(self._id_order) > self.dedupe_window:
                expired = self._id_order.popleft()
                self._ids.pop(expired, None)
            self._stream_state[key] = (epoch, sequence, event_time)
            self._queue.append(record)
            return StreamResult(StreamStatus.ACCEPTED, identity, len(self._queue), "record admitted")

    def drain_until(self, watermark_ns: int, *, max_items: int = 256):
        if watermark_ns < 0 or max_items < 1:
            raise ValueError("invalid drain watermark or item limit")
        with self._lock:
            ready, pending = [], []
            for record in self._queue:
                upper = (record.event_time_ns + record.timestamp_uncertainty_ns
                         if isinstance(record, ObservationPacket)
                         else (record.executed_at_ns if record.executed_at_ns is not None else record.created_at_ns))
                (ready if upper <= watermark_ns else pending).append(record)
            ready.sort(key=lambda x: (self._time(x), self._id(x)))
            selected = ready[:max_items]
            selected_ids = {self._id(x) for x in selected}
            self._queue = [x for x in self._queue if self._id(x) not in selected_ids]
            return tuple(selected)


__all__ = ["StreamStatus","StreamResult","CausalStreamBuffer"]
