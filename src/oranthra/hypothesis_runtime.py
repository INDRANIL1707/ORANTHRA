"""OS-side bounded inbox for semantic intent hypotheses.

Hypotheses are proposal/context objects, not IntentEvidence. This store never
converts a hypothesis into command/target/activation evidence and exposes no
command, authorization, capability, permit or provider-execution operation.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import math
import threading
from types import MappingProxyType
from typing import Mapping


def _text(value: object, name: str, *, optional: bool = False) -> None:
    if optional and value is None:
        return
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _uint(value: object, name: str, *, positive: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < (1 if positive else 0):
        raise ValueError(f"{name} must be a {'positive' if positive else 'non-negative'} integer")


def _json_value(value: object, path: str = "parameters") -> object:
    """Validate JSON-compatible, finite provider-neutral proposal parameters."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{path} contains a non-finite number")
        return value
    if isinstance(value, (list, tuple)):
        return [_json_value(item, f"{path}[]") for item in value]
    if isinstance(value, Mapping):
        copied: dict[str, object] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError(f"{path} object keys must be strings")
            copied[key] = _json_value(item, f"{path}.{key}")
        return copied
    raise ValueError(f"{path} contains a non-JSON value")


def _freeze_json_value(value: object) -> object:
    if isinstance(value, dict):
        return MappingProxyType({
            key: _freeze_json_value(item) for key, item in value.items()
        })
    if isinstance(value, list):
        return tuple(_freeze_json_value(item) for item in value)
    return value


class HypothesisRisk(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    IRREVERSIBLE = "irreversible"
    UNCLASSIFIED = "unclassified"


class HypothesisStatus(str, Enum):
    PROPOSED = "proposed"
    NEEDS_DISAMBIGUATION = "needs_disambiguation"
    ABSTAINED = "abstained"
    EXPIRED = "expired"


@dataclass(frozen=True)
class IntentHypothesis:
    """Validated OS semantic proposal. Deliberately not an IntentEvidence subtype."""

    intent_id: str
    candidate_id: str
    goal: str
    action: str | None
    target_ref: str | None
    parameters: Mapping[str, object]
    evidence_refs: tuple[str, ...]
    producer_layer: str
    producer_component_id: str
    producer_version: str
    run_id: str
    created_at_ns: int
    expires_at_ns: int
    risk: HypothesisRisk
    status: HypothesisStatus
    reason_codes: tuple[str, ...]
    parent_intent_id: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "intent_id", "candidate_id", "goal", "producer_component_id",
            "producer_version", "run_id",
        ):
            _text(getattr(self, name), name)
        _text(self.action, "action", optional=True)
        _text(self.target_ref, "target_ref", optional=True)
        _text(self.parent_intent_id, "parent_intent_id", optional=True)
        _text(self.producer_layer, "producer_layer")
        if self.producer_layer not in {
            "interaction_model", "kernelized_intelligence", "os_adapter"
        }:
            raise ValueError("unsupported hypothesis producer layer")
        _uint(self.created_at_ns, "created_at_ns")
        _uint(self.expires_at_ns, "expires_at_ns", positive=True)
        if self.expires_at_ns <= self.created_at_ns:
            raise ValueError("hypothesis expiry must follow creation time")
        safe_integer_max = 9_007_199_254_740_991
        if self.created_at_ns > safe_integer_max or self.expires_at_ns > safe_integer_max:
            raise ValueError("hypothesis timestamps exceed the os.intent-hypothesis.v1 safe integer limit")
        if not isinstance(self.risk, HypothesisRisk):
            raise ValueError("risk must use HypothesisRisk")
        if not isinstance(self.status, HypothesisStatus):
            raise ValueError("status must use HypothesisStatus")
        if not isinstance(self.parameters, Mapping):
            raise ValueError("parameters must be a mapping")
        normalized_parameters = _json_value(self.parameters)
        if not isinstance(normalized_parameters, dict):
            raise ValueError("parameters must be a JSON object")
        object.__setattr__(
            self, "parameters", _freeze_json_value(normalized_parameters)
        )
        if self.status is HypothesisStatus.PROPOSED and self.action is None:
            raise ValueError("proposed hypothesis must identify an action")
        if not isinstance(self.evidence_refs, tuple) or not self.evidence_refs:
            raise ValueError("evidence_refs must be a non-empty tuple")
        if any(not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs):
            raise ValueError("evidence_refs must contain non-empty strings")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("evidence_refs must be unique")
        if not isinstance(self.reason_codes, tuple):
            raise ValueError("reason_codes must be a tuple")
        if any(not isinstance(code, str) or not code.strip() for code in self.reason_codes):
            raise ValueError("reason_codes must contain non-empty strings")
        if len(set(self.reason_codes)) != len(self.reason_codes):
            raise ValueError("reason_codes must be unique")

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "os.intent-hypothesis.v1",
            "intent_id": self.intent_id,
            "candidate_id": self.candidate_id,
            "parent_intent_id": self.parent_intent_id,
            "goal": self.goal,
            "action": self.action,
            "target_ref": self.target_ref,
            "parameters": _json_value(self.parameters),
            "evidence_refs": list(self.evidence_refs),
            "producer": {
                "layer": self.producer_layer,
                "component_id": self.producer_component_id,
                "version": self.producer_version,
                "run_id": self.run_id,
            },
            "created_at_ns": self.created_at_ns,
            "expires_at_ns": self.expires_at_ns,
            "risk": self.risk.value,
            "status": self.status.value,
            "reason_codes": list(self.reason_codes),
        }

    @property
    def fingerprint(self) -> str:
        canonical = json.dumps(
            self.to_dict(), sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> "IntentHypothesis":
        if not isinstance(value, Mapping):
            raise ValueError("hypothesis payload must be a mapping")
        if value.get("schema_version") != "os.intent-hypothesis.v1":
            raise ValueError("unsupported hypothesis schema_version")
        allowed_fields = {
            "schema_version", "intent_id", "candidate_id", "parent_intent_id",
            "goal", "action", "target_ref", "parameters", "evidence_refs",
            "producer", "created_at_ns", "expires_at_ns", "risk", "status",
            "reason_codes",
        }
        unknown_fields = set(value).difference(allowed_fields)
        missing_fields = allowed_fields.difference(value).difference({"parent_intent_id"})
        if unknown_fields or missing_fields:
            raise ValueError(
                f"hypothesis fields mismatch: unknown={sorted(unknown_fields)}, "
                f"missing={sorted(missing_fields)}"
            )
        producer = value.get("producer")
        if not isinstance(producer, Mapping):
            raise ValueError("producer must be an object")
        producer_fields = {"layer", "component_id", "version", "run_id"}
        if set(producer) != producer_fields:
            raise ValueError("producer fields must match os.intent-hypothesis.v1")
        evidence_refs = value.get("evidence_refs")
        reason_codes = value.get("reason_codes")
        parameters = value.get("parameters")
        if not isinstance(evidence_refs, (list, tuple)):
            raise ValueError("evidence_refs must be an array")
        if not isinstance(reason_codes, (list, tuple)):
            raise ValueError("reason_codes must be an array")
        if not isinstance(parameters, Mapping):
            raise ValueError("parameters must be an object")
        try:
            risk = HypothesisRisk(str(value.get("risk")))
            status = HypothesisStatus(str(value.get("status")))
        except ValueError as exc:
            raise ValueError("unknown hypothesis risk/status") from exc
        return cls(
            intent_id=value.get("intent_id"),  # type: ignore[arg-type]
            candidate_id=value.get("candidate_id"),  # type: ignore[arg-type]
            parent_intent_id=value.get("parent_intent_id"),  # type: ignore[arg-type]
            goal=value.get("goal"),  # type: ignore[arg-type]
            action=value.get("action"),  # type: ignore[arg-type]
            target_ref=value.get("target_ref"),  # type: ignore[arg-type]
            parameters=parameters,
            evidence_refs=tuple(evidence_refs),
            producer_layer=producer.get("layer"),  # type: ignore[arg-type]
            producer_component_id=producer.get("component_id"),  # type: ignore[arg-type]
            producer_version=producer.get("version"),  # type: ignore[arg-type]
            run_id=producer.get("run_id"),  # type: ignore[arg-type]
            created_at_ns=value.get("created_at_ns"),  # type: ignore[arg-type]
            expires_at_ns=value.get("expires_at_ns"),  # type: ignore[arg-type]
            risk=risk,
            status=status,
            reason_codes=tuple(reason_codes),
        )


class HypothesisAdmissionStatus(str, Enum):
    ACCEPTED = "accepted"
    DUPLICATE = "duplicate"
    EXPIRED = "expired"
    FUTURE_DATED = "future_dated"
    CONFLICT = "conflict"
    CAPACITY_REACHED = "capacity_reached"


@dataclass(frozen=True)
class HypothesisAdmission:
    status: HypothesisAdmissionStatus
    intent_id: str
    reason: str


class IntentHypothesisStore:
    """TTL-bounded hypothesis inbox with replay/conflict detection.

    This store is intentionally not consulted by IntentArbiter or
    IntentCommandBridge. Its public API exposes proposal retrieval only.
    """

    def __init__(
        self,
        *,
        max_hypotheses: int = 4096,
        max_ttl_ns: int = 60_000_000_000,
    ) -> None:
        _uint(max_hypotheses, "max_hypotheses", positive=True)
        _uint(max_ttl_ns, "max_ttl_ns", positive=True)
        self.max_hypotheses = max_hypotheses
        self.max_ttl_ns = max_ttl_ns
        self._items: OrderedDict[str, IntentHypothesis] = OrderedDict()
        self._fingerprints: dict[str, str] = {}
        self._lock = threading.RLock()

    def _prune_locked(self, now_ns: int) -> int:
        expired = [
            intent_id for intent_id, hypothesis in self._items.items()
            if now_ns >= hypothesis.expires_at_ns
        ]
        for intent_id in expired:
            self._items.pop(intent_id, None)
            self._fingerprints.pop(intent_id, None)
        return len(expired)

    def submit(
        self,
        hypothesis: IntentHypothesis,
        *,
        now_ns: int,
    ) -> HypothesisAdmission:
        if not isinstance(hypothesis, IntentHypothesis):
            raise ValueError("hypothesis must be an IntentHypothesis")
        _uint(now_ns, "now_ns")
        if hypothesis.created_at_ns > now_ns:
            return HypothesisAdmission(
                HypothesisAdmissionStatus.FUTURE_DATED,
                hypothesis.intent_id,
                "hypothesis creation time is later than the OS monotonic clock",
            )
        if now_ns >= hypothesis.expires_at_ns:
            return HypothesisAdmission(
                HypothesisAdmissionStatus.EXPIRED,
                hypothesis.intent_id,
                "hypothesis is already expired",
            )
        if hypothesis.expires_at_ns - hypothesis.created_at_ns > self.max_ttl_ns:
            raise ValueError("hypothesis lifetime exceeds configured inbox TTL")
        fingerprint = hypothesis.fingerprint
        with self._lock:
            self._prune_locked(now_ns)
            previous = self._fingerprints.get(hypothesis.intent_id)
            if previous is not None:
                if previous == fingerprint:
                    return HypothesisAdmission(
                        HypothesisAdmissionStatus.DUPLICATE,
                        hypothesis.intent_id,
                        "identical hypothesis already exists",
                    )
                return HypothesisAdmission(
                    HypothesisAdmissionStatus.CONFLICT,
                    hypothesis.intent_id,
                    "intent_id was reused with different hypothesis content",
                )
            if len(self._items) >= self.max_hypotheses:
                return HypothesisAdmission(
                    HypothesisAdmissionStatus.CAPACITY_REACHED,
                    hypothesis.intent_id,
                    "hypothesis inbox is at capacity",
                )
            self._items[hypothesis.intent_id] = hypothesis
            self._fingerprints[hypothesis.intent_id] = fingerprint
            return HypothesisAdmission(
                HypothesisAdmissionStatus.ACCEPTED,
                hypothesis.intent_id,
                "semantic proposal stored; authority was not requested",
            )

    def get(self, intent_id: str, *, now_ns: int) -> IntentHypothesis | None:
        _text(intent_id, "intent_id")
        _uint(now_ns, "now_ns")
        with self._lock:
            self._prune_locked(now_ns)
            item = self._items.get(intent_id)
            if item is not None:
                self._items.move_to_end(intent_id)
            return item

    def active_for_candidate(
        self,
        candidate_id: str,
        *,
        now_ns: int,
    ) -> tuple[IntentHypothesis, ...]:
        _text(candidate_id, "candidate_id")
        _uint(now_ns, "now_ns")
        with self._lock:
            self._prune_locked(now_ns)
            return tuple(
                item for item in self._items.values()
                if item.candidate_id == candidate_id
            )

    def prune(self, *, now_ns: int) -> int:
        _uint(now_ns, "now_ns")
        with self._lock:
            return self._prune_locked(now_ns)

    @property
    def size(self) -> int:
        with self._lock:
            return len(self._items)


__all__ = [
    "HypothesisRisk",
    "HypothesisStatus",
    "IntentHypothesis",
    "HypothesisAdmissionStatus",
    "HypothesisAdmission",
    "IntentHypothesisStore",
]
