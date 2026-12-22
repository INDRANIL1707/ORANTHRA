"""Durable event publication for calibration validity transitions.

Events are append-only audit facts derived from a calibration assessment. They do
not mutate calibration records, attest physical truth, or grant command authority.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any, Protocol

from oranthra.calibration_graph import (
    CalibrationAssessmentReport,
    CalibrationGraph,
    CalibrationStatus,
)


class JournalAppender(Protocol):
    records: list[Any]

    def append(
        self, event_type: str, payload: dict[str, Any], *, timestamp_ns: int | None = None
    ) -> Any: ...


@dataclass(frozen=True)
class CalibrationTransition:
    event_id: str
    record_id: str
    previous_status: CalibrationStatus | None
    current_status: CalibrationStatus
    journal_sequence: int
    journal_hash: str


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("calibration event payload must be finite JSON-compatible data") from exc


class CalibrationEventPublisher:
    """Publish only status changes, replaying journal state after restart."""

    EVENT_TYPE = "calibration.status_changed"

    def __init__(self, graph: CalibrationGraph, journal: JournalAppender):
        if not isinstance(graph, CalibrationGraph):
            raise TypeError("graph must be a CalibrationGraph")
        if not hasattr(journal, "records") or not callable(getattr(journal, "append", None)):
            raise TypeError("journal must expose records and append()")
        self.graph = graph
        self.journal = journal
        self._records = {record.record_id: record for record in graph.records}

    def _latest_statuses(self) -> dict[str, CalibrationStatus]:
        latest: dict[str, CalibrationStatus] = {}
        for record in self.journal.records:
            if getattr(record, "event_type", None) != self.EVENT_TYPE:
                continue
            payload = getattr(record, "payload", None)
            if not isinstance(payload, dict):
                raise ValueError("calibration journal event payload must be an object")
            required = {
                "event_id", "record_id", "record_sha256", "graph_sha256",
                "previous_status", "current_status", "reasons", "observed_at_ns",
            }
            if set(payload) != required:
                raise ValueError("calibration journal event has missing or unsupported fields")
            event_body = {key: value for key, value in payload.items() if key != "event_id"}
            expected_event_id = hashlib.sha256(_canonical(event_body)).hexdigest()
            if payload["event_id"] != expected_event_id:
                raise ValueError("calibration journal event identity hash mismatch")
            record_id = payload["record_id"]
            for digest_name in ("record_sha256", "graph_sha256"):
                digest = payload[digest_name]
                if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                    raise ValueError(f"journal {digest_name} is not a lowercase SHA-256 digest")
            # The journal can span multiple graph revisions. Historical events
            # for records no longer in the active graph remain auditable but do
            # not participate in the active graph's status cache.
            if record_id not in self._records:
                continue
            calibration_record = self._records[record_id]
            if payload["record_sha256"] != calibration_record.record_sha256:
                raise ValueError(f"journal calibration record hash mismatch: {record_id}")
            try:
                current = CalibrationStatus(payload["current_status"])
                previous_raw = payload["previous_status"]
                previous = None if previous_raw is None else CalibrationStatus(previous_raw)
            except (TypeError, ValueError) as exc:
                raise ValueError("journal contains an unknown calibration status") from exc
            if not isinstance(payload["reasons"], list) or any(not isinstance(x, str) for x in payload["reasons"]):
                raise ValueError("journal event reasons must be an array of strings")
            observed = payload["observed_at_ns"]
            if type(observed) is not int or observed < 0:
                raise ValueError("journal event time must be a non-negative integer")
            # A hash-chained journal is authoritative for ordering. Ensure the
            # status transition is internally consistent for this record.
            if latest.get(record_id) != previous:
                raise ValueError(f"calibration status transition predecessor mismatch: {record_id}")
            latest[record_id] = current
        return latest

    def publish(
        self, report: CalibrationAssessmentReport
    ) -> tuple[CalibrationTransition, ...]:
        """Append one journal event per changed record status.

        Restart/retry is idempotent because the latest status is replayed from
        the durable journal before any event is appended.
        """
        if not isinstance(report, CalibrationAssessmentReport):
            raise TypeError("report must be a CalibrationAssessmentReport")
        if report.graph_sha256 != self.graph.graph_sha256:
            raise ValueError("assessment report belongs to a different calibration graph")

        latest = self._latest_statuses()
        transitions: list[CalibrationTransition] = []
        for entry in report.entries:
            record = self._records.get(entry.record_id)
            if record is None:
                raise ValueError(f"assessment contains unknown calibration record: {entry.record_id}")
            previous = latest.get(entry.record_id)
            current = entry.status
            if previous is current:
                continue

            body = {
                "record_id": entry.record_id,
                "record_sha256": record.record_sha256,
                "graph_sha256": self.graph.graph_sha256,
                "previous_status": None if previous is None else previous.value,
                "current_status": current.value,
                "reasons": list(entry.reasons),
                "observed_at_ns": report.evaluated_at_ns,
            }
            event_id = hashlib.sha256(_canonical(body)).hexdigest()
            payload = {"event_id": event_id, **body}
            journal_record = self.journal.append(
                self.EVENT_TYPE, payload, timestamp_ns=report.evaluated_at_ns
            )
            latest[entry.record_id] = current
            transitions.append(CalibrationTransition(
                event_id=event_id,
                record_id=entry.record_id,
                previous_status=previous,
                current_status=current,
                journal_sequence=journal_record.sequence,
                journal_hash=journal_record.record_hash,
            ))
        return tuple(transitions)
