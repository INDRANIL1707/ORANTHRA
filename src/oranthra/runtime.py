"""Crash-recoverable hash-chained journal and idempotent outbox reference.

Provider effects are at-least-once: an external call can succeed immediately
before a process crashes. The outbox therefore requires downstream idempotency
keys and reconciliation; it does not promise distributed exactly-once effects.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import os
from pathlib import Path
import threading
import time
from typing import Any


_GENESIS = "0" * 64


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("journal values must be finite JSON-compatible data") from exc


@dataclass(frozen=True)
class JournalRecord:
    sequence: int
    timestamp_ns: int
    event_type: str
    payload: dict[str, Any]
    previous_hash: str
    record_hash: str


class DurableJournal:
    """Single-writer append-only JSONL journal with fsync and hash-chain verification.

    If the last line is incomplete, startup truncates only that final fragment;
    corruption in any complete record or interior chain link is fatal. Use an
    external process lock if more than one process may write the same path.
    """
    def __init__(self, path: str | Path, *, recover_trailing_fragment: bool = True):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.records: list[JournalRecord] = []
        self._last_hash = _GENESIS
        self.path.touch(exist_ok=True)
        self._load(recover_trailing_fragment=recover_trailing_fragment)

    def _load(self, *, recover_trailing_fragment: bool) -> None:
        raw = self.path.read_bytes()
        if raw and not raw.endswith(b"\n"):
            if not recover_trailing_fragment:
                raise ValueError("journal ends with an incomplete JSONL record")
            last_newline = raw.rfind(b"\n")
            raw = raw[:last_newline + 1] if last_newline >= 0 else b""
            with self.path.open("r+b") as handle:
                handle.truncate(len(raw))
                handle.flush()
                os.fsync(handle.fileno())
        self.records = []
        self._last_hash = _GENESIS
        for expected_sequence, line in enumerate(raw.splitlines(), start=1):
            try:
                envelope = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid complete journal JSON at record {expected_sequence}") from exc
            required = {"sequence", "timestamp_ns", "event_type", "payload", "previous_hash", "record_hash"}
            if not isinstance(envelope, dict) or set(envelope) != required:
                raise ValueError(f"invalid journal envelope at record {expected_sequence}")
            body = {key: envelope[key] for key in ("sequence", "timestamp_ns", "event_type", "payload", "previous_hash")}
            actual_hash = hashlib.sha256(_canonical(body)).hexdigest()
            if envelope["sequence"] != expected_sequence:
                raise ValueError(f"journal sequence discontinuity at record {expected_sequence}")
            if envelope["previous_hash"] != self._last_hash:
                raise ValueError(f"journal hash-chain predecessor mismatch at record {expected_sequence}")
            if envelope["record_hash"] != actual_hash:
                raise ValueError(f"journal hash mismatch at record {expected_sequence}")
            if not isinstance(envelope["payload"], dict) or not isinstance(envelope["event_type"], str) or not envelope["event_type"]:
                raise ValueError(f"invalid event payload/type at record {expected_sequence}")
            if isinstance(envelope["timestamp_ns"], bool) or not isinstance(envelope["timestamp_ns"], int) or envelope["timestamp_ns"] < 0:
                raise ValueError(f"invalid timestamp at record {expected_sequence}")
            record = JournalRecord(
                envelope["sequence"], envelope["timestamp_ns"], envelope["event_type"],
                envelope["payload"], envelope["previous_hash"], envelope["record_hash"],
            )
            self.records.append(record)
            self._last_hash = record.record_hash

    @property
    def last_hash(self) -> str:
        return self._last_hash

    @property
    def sequence(self) -> int:
        return len(self.records)

    def append(self, event_type: str, payload: dict[str, Any], *, timestamp_ns: int | None = None) -> JournalRecord:
        if not isinstance(event_type, str) or not event_type.strip():
            raise ValueError("event_type is required")
        if not isinstance(payload, dict):
            raise ValueError("payload must be a dictionary")
        # Validate and take a JSON round-trip copy to detach caller-owned mutables.
        payload_copy = json.loads(_canonical(payload))
        ts = time.time_ns() if timestamp_ns is None else timestamp_ns
        if isinstance(ts, bool) or not isinstance(ts, int) or ts < 0:
            raise ValueError("timestamp_ns must be a non-negative integer")
        with self._lock:
            body = {
                "sequence": len(self.records) + 1,
                "timestamp_ns": ts,
                "event_type": event_type.strip(),
                "payload": payload_copy,
                "previous_hash": self._last_hash,
            }
            record_hash = hashlib.sha256(_canonical(body)).hexdigest()
            envelope = {**body, "record_hash": record_hash}
            line = _canonical(envelope) + b"\n"
            # Durable-before-visible: don't update in-memory state before fsync succeeds.
            with self.path.open("ab") as handle:
                handle.write(line)
                handle.flush()
                os.fsync(handle.fileno())
            record = JournalRecord(
                body["sequence"], ts, body["event_type"], payload_copy, self._last_hash, record_hash,
            )
            self.records.append(record)
            self._last_hash = record_hash
            return record

    def verify(self) -> bool:
        with self._lock:
            expected = _GENESIS
            for index, record in enumerate(self.records, start=1):
                body = {
                    "sequence": record.sequence, "timestamp_ns": record.timestamp_ns,
                    "event_type": record.event_type, "payload": record.payload,
                    "previous_hash": record.previous_hash,
                }
                digest = hashlib.sha256(_canonical(body)).hexdigest()
                if record.sequence != index or record.previous_hash != expected or record.record_hash != digest:
                    return False
                expected = digest
            return expected == self._last_hash


class OutboxStatus(str, Enum):
    PENDING = "pending"
    LEASED = "leased"
    RETRYABLE = "retryable"
    SUCCEEDED = "succeeded"
    DEAD_LETTER = "dead_letter"


@dataclass(frozen=True)
class OutboxItem:
    item_id: str
    idempotency_key: str
    provider_id: str
    operation: str
    payload: dict[str, Any]
    status: OutboxStatus
    attempts: int
    lease_owner: str | None
    lease_until_ns: int | None
    next_attempt_ns: int
    last_error: str | None


class DurableOutbox:
    """Journal-derived provider outbox with idempotency, leases and retry state."""
    def __init__(self, journal: DurableJournal):
        self.journal = journal
        self._items: dict[str, dict[str, Any]] = {}
        self._key_to_id: dict[str, str] = {}
        self._replay()

    def _replay(self) -> None:
        self._items, self._key_to_id = {}, {}
        for record in self.journal.records:
            p = record.payload
            if record.event_type == "outbox.enqueued":
                key, item_id = p["idempotency_key"], p["item_id"]
                if key in self._key_to_id and self._key_to_id[key] != item_id:
                    raise ValueError("journal contains conflicting outbox idempotency keys")
                self._key_to_id[key] = item_id
                self._items[item_id] = {
                    "item_id": item_id, "idempotency_key": key, "provider_id": p["provider_id"],
                    "operation": p["operation"], "payload": p["payload"], "status": OutboxStatus.PENDING,
                    "attempts": 0, "lease_owner": None, "lease_until_ns": None,
                    "next_attempt_ns": p["created_at_ns"], "last_error": None,
                }
            elif record.event_type == "outbox.claimed":
                item = self._items.get(p["item_id"])
                if item is None:
                    raise ValueError("outbox claim precedes enqueue")
                item.update(status=OutboxStatus.LEASED, attempts=p["attempts"],
                            lease_owner=p["owner"], lease_until_ns=p["lease_until_ns"])
            elif record.event_type == "outbox.resolved":
                item = self._items.get(p["item_id"])
                if item is None:
                    raise ValueError("outbox resolve precedes enqueue")
                item.update(status=OutboxStatus(p["status"]), lease_owner=None, lease_until_ns=None,
                            next_attempt_ns=p["next_attempt_ns"], last_error=p["error"])
            else:
                continue

    def _snapshot(self, item: dict[str, Any]) -> OutboxItem:
        return OutboxItem(**item)

    def get(self, idempotency_key: str) -> OutboxItem | None:
        item_id = self._key_to_id.get(idempotency_key)
        return None if item_id is None else self._snapshot(self._items[item_id])

    def enqueue(
        self, *, idempotency_key: str, provider_id: str, operation: str,
        payload: dict[str, Any], now_ns: int,
    ) -> OutboxItem:
        for name, value in (("idempotency_key", idempotency_key), ("provider_id", provider_id), ("operation", operation)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if now_ns < 0:
            raise ValueError("now_ns must be non-negative")
        payload_copy = json.loads(_canonical(payload))
        existing = self.get(idempotency_key)
        if existing is not None:
            if (existing.provider_id, existing.operation, existing.payload) != (provider_id, operation, payload_copy):
                raise ValueError("idempotency key reused with a different provider operation or payload")
            return existing
        item_id = hashlib.sha256(f"{provider_id}\0{idempotency_key}".encode("utf-8")).hexdigest()[:24]
        self.journal.append("outbox.enqueued", {
            "item_id": item_id, "idempotency_key": idempotency_key, "provider_id": provider_id,
            "operation": operation, "payload": payload_copy, "created_at_ns": now_ns,
        }, timestamp_ns=now_ns)
        self._replay()
        return self._snapshot(self._items[item_id])

    def claim(self, *, owner: str, now_ns: int, lease_duration_ns: int) -> OutboxItem | None:
        if not owner.strip() or now_ns < 0 or lease_duration_ns < 1:
            raise ValueError("owner, non-negative now_ns and positive lease duration are required")
        eligible = []
        for item in self._items.values():
            pending = item["status"] in {OutboxStatus.PENDING, OutboxStatus.RETRYABLE} and item["next_attempt_ns"] <= now_ns
            expired_lease = item["status"] is OutboxStatus.LEASED and item["lease_until_ns"] is not None and item["lease_until_ns"] <= now_ns
            if pending or expired_lease:
                eligible.append(item)
        if not eligible:
            return None
        item = min(eligible, key=lambda x: (x["next_attempt_ns"], x["item_id"]))
        attempts = item["attempts"] + 1
        until = now_ns + lease_duration_ns
        self.journal.append("outbox.claimed", {
            "item_id": item["item_id"], "owner": owner, "attempts": attempts, "lease_until_ns": until,
        }, timestamp_ns=now_ns)
        self._replay()
        return self._snapshot(self._items[item["item_id"]])

    def resolve(
        self, *, item_id: str, owner: str, outcome: OutboxStatus, now_ns: int,
        error: str | None = None, next_attempt_ns: int | None = None,
    ) -> OutboxItem:
        if outcome not in {OutboxStatus.SUCCEEDED, OutboxStatus.RETRYABLE, OutboxStatus.DEAD_LETTER}:
            raise ValueError("outcome must be succeeded, retryable or dead_letter")
        item = self._items.get(item_id)
        if item is None:
            raise KeyError(item_id)
        if item["status"] is not OutboxStatus.LEASED or item["lease_owner"] != owner:
            raise ValueError("worker does not own the active outbox lease")
        if item["lease_until_ns"] is None or now_ns >= item["lease_until_ns"]:
            raise ValueError("outbox lease expired; stale workers may not resolve it")
        retry_at = next_attempt_ns if next_attempt_ns is not None else now_ns
        if outcome is OutboxStatus.RETRYABLE and retry_at <= now_ns:
            raise ValueError("retryable outcome requires a future next_attempt_ns")
        if outcome is not OutboxStatus.RETRYABLE:
            retry_at = now_ns
        if error is not None and (not isinstance(error, str) or len(error) > 2048):
            raise ValueError("error must be a string of at most 2048 characters")
        self.journal.append("outbox.resolved", {
            "item_id": item_id, "status": outcome.value, "next_attempt_ns": retry_at,
            "error": error,
        }, timestamp_ns=now_ns)
        self._replay()
        return self._snapshot(self._items[item_id])
