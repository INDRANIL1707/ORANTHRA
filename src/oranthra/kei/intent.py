"""Persistent-intent state and modality/device continuity reference."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class IntentAuthorityState(str, Enum):
    NO_AUTHORITY = "NO_AUTHORITY"
    REQUESTED = "REQUESTED"
    PARTIALLY_AUTHORIZED = "PARTIALLY_AUTHORIZED"
    AUTHORIZED_FOR_SCOPED_ACTIONS = "AUTHORIZED_FOR_SCOPED_ACTIONS"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"


class IntentStatus(str, Enum):
    CAPTURED = "CAPTURED"
    INTERPRETED = "INTERPRETED"
    CLARIFICATION_REQUIRED = "CLARIFICATION_REQUIRED"
    DENIED = "DENIED"
    COMMITTED = "COMMITTED"
    PLANNED = "PLANNED"
    AUTHORIZATION_PENDING = "AUTHORIZATION_PENDING"
    AUTHORIZED = "AUTHORIZED"
    EXECUTING = "EXECUTING"
    WAITING = "WAITING"
    OUTCOME_UNKNOWN = "OUTCOME_UNKNOWN"
    RECONCILING = "RECONCILING"
    RESULT_REPORTED = "RESULT_REPORTED"
    VERIFIED = "VERIFIED"
    FAILED = "FAILED"
    PAUSED = "PAUSED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"
    CLOSED = "CLOSED"


_ALLOWED = {
    IntentStatus.CAPTURED: {IntentStatus.INTERPRETED, IntentStatus.EXPIRED, IntentStatus.CANCELLED},
    IntentStatus.INTERPRETED: {IntentStatus.CLARIFICATION_REQUIRED, IntentStatus.COMMITTED, IntentStatus.EXPIRED, IntentStatus.CANCELLED},
    IntentStatus.CLARIFICATION_REQUIRED: {IntentStatus.INTERPRETED, IntentStatus.COMMITTED, IntentStatus.EXPIRED, IntentStatus.CANCELLED},
    IntentStatus.COMMITTED: {IntentStatus.PLANNED, IntentStatus.PAUSED, IntentStatus.CANCELLED, IntentStatus.EXPIRED},
    IntentStatus.PLANNED: {IntentStatus.AUTHORIZATION_PENDING, IntentStatus.PAUSED, IntentStatus.CANCELLED, IntentStatus.EXPIRED, IntentStatus.FAILED},
    IntentStatus.AUTHORIZATION_PENDING: {IntentStatus.AUTHORIZED, IntentStatus.DENIED, IntentStatus.PAUSED, IntentStatus.CANCELLED, IntentStatus.EXPIRED, IntentStatus.FAILED},
    IntentStatus.DENIED: {IntentStatus.PLANNED, IntentStatus.CLOSED, IntentStatus.CANCELLED},
    IntentStatus.AUTHORIZED: {IntentStatus.EXECUTING, IntentStatus.EXPIRED, IntentStatus.CANCELLED, IntentStatus.PAUSED},
    IntentStatus.EXECUTING: {IntentStatus.WAITING, IntentStatus.OUTCOME_UNKNOWN, IntentStatus.RESULT_REPORTED, IntentStatus.CANCELLED, IntentStatus.FAILED},
    IntentStatus.WAITING: {IntentStatus.PLANNED, IntentStatus.EXECUTING, IntentStatus.CANCELLED, IntentStatus.EXPIRED, IntentStatus.FAILED},
    IntentStatus.OUTCOME_UNKNOWN: {IntentStatus.RECONCILING, IntentStatus.FAILED},
    IntentStatus.RECONCILING: {IntentStatus.RESULT_REPORTED, IntentStatus.OUTCOME_UNKNOWN, IntentStatus.FAILED},
    IntentStatus.RESULT_REPORTED: {IntentStatus.VERIFIED, IntentStatus.FAILED, IntentStatus.RECONCILING},
    IntentStatus.VERIFIED: {IntentStatus.PLANNED, IntentStatus.CLOSED},
    IntentStatus.FAILED: {IntentStatus.PLANNED, IntentStatus.CLOSED},
    IntentStatus.PAUSED: {IntentStatus.PLANNED, IntentStatus.CANCELLED, IntentStatus.EXPIRED},
}


@dataclass(frozen=True)
class IntentRecord:
    intent_id: str
    version: int
    state_version: int
    principal_id: str
    goal: str
    status: IntentStatus
    source_evidence_refs: tuple[str, ...]
    modalities: tuple[str, ...]
    device_history: tuple[str, ...]
    hypothesis_refs: tuple[str, ...]
    correction_refs: tuple[str, ...]
    task_capsule_refs: tuple[str, ...]
    commitment_receipt_refs: tuple[str, ...]
    authorization_refs: tuple[str, ...]
    action_request_refs: tuple[str, ...]
    provider_receipt_refs: tuple[str, ...]
    provider_result_refs: tuple[str, ...]
    verified_outcome_refs: tuple[str, ...]
    created_at_ns: int
    updated_at_ns: int
    valid_until_ns: int
    authority_state: IntentAuthorityState = IntentAuthorityState.NO_AUTHORITY
    last_event_id: str = ""

    def __post_init__(self) -> None:
        for name in ("intent_id", "principal_id", "goal"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        for name in ("version", "state_version", "created_at_ns", "updated_at_ns", "valid_until_ns"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{name} must be an integer")
        if self.version < 1 or self.state_version < 1 or self.created_at_ns < 0 or self.updated_at_ns < self.created_at_ns:
            raise ValueError("invalid intent version or timestamps")
        if self.valid_until_ns <= self.created_at_ns:
            raise ValueError("intent validity interval is invalid")
        if self.updated_at_ns > self.valid_until_ns and self.status not in {IntentStatus.EXPIRED, IntentStatus.CLOSED}:
            raise ValueError("only an expired/closed record may be updated after its validity end")
        for name in ("source_evidence_refs", "modalities", "device_history", "hypothesis_refs",
                     "correction_refs", "task_capsule_refs", "commitment_receipt_refs", "authorization_refs",
                     "action_request_refs", "provider_receipt_refs", "provider_result_refs", "verified_outcome_refs"):
            values = getattr(self, name)
            if len(values) != len(set(values)) or any(not x.strip() for x in values):
                raise ValueError(f"{name} must contain unique non-empty references")
        if not isinstance(self.status, IntentStatus):
            raise ValueError("status must be IntentStatus")
        if not isinstance(self.authority_state, IntentAuthorityState):
            raise ValueError("authority_state must be IntentAuthorityState")


@dataclass(frozen=True)
class IntentEvent:
    event_id: str
    intent_id: str
    expected_version: int
    event_type: str
    event_time_ns: int
    evidence_refs: tuple[str, ...] = ()
    modality: str | None = None
    device_id: str | None = None
    receipt_ref: str | None = None
    result_ref: str | None = None

    def __post_init__(self) -> None:
        for name in ("event_id", "intent_id", "event_type"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.expected_version, bool) or not isinstance(self.expected_version, int) or self.expected_version < 0:
            raise ValueError("expected_version must be a non-negative integer")
        if isinstance(self.event_time_ns, bool) or not isinstance(self.event_time_ns, int) or self.event_time_ns < 0:
            raise ValueError("event_time_ns must be a non-negative integer")
        if len(self.evidence_refs) != len(set(self.evidence_refs)) or any(not ref.strip() for ref in self.evidence_refs):
            raise ValueError("evidence_refs must be unique non-empty references")
        for name in ("modality", "device_id", "receipt_ref", "result_ref"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be non-empty or None")


class IntentLedger:
    """In-memory optimistic-CAS reference; durable append-only storage is a later adapter."""
    def __init__(self) -> None:
        self._records: dict[str, IntentRecord] = {}
        self._events: dict[str, IntentEvent] = {}
        self._history: dict[str, list[IntentRecord]] = {}

    def create(self, *, intent_id: str, principal_id: str, goal: str,
               evidence_ref: str, modality: str, device_id: str,
               now_ns: int, valid_until_ns: int, event_id: str) -> IntentRecord:
        if intent_id in self._records:
            raise ValueError("duplicate intent_id")
        if event_id in self._events:
            raise ValueError("duplicate event_id")
        event = IntentEvent(event_id, intent_id, 0, "INTENT_CAPTURED", now_ns,
                            (evidence_ref,), modality, device_id)
        record = IntentRecord(
            intent_id=intent_id, version=1, state_version=1, principal_id=principal_id, goal=goal,
            status=IntentStatus.CAPTURED,
            source_evidence_refs=(evidence_ref,), modalities=(modality,), device_history=(device_id,),
            hypothesis_refs=(), correction_refs=(), task_capsule_refs=(), commitment_receipt_refs=(),
            authorization_refs=(), action_request_refs=(), provider_receipt_refs=(),
            provider_result_refs=(), verified_outcome_refs=(),
            created_at_ns=now_ns, updated_at_ns=now_ns, valid_until_ns=valid_until_ns,
            last_event_id=event_id,
        )
        self._events[event_id] = event
        self._records[intent_id] = record
        self._history[intent_id] = [record]
        return record

    def get(self, intent_id: str) -> IntentRecord:
        return self._records[intent_id]

    def attach_evidence(self, *, intent_id: str, expected_version: int, event_id: str,
                        evidence_ref: str, modality: str, device_id: str, now_ns: int) -> IntentRecord:
        current = self._require_version(intent_id, expected_version, event_id, now_ns)
        if now_ns > current.valid_until_ns:
            raise ValueError("intent expired; new evidence cannot revive it")
        if current.status in {
            IntentStatus.AUTHORIZED, IntentStatus.EXECUTING, IntentStatus.OUTCOME_UNKNOWN,
            IntentStatus.RECONCILING, IntentStatus.RESULT_REPORTED, IntentStatus.VERIFIED,
            IntentStatus.FAILED, IntentStatus.CANCELLED, IntentStatus.EXPIRED, IntentStatus.CLOSED,
        }:
            raise ValueError("intent is not accepting new evidence in its current state")
        updated = self._replace(current, source_evidence_refs=self._append(current.source_evidence_refs, evidence_ref),
                                modalities=self._append(current.modalities, modality),
                                device_history=self._append(current.device_history, device_id),
                                updated_at_ns=now_ns, version=current.version + 1, state_version=current.state_version + 1,
                                last_event_id=event_id)
        self._events[event_id] = IntentEvent(event_id,intent_id,expected_version,"MODALITY_HANDOFF",now_ns,
                                             (evidence_ref,),modality,device_id)
        self._records[intent_id] = updated
        self._history[intent_id].append(updated)
        return updated

    def transition(self, *, intent_id: str, expected_version: int, event_id: str,
                   target: IntentStatus, now_ns: int, receipt_ref: str | None = None,
                   result_ref: str | None = None) -> IntentRecord:
        current = self._require_version(intent_id, expected_version, event_id, now_ns)
        if now_ns > current.valid_until_ns and target not in {IntentStatus.EXPIRED, IntentStatus.CLOSED}:
            raise ValueError("intent expired")
        if current.status is IntentStatus.OUTCOME_UNKNOWN and target is IntentStatus.FAILED:
            raise ValueError("unknown side effects must be reconciled before terminal failure")
        if target not in _ALLOWED.get(current.status, set()):
            raise ValueError(f"invalid intent transition: {current.status.value} -> {target.value}")
        if target is IntentStatus.COMMITTED and not receipt_ref:
            raise ValueError("COMMITTED requires a request-bound user commitment receipt")
        if target is IntentStatus.AUTHORIZED and not receipt_ref:
            raise ValueError("AUTHORIZED requires a CFR authorization receipt")
        if target is IntentStatus.EXECUTING and not receipt_ref:
            raise ValueError("EXECUTING requires a provider request reference")
        if target is IntentStatus.OUTCOME_UNKNOWN and not current.action_request_refs:
            raise ValueError("OUTCOME_UNKNOWN requires a previously recorded provider request")
        if target is IntentStatus.RESULT_REPORTED and not receipt_ref:
            raise ValueError("RESULT_REPORTED requires a provider receipt reference")
        if target is IntentStatus.VERIFIED and not result_ref:
            raise ValueError("VERIFIED requires independently observed outcome evidence")
        changes = {"status": target, "updated_at_ns": now_ns,
                   "version": current.version + 1, "state_version": current.state_version + 1, "last_event_id": event_id}
        if target is IntentStatus.AUTHORIZATION_PENDING:
            changes["authority_state"] = IntentAuthorityState.REQUESTED
        elif target is IntentStatus.AUTHORIZED:
            changes["authority_state"] = IntentAuthorityState.AUTHORIZED_FOR_SCOPED_ACTIONS
        elif target is IntentStatus.CANCELLED and current.authority_state is IntentAuthorityState.AUTHORIZED_FOR_SCOPED_ACTIONS:
            changes["authority_state"] = IntentAuthorityState.REVOKED
        elif target is IntentStatus.DENIED:
            changes["authority_state"] = IntentAuthorityState.NO_AUTHORITY
        elif target is IntentStatus.EXPIRED:
            changes["authority_state"] = IntentAuthorityState.EXPIRED
        if receipt_ref:
            if target is IntentStatus.COMMITTED:
                changes["commitment_receipt_refs"] = self._append(current.commitment_receipt_refs, receipt_ref)
            elif target is IntentStatus.AUTHORIZED:
                changes["authorization_refs"] = self._append(current.authorization_refs, receipt_ref)
            elif target is IntentStatus.EXECUTING:
                changes["action_request_refs"] = self._append(current.action_request_refs, receipt_ref)
            else:
                changes["provider_receipt_refs"] = self._append(current.provider_receipt_refs, receipt_ref)
        if result_ref and target is IntentStatus.RESULT_REPORTED:
            changes["provider_result_refs"] = self._append(current.provider_result_refs, result_ref)
        if result_ref and target is IntentStatus.VERIFIED:
            changes["verified_outcome_refs"] = self._append(current.verified_outcome_refs, result_ref)
        updated = self._replace(current, **changes)
        self._events[event_id] = IntentEvent(event_id,intent_id,expected_version,target.value,now_ns,
                                             receipt_ref=receipt_ref,result_ref=result_ref)
        self._records[intent_id] = updated
        self._history[intent_id].append(updated)
        return updated

    def revise_goal(self, *, intent_id: str, expected_version: int, event_id: str,
                    new_goal: str, correction_ref: str, now_ns: int) -> IntentRecord:
        current = self._require_version(intent_id, expected_version, event_id, now_ns)
        if not new_goal.strip() or not correction_ref.strip():
            raise ValueError("new_goal and correction_ref are required")
        if now_ns > current.valid_until_ns:
            raise ValueError("intent expired")
        if current.status not in {IntentStatus.CAPTURED, IntentStatus.INTERPRETED,
                                  IntentStatus.CLARIFICATION_REQUIRED, IntentStatus.COMMITTED,
                                  IntentStatus.PLANNED, IntentStatus.PAUSED, IntentStatus.DENIED}:
            raise ValueError("intent goal cannot be revised while an external effect is in flight or terminal")
        updated = self._replace(
            current, goal=new_goal, status=IntentStatus.INTERPRETED,
            correction_refs=self._append(current.correction_refs, correction_ref),
            # The new interpretation requires a fresh commitment and authorization path.
            authority_state=IntentAuthorityState.NO_AUTHORITY,
            updated_at_ns=now_ns, version=current.version + 1, state_version=current.state_version + 1, last_event_id=event_id,
        )
        self._events[event_id] = IntentEvent(event_id,intent_id,expected_version,
                                             "USER_CORRECTION",now_ns,(correction_ref,))
        self._records[intent_id] = updated
        self._history[intent_id].append(updated)
        return updated

    def history(self, intent_id: str) -> tuple[IntentRecord, ...]:
        return tuple(self._history[intent_id])

    def events(self, intent_id: str) -> tuple[IntentEvent, ...]:
        return tuple(event for event in self._events.values() if event.intent_id == intent_id)

    def _require_version(self, intent_id: str, version: int, event_id: str, now_ns: int) -> IntentRecord:
        if event_id in self._events:
            raise ValueError("duplicate event_id")
        current = self._records[intent_id]
        if current.version != version:
            raise ValueError(f"stale intent version: expected {version}, current {current.version}")
        if now_ns < current.updated_at_ns:
            raise ValueError("intent event time must be monotonic")
        return current

    @staticmethod
    def _append(existing: tuple[str, ...], value: str) -> tuple[str, ...]:
        if not value or not value.strip():
            raise ValueError("reference must be non-empty")
        return existing if value in existing else existing + (value,)

    @staticmethod
    def _replace(record: IntentRecord, **changes) -> IntentRecord:
        from dataclasses import replace
        return replace(record, **changes)
