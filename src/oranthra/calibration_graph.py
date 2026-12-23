"""Immutable calibration records and dependency-aware invalidation.

The graph evaluates calibration validity against a declared current configuration,
time and change-trigger set. It does not perform physical calibration, authenticate
instruments, grant command authority, or prove that measurements are true.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import math
import re
from typing import Any, Iterable, Mapping


_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class CalibrationLevel(str, Enum):
    C0_REFERENCE = "CAL-C0"
    C1_CHANNEL_TRANSFER = "CAL-C1"
    C2_TIME_GEOMETRY = "CAL-C2"
    C3_MODEL_UNCERTAINTY = "CAL-C3"
    C4_USER_TASK_ADAPTATION = "CAL-C4"
    C5_ENVIRONMENTAL_REVALIDATION = "CAL-C5"


class EvidenceClass(str, Enum):
    ANALYTIC_ESTIMATE = "analytic_estimate"
    SYNTHETIC_FIXTURE = "synthetic_fixture"
    SIMULATION = "simulation"
    IMPORTED_PUBLIC_DATA = "imported_public_data"
    MEASURED_BENCH = "measured_bench"
    MEASURED_USER_PILOT = "measured_user_pilot"
    DERIVED = "derived"
    INDEPENDENT_REPLICATION = "independent_replication"


class CalibrationStatus(str, Enum):
    VALID = "valid"
    NOT_YET_VALID = "not_yet_valid"
    EXPIRED = "expired"
    STALE = "stale"
    UNVERIFIED = "unverified"
    DEPENDENCY_INVALID = "dependency_invalid"


@dataclass(frozen=True)
class CalibrationRecord:
    record_id: str
    level: CalibrationLevel
    kind: str
    parent_ids: tuple[str, ...]
    fingerprints: tuple[tuple[str, str], ...]
    invalidation_triggers: tuple[str, ...]
    created_at_ns: int
    valid_from_ns: int
    valid_until_ns: int | None
    evidence_class: EvidenceClass
    source_sha256: tuple[str, ...] = ()
    units: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        for name in ("record_id", "kind"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.level, CalibrationLevel):
            raise ValueError("level must be a CalibrationLevel")
        if not isinstance(self.evidence_class, EvidenceClass):
            raise ValueError("evidence_class must be an EvidenceClass")

        for name, items in (
            ("parent_ids", self.parent_ids),
            ("invalidation_triggers", self.invalidation_triggers),
            ("source_sha256", self.source_sha256),
        ):
            if not isinstance(items, tuple):
                raise ValueError(f"{name} must be an immutable tuple")
            if any(not isinstance(item, str) or not item.strip() for item in items):
                raise ValueError(f"{name} must contain non-empty strings")
            if len(items) != len(set(items)):
                raise ValueError(f"{name} must not contain duplicates")

        if self.record_id in self.parent_ids:
            raise ValueError("a calibration record cannot be its own parent")
        if not self.invalidation_triggers:
            raise ValueError("at least one explicit invalidation trigger is required")

        for name in ("created_at_ns", "valid_from_ns"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.valid_until_ns is not None:
            if type(self.valid_until_ns) is not int or self.valid_until_ns <= self.valid_from_ns:
                raise ValueError("valid_until_ns must be greater than valid_from_ns")

        if not isinstance(self.fingerprints, tuple) or not self.fingerprints:
            raise ValueError("fingerprints must be a non-empty immutable tuple")
        fingerprint_keys = []
        for pair in self.fingerprints:
            if not isinstance(pair, tuple) or len(pair) != 2:
                raise ValueError("each fingerprint must be a (key, value) tuple")
            key, value = pair
            if not isinstance(key, str) or not key.strip():
                raise ValueError("fingerprint keys must be non-empty strings")
            if not isinstance(value, str) or not value.strip():
                raise ValueError("fingerprint values must be non-empty strings")
            fingerprint_keys.append(key)
        if len(fingerprint_keys) != len(set(fingerprint_keys)):
            raise ValueError("fingerprint keys must be unique")

        for digest in self.source_sha256:
            if not _SHA256.fullmatch(digest):
                raise ValueError("source_sha256 entries must be lowercase SHA-256 digests")

        if not isinstance(self.units, tuple):
            raise ValueError("units must be an immutable tuple")
        unit_keys = []
        for pair in self.units:
            if not isinstance(pair, tuple) or len(pair) != 2:
                raise ValueError("each unit entry must be a (quantity, SI unit) tuple")
            quantity, unit = pair
            if not isinstance(quantity, str) or not quantity.strip():
                raise ValueError("unit quantity keys must be non-empty strings")
            if not isinstance(unit, str) or not unit.strip():
                raise ValueError("unit values must be non-empty strings")
            unit_keys.append(quantity)
        if len(unit_keys) != len(set(unit_keys)):
            raise ValueError("unit quantity keys must be unique")

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "CalibrationRecord":
        """Parse the exact v1 schema shape; unknown or missing fields are rejected."""
        required = {
            "record_id", "level", "kind", "parent_ids", "fingerprints",
            "invalidation_triggers", "created_at_ns", "valid_from_ns",
            "valid_until_ns", "evidence_class", "source_sha256", "units",
        }
        if not isinstance(value, Mapping) or set(value) != required:
            raise ValueError("calibration mapping has missing or unsupported fields")
        if not isinstance(value["fingerprints"], Mapping):
            raise ValueError("fingerprints must be an object")
        if not isinstance(value["units"], Mapping):
            raise ValueError("units must be an object")
        if not isinstance(value["parent_ids"], list):
            raise ValueError("parent_ids must be an array")
        if not isinstance(value["invalidation_triggers"], list):
            raise ValueError("invalidation_triggers must be an array")
        if not isinstance(value["source_sha256"], list):
            raise ValueError("source_sha256 must be an array")
        return cls(
            record_id=value["record_id"],
            level=CalibrationLevel(value["level"]),
            kind=value["kind"],
            parent_ids=tuple(value["parent_ids"]),
            fingerprints=tuple(sorted(value["fingerprints"].items())),
            invalidation_triggers=tuple(sorted(value["invalidation_triggers"])),
            created_at_ns=value["created_at_ns"],
            valid_from_ns=value["valid_from_ns"],
            valid_until_ns=value["valid_until_ns"],
            evidence_class=EvidenceClass(value["evidence_class"]),
            source_sha256=tuple(sorted(value["source_sha256"])),
            units=tuple(sorted(value["units"].items())),
        )

    def to_mapping(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "level": self.level.value,
            "kind": self.kind,
            "parent_ids": list(self.parent_ids),
            "fingerprints": dict(self.fingerprints),
            "invalidation_triggers": list(self.invalidation_triggers),
            "created_at_ns": self.created_at_ns,
            "valid_from_ns": self.valid_from_ns,
            "valid_until_ns": self.valid_until_ns,
            "evidence_class": self.evidence_class.value,
            "source_sha256": list(self.source_sha256),
            "units": dict(self.units),
        }

    @property
    def record_sha256(self) -> str:
        payload = json.dumps(self.to_mapping(), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CalibrationAssessment:
    record_id: str
    status: CalibrationStatus
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class CalibrationAssessmentReport:
    evaluated_at_ns: int
    entries: tuple[CalibrationAssessment, ...]
    graph_sha256: str

    def status_for(self, record_id: str) -> CalibrationStatus:
        for entry in self.entries:
            if entry.record_id == record_id:
                return entry.status
        raise KeyError(record_id)

    @property
    def usable_ids(self) -> tuple[str, ...]:
        return tuple(entry.record_id for entry in self.entries if entry.status is CalibrationStatus.VALID)

    @property
    def invalidated_ids(self) -> tuple[str, ...]:
        return tuple(entry.record_id for entry in self.entries if entry.status is not CalibrationStatus.VALID)

    @property
    def direct_invalidated_ids(self) -> tuple[str, ...]:
        return tuple(
            entry.record_id for entry in self.entries
            if entry.status in {
                CalibrationStatus.NOT_YET_VALID, CalibrationStatus.EXPIRED,
                CalibrationStatus.STALE, CalibrationStatus.UNVERIFIED,
            }
        )

    @property
    def dependent_invalidated_ids(self) -> tuple[str, ...]:
        return tuple(
            entry.record_id for entry in self.entries
            if entry.status is CalibrationStatus.DEPENDENCY_INVALID
        )

    def is_usable(self, record_id: str) -> bool:
        return self.status_for(record_id) is CalibrationStatus.VALID

    @property
    def authorizes_execution(self) -> bool:
        """Calibration validity is evidence state, never command authority."""
        return False


class CalibrationGraph:
    """Immutable-record DAG with deterministic, dependency-aware assessment."""

    def __init__(self, records: Iterable[CalibrationRecord]) -> None:
        record_map: dict[str, CalibrationRecord] = {}
        for record in records:
            if not isinstance(record, CalibrationRecord):
                raise TypeError("records must contain CalibrationRecord instances")
            if record.record_id in record_map:
                raise ValueError(f"duplicate calibration record: {record.record_id}")
            record_map[record.record_id] = record

        for record in record_map.values():
            missing = set(record.parent_ids) - set(record_map)
            if missing:
                raise ValueError(
                    f"calibration record {record.record_id} has missing parents: {', '.join(sorted(missing))}"
                )

        self._records = record_map
        self._order = self._topological_order()

    def _topological_order(self) -> tuple[str, ...]:
        indegree = {record_id: 0 for record_id in self._records}
        children: dict[str, list[str]] = {record_id: [] for record_id in self._records}
        for record_id, record in self._records.items():
            indegree[record_id] = len(record.parent_ids)
            for parent_id in record.parent_ids:
                children[parent_id].append(record_id)

        ready = sorted(record_id for record_id, degree in indegree.items() if degree == 0)
        order: list[str] = []
        while ready:
            record_id = ready.pop(0)
            order.append(record_id)
            for child_id in sorted(children[record_id]):
                indegree[child_id] -= 1
                if indegree[child_id] == 0:
                    ready.append(child_id)
                    ready.sort()
        if len(order) != len(self._records):
            raise ValueError("calibration dependency graph contains a cycle")
        return tuple(order)

    @property
    def records(self) -> tuple[CalibrationRecord, ...]:
        return tuple(self._records[record_id] for record_id in self._order)

    @property
    def graph_sha256(self) -> str:
        payload = [self._records[record_id].to_mapping() for record_id in self._order]
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def assess(
        self,
        *,
        current_fingerprints: Mapping[str, str],
        changed_triggers: Iterable[str] = (),
        now_ns: int,
    ) -> CalibrationAssessmentReport:
        """Assess all records against a configuration snapshot.

        Missing current fingerprints are UNVERIFIED and therefore unusable.
        Direct invalidity propagates only along explicit parent edges.
        """
        if type(now_ns) is not int or now_ns < 0:
            raise ValueError("now_ns must be a non-negative integer")
        if not isinstance(current_fingerprints, Mapping):
            raise TypeError("current_fingerprints must be a mapping")
        for key, value in current_fingerprints.items():
            if not isinstance(key, str) or not key.strip():
                raise ValueError("current fingerprint keys must be non-empty strings")
            if not isinstance(value, str) or not value.strip():
                raise ValueError("current fingerprint values must be non-empty strings")

        triggers = frozenset(changed_triggers)
        if any(not isinstance(item, str) or not item.strip() for item in triggers):
            raise ValueError("changed_triggers must contain non-empty strings")

        status_by_id: dict[str, CalibrationStatus] = {}
        entries: list[CalibrationAssessment] = []
        for record_id in self._order:
            record = self._records[record_id]
            reasons: list[str] = []

            if now_ns < record.valid_from_ns:
                status = CalibrationStatus.NOT_YET_VALID
                reasons.append("validity interval has not started")
            elif record.valid_until_ns is not None and now_ns >= record.valid_until_ns:
                status = CalibrationStatus.EXPIRED
                reasons.append("validity interval has ended")
            else:
                triggered = sorted(set(record.invalidation_triggers) & triggers)
                expected = dict(record.fingerprints)
                missing = sorted(set(expected) - set(current_fingerprints))
                mismatched = sorted(
                    key for key, value in expected.items()
                    if key in current_fingerprints and current_fingerprints[key] != value
                )

                if triggered or mismatched:
                    status = CalibrationStatus.STALE
                    if triggered:
                        reasons.append("invalidation triggers: " + ", ".join(triggered))
                    if mismatched:
                        reasons.append("fingerprint mismatch: " + ", ".join(mismatched))
                elif missing:
                    status = CalibrationStatus.UNVERIFIED
                    reasons.append("current fingerprints missing: " + ", ".join(missing))
                else:
                    invalid_parents = sorted(
                        parent_id for parent_id in record.parent_ids
                        if status_by_id[parent_id] is not CalibrationStatus.VALID
                    )
                    if invalid_parents:
                        status = CalibrationStatus.DEPENDENCY_INVALID
                        reasons.append("invalid parent records: " + ", ".join(invalid_parents))
                    else:
                        status = CalibrationStatus.VALID

            status_by_id[record_id] = status
            entries.append(CalibrationAssessment(record_id, status, tuple(reasons)))

        return CalibrationAssessmentReport(now_ns, tuple(entries), self.graph_sha256)
