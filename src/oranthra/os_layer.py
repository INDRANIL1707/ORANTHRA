"""ORANTHRA OS-layer reference runtime for event ingress and guarded commands.

This is a user-space integration reference, not a bootable operating system or
hardware-isolation boundary. Platform adapters supply authenticated devices,
clock-normalized events, and explicit human-confirmation receipts.
"""
from __future__ import annotations

from collections import OrderedDict, deque
from dataclasses import dataclass
from enum import Enum, IntEnum
import hashlib
import json
import math
import threading
from types import MappingProxyType
from typing import Any, Callable, Mapping


def _jsonable(value: Any) -> Any:
    """Copy a JSON value while rejecting non-string object keys and custom types."""
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("JSON object keys must be strings")
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    raise ValueError("value must be finite JSON-compatible data")


def _freeze_json(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze_json(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze_json(item) for item in value)
    return value


def _canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(
            _jsonable(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("value must be finite JSON-compatible data") from exc


def _required_text(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


def _non_negative_int(value: int, field_name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{field_name} must be a non-negative integer")


class InputChannel(str, Enum):
    VOICE = "voice"
    GAZE = "gaze"
    GESTURE = "gesture"
    TOUCH = "touch"
    KEYBOARD = "keyboard"
    POINTER = "pointer"
    PHYSIOLOGY = "physiology"
    NEURAL = "neural"
    APPLICATION = "application"
    DEVICE_STATE = "device_state"
    ENVIRONMENT = "environment"
    NETWORK = "network"
    AUTOMATION = "automation"


class PrivacyClass(str, Enum):
    PUBLIC = "public"
    PERSONAL = "personal"
    SENSITIVE = "sensitive"
    BIOMETRIC = "biometric"
    SAFETY_CRITICAL = "safety_critical"


@dataclass(frozen=True)
class InputEvent:
    """Clock-normalized event envelope shared by sensor and system adapters.

    Payload is copied through canonical JSON at construction. Event time must
    already be mapped to the runtime's monotonic clock domain by the adapter.
    """
    event_id: str
    source_id: str
    sequence: int
    channel: InputChannel
    event_type: str
    observed_at_ns: int
    timestamp_uncertainty_ns: int
    provenance_ref: str
    payload: Mapping[str, Any]
    confidence: float = 1.0
    privacy: PrivacyClass = PrivacyClass.PERSONAL
    expires_at_ns: int | None = None
    calibration_epoch: str | None = None
    correlation_id: str | None = None

    def __post_init__(self) -> None:
        for name in ("event_id", "source_id", "event_type", "provenance_ref"):
            _required_text(getattr(self, name), name)
        _non_negative_int(self.sequence, "sequence")
        _non_negative_int(self.observed_at_ns, "observed_at_ns")
        _non_negative_int(self.timestamp_uncertainty_ns, "timestamp_uncertainty_ns")
        if not isinstance(self.channel, InputChannel) or not isinstance(self.privacy, PrivacyClass):
            raise ValueError("channel and privacy must use declared enum values")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)):
            raise ValueError("confidence must be numeric")
        if not math.isfinite(float(self.confidence)) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be finite and in [0, 1]")
        if not isinstance(self.payload, Mapping):
            raise ValueError("payload must be a JSON object")
        copied = json.loads(_canonical_json(dict(self.payload)).decode("utf-8"))
        object.__setattr__(self, "payload", _freeze_json(copied))
        if self.expires_at_ns is not None:
            _non_negative_int(self.expires_at_ns, "expires_at_ns")
            if self.expires_at_ns <= self.observed_at_ns:
                raise ValueError("expires_at_ns must follow observed_at_ns")
        if self.calibration_epoch is not None:
            _required_text(self.calibration_epoch, "calibration_epoch")
        if self.correlation_id is not None:
            _required_text(self.correlation_id, "correlation_id")

    @property
    def payload_size_bytes(self) -> int:
        return len(_canonical_json(self.payload))

    @property
    def fingerprint(self) -> str:
        envelope = {
            "event_id": self.event_id, "source_id": self.source_id,
            "sequence": self.sequence, "channel": self.channel.value,
            "event_type": self.event_type, "observed_at_ns": self.observed_at_ns,
            "timestamp_uncertainty_ns": self.timestamp_uncertainty_ns,
            "provenance_ref": self.provenance_ref, "payload": self.payload,
            "confidence": self.confidence, "privacy": self.privacy.value,
            "expires_at_ns": self.expires_at_ns,
            "calibration_epoch": self.calibration_epoch,
            "correlation_id": self.correlation_id,
        }
        return hashlib.sha256(_canonical_json(envelope)).hexdigest()


class IngressStatus(str, Enum):
    ACCEPTED = "accepted"
    DUPLICATE = "duplicate"
    EVENT_ID_CONFLICT = "event_id_conflict"
    OUT_OF_ORDER = "out_of_order"
    STALE = "stale"
    EXPIRED = "expired"
    FUTURE_EVENT = "future_event"
    TOO_LARGE = "too_large"
    BACKPRESSURE = "backpressure"


@dataclass(frozen=True)
class IngressResult:
    status: IngressStatus
    event_id: str
    queue_depth: int
    detail: str = ""


class EventIngress:
    """Bounded, deduplicating ingress queue; it never drops silently."""
    def __init__(
        self, *, capacity: int = 1024, max_age_ns: int = 2_000_000_000,
        max_future_skew_ns: int = 5_000_000, max_payload_bytes: int = 256_000,
        dedupe_capacity: int = 8192,
    ) -> None:
        if min(capacity, max_age_ns, max_payload_bytes, dedupe_capacity) < 1 or max_future_skew_ns < 0:
            raise ValueError("ingress limits are invalid")
        self.capacity = capacity
        self.max_age_ns = max_age_ns
        self.max_future_skew_ns = max_future_skew_ns
        self.max_payload_bytes = max_payload_bytes
        self.dedupe_capacity = dedupe_capacity
        self._queue: deque[InputEvent] = deque()
        self._last_sequence: dict[str, int] = {}
        self._seen: OrderedDict[str, str] = OrderedDict()
        self._lock = threading.RLock()

    @property
    def depth(self) -> int:
        with self._lock:
            return len(self._queue)

    def publish(self, event: InputEvent, *, now_ns: int) -> IngressResult:
        _non_negative_int(now_ns, "now_ns")
        with self._lock:
            if event.payload_size_bytes > self.max_payload_bytes:
                return IngressResult(IngressStatus.TOO_LARGE, event.event_id, len(self._queue), "payload budget exceeded")
            seen_fingerprint = self._seen.get(event.event_id)
            if seen_fingerprint is not None:
                self._seen.move_to_end(event.event_id)
                status = IngressStatus.DUPLICATE if seen_fingerprint == event.fingerprint else IngressStatus.EVENT_ID_CONFLICT
                return IngressResult(status, event.event_id, len(self._queue), "event id was already accepted")
            if event.expires_at_ns is not None and now_ns >= event.expires_at_ns:
                return IngressResult(IngressStatus.EXPIRED, event.event_id, len(self._queue), "event TTL elapsed")
            if event.observed_at_ns > now_ns + self.max_future_skew_ns:
                return IngressResult(IngressStatus.FUTURE_EVENT, event.event_id, len(self._queue), "event time exceeds future-skew budget")
            if now_ns - event.observed_at_ns > self.max_age_ns:
                return IngressResult(IngressStatus.STALE, event.event_id, len(self._queue), "event age exceeds freshness budget")
            previous = self._last_sequence.get(event.source_id, -1)
            if event.sequence <= previous:
                return IngressResult(IngressStatus.OUT_OF_ORDER, event.event_id, len(self._queue), "source sequence did not advance")
            if len(self._queue) >= self.capacity:
                return IngressResult(IngressStatus.BACKPRESSURE, event.event_id, len(self._queue), "queue is full; event was not accepted")
            self._queue.append(event)
            self._last_sequence[event.source_id] = event.sequence
            self._seen[event.event_id] = event.fingerprint
            while len(self._seen) > self.dedupe_capacity:
                self._seen.popitem(last=False)
            return IngressResult(IngressStatus.ACCEPTED, event.event_id, len(self._queue))

    def drain(self, *, max_items: int = 64) -> tuple[InputEvent, ...]:
        if isinstance(max_items, bool) or not isinstance(max_items, int) or max_items < 1:
            raise ValueError("max_items must be a positive integer")
        with self._lock:
            amount = min(max_items, len(self._queue))
            return tuple(self._queue.popleft() for _ in range(amount))


class ProviderTrustStatus(str, Enum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"
    REVOKED = "revoked"


@dataclass(frozen=True)
class ProviderDescriptor:
    device_id: str
    display_name: str
    platform: str
    capabilities: frozenset[str]
    schema_versions: frozenset[str]
    local: bool
    last_seen_ns: int
    enabled: bool = True

    def __post_init__(self) -> None:
        for name in ("device_id", "display_name", "platform"):
            _required_text(getattr(self, name), name)
        _non_negative_int(self.last_seen_ns, "last_seen_ns")
        if not self.capabilities or any(not isinstance(c, str) or not c.strip() for c in self.capabilities):
            raise ValueError("provider capabilities must be a non-empty set")
        if not self.schema_versions or any(not isinstance(v, str) or not v.strip() for v in self.schema_versions):
            raise ValueError("provider schema_versions must be a non-empty set")
        if not isinstance(self.local, bool) or not isinstance(self.enabled, bool):
            raise ValueError("local and enabled must be booleans")


@dataclass(frozen=True)
class TrustDecision:
    status: ProviderTrustStatus
    identity_fingerprint: str
    attestation_ref: str
    valid_until_ns: int

    def __post_init__(self) -> None:
        if not isinstance(self.status, ProviderTrustStatus):
            raise ValueError("status must use ProviderTrustStatus")
        _required_text(self.identity_fingerprint, "identity_fingerprint")
        _required_text(self.attestation_ref, "attestation_ref")
        _non_negative_int(self.valid_until_ns, "valid_until_ns")


@dataclass(frozen=True)
class RegisteredProvider:
    descriptor: ProviderDescriptor
    identity_fingerprint: str
    attestation_ref: str
    trust_expires_ns: int


class RegistrationStatus(str, Enum):
    ACCEPTED = "accepted"
    UNTRUSTED = "untrusted"
    DUPLICATE = "duplicate"
    STALE = "stale"


@dataclass(frozen=True)
class RegistrationResult:
    status: RegistrationStatus
    device_id: str
    detail: str = ""


class DeviceRegistry:
    """Provider directory requiring an injected host trust verifier.

    The verifier is an interface boundary, not a cryptographic implementation.
    Production adapters must perform certificate/key verification and revocation.
    """
    def __init__(self, trust_verifier: Callable[[ProviderDescriptor, int], TrustDecision] | None):
        self._trust_verifier = trust_verifier
        self._providers: dict[str, RegisteredProvider] = {}
        self._lock = threading.RLock()

    def register(self, descriptor: ProviderDescriptor, *, now_ns: int) -> RegistrationResult:
        _non_negative_int(now_ns, "now_ns")
        with self._lock:
            if descriptor.device_id in self._providers:
                return RegistrationResult(RegistrationStatus.DUPLICATE, descriptor.device_id, "device id already registered")
        if self._trust_verifier is None:
            return RegistrationResult(RegistrationStatus.UNTRUSTED, descriptor.device_id, "no host trust verifier configured")
        try:
            decision = self._trust_verifier(descriptor, now_ns)
        except Exception as exc:
            return RegistrationResult(RegistrationStatus.UNTRUSTED, descriptor.device_id, f"trust verifier failed: {type(exc).__name__}")
        if decision.status is not ProviderTrustStatus.VERIFIED:
            return RegistrationResult(RegistrationStatus.UNTRUSTED, descriptor.device_id, "provider identity was not verified")
        if decision.valid_until_ns <= now_ns:
            return RegistrationResult(RegistrationStatus.STALE, descriptor.device_id, "trust attestation is expired")
        with self._lock:
            if descriptor.device_id in self._providers:
                return RegistrationResult(RegistrationStatus.DUPLICATE, descriptor.device_id, "device id concurrently registered")
            self._providers[descriptor.device_id] = RegisteredProvider(
                descriptor, decision.identity_fingerprint, decision.attestation_ref, decision.valid_until_ns,
            )
        return RegistrationResult(RegistrationStatus.ACCEPTED, descriptor.device_id)

    def get(self, device_id: str, *, now_ns: int) -> RegisteredProvider | None:
        _non_negative_int(now_ns, "now_ns")
        with self._lock:
            provider = self._providers.get(device_id)
            if provider is None or not provider.descriptor.enabled or now_ns >= provider.trust_expires_ns:
                return None
            return provider

    def resolve(
        self, *, capability: str, now_ns: int, max_heartbeat_age_ns: int,
        schema_version: str = "os.event.v1", local_only: bool = False,
    ) -> RegisteredProvider | None:
        _required_text(capability, "capability")
        _required_text(schema_version, "schema_version")
        _non_negative_int(now_ns, "now_ns")
        if max_heartbeat_age_ns < 1:
            raise ValueError("max_heartbeat_age_ns must be positive")
        with self._lock:
            eligible = [p for p in self._providers.values()
                        if p.descriptor.enabled and now_ns < p.trust_expires_ns
                        and capability in p.descriptor.capabilities
                        and schema_version in p.descriptor.schema_versions
                        and now_ns >= p.descriptor.last_seen_ns
                        and now_ns - p.descriptor.last_seen_ns <= max_heartbeat_age_ns
                        and (p.descriptor.local or not local_only)]
        if not eligible:
            return None
        eligible.sort(key=lambda p: (not p.descriptor.local, -p.descriptor.last_seen_ns, p.descriptor.device_id))
        return eligible[0]


class CommandRisk(IntEnum):
    LOW = 0
    MEDIUM = 1
    HIGH = 2
    IRREVERSIBLE = 3


class CommandOrigin(str, Enum):
    HUMAN_DIRECT = "human_direct"
    MODEL_HYPOTHESIS = "model_hypothesis"
    SYSTEM_POLICY = "system_policy"


class ConfirmationChannel(str, Enum):
    TOUCH = "touch"
    PHYSICAL_CONTROL = "physical_control"
    EXPLICIT_VOICE = "explicit_voice"
    ACCESSIBILITY_CONTROL = "accessibility_control"
    AUTHENTICATED_GAZE = "authenticated_gaze"


@dataclass(frozen=True)
class CommandRequest:
    request_id: str
    principal_id: str
    target_device_id: str
    operation: str
    required_capability: str
    idempotency_key: str
    parameters: Mapping[str, Any]
    evidence_refs: tuple[str, ...]
    created_at_ns: int
    expires_at_ns: int
    risk: CommandRisk
    origin: CommandOrigin
    schema_version: str = "os.command.v1"
    local_only: bool = False

    def __post_init__(self) -> None:
        for name in ("request_id", "principal_id", "target_device_id", "operation", "required_capability", "idempotency_key"):
            _required_text(getattr(self, name), name)
        if not isinstance(self.evidence_refs, (tuple, list)):
            raise ValueError("evidence_refs must be a list or tuple")
        object.__setattr__(self, "evidence_refs", tuple(self.evidence_refs))
        for ref in self.evidence_refs:
            _required_text(ref, "evidence_refs item")
        _non_negative_int(self.created_at_ns, "created_at_ns")
        _non_negative_int(self.expires_at_ns, "expires_at_ns")
        if self.expires_at_ns <= self.created_at_ns:
            raise ValueError("command expiry must follow creation time")
        if not isinstance(self.risk, CommandRisk) or not isinstance(self.origin, CommandOrigin):
            raise ValueError("risk and origin must use declared enum values")
        _required_text(self.schema_version, "schema_version")
        if not isinstance(self.local_only, bool):
            raise ValueError("local_only must be boolean")
        if not isinstance(self.parameters, Mapping):
            raise ValueError("parameters must be a JSON object")
        copied = json.loads(_canonical_json(dict(self.parameters)).decode("utf-8"))
        object.__setattr__(self, "parameters", _freeze_json(copied))

    @property
    def fingerprint(self) -> str:
        body = {
            "request_id": self.request_id, "principal_id": self.principal_id,
            "target_device_id": self.target_device_id, "operation": self.operation,
            "required_capability": self.required_capability,
            "idempotency_key": self.idempotency_key, "parameters": self.parameters,
            "evidence_refs": list(self.evidence_refs), "created_at_ns": self.created_at_ns,
            "expires_at_ns": self.expires_at_ns, "risk": int(self.risk),
            "origin": self.origin.value, "schema_version": self.schema_version,
            "local_only": self.local_only,
        }
        return hashlib.sha256(_canonical_json(body)).hexdigest()


@dataclass(frozen=True)
class CapabilityGrant:
    grant_id: str
    principal_id: str
    capabilities: frozenset[str]
    allowed_targets: frozenset[str]
    max_risk: CommandRisk
    valid_from_ns: int
    expires_at_ns: int
    local_only: bool = False
    requires_confirmation: bool = False

    def __post_init__(self) -> None:
        _required_text(self.grant_id, "grant_id")
        _required_text(self.principal_id, "principal_id")
        _non_negative_int(self.valid_from_ns, "valid_from_ns")
        _non_negative_int(self.expires_at_ns, "expires_at_ns")
        if self.expires_at_ns <= self.valid_from_ns:
            raise ValueError("grant expiry must follow its start")
        if not isinstance(self.max_risk, CommandRisk):
            raise ValueError("max_risk must use CommandRisk")
        if not self.capabilities or any(not c.strip() for c in self.capabilities):
            raise ValueError("grant capabilities must be non-empty")
        if not self.allowed_targets or any(not t.strip() for t in self.allowed_targets):
            raise ValueError("grant target scope must be non-empty")


@dataclass(frozen=True)
class ConfirmationReceipt:
    confirmation_id: str
    request_id: str
    principal_id: str
    channel: ConfirmationChannel
    confirmed_at_ns: int
    expires_at_ns: int
    verifier_id: str
    attestation_ref: str

    def __post_init__(self) -> None:
        for name in ("confirmation_id", "request_id", "principal_id", "verifier_id", "attestation_ref"):
            _required_text(getattr(self, name), name)
        if not isinstance(self.channel, ConfirmationChannel):
            raise ValueError("confirmation channel must be a direct user interaction channel")
        _non_negative_int(self.confirmed_at_ns, "confirmed_at_ns")
        _non_negative_int(self.expires_at_ns, "expires_at_ns")
        if self.expires_at_ns <= self.confirmed_at_ns:
            raise ValueError("confirmation expiry must follow confirmation time")


@dataclass(frozen=True)
class ExecutionPermit:
    request_id: str
    request_fingerprint: str
    target_device_id: str
    operation: str
    capability: str
    grant_id: str
    provider_identity_fingerprint: str
    idempotency_key: str
    issued_at_ns: int
    expires_at_ns: int
    confirmation_id: str | None


class AuthorityStatus(str, Enum):
    PERMITTED = "permitted"
    DENIED = "denied"
    NEEDS_CONFIRMATION = "needs_confirmation"
    EXPIRED = "expired"
    DUPLICATE = "duplicate"


@dataclass(frozen=True)
class AuthorityResult:
    status: AuthorityStatus
    request_id: str
    permit: ExecutionPermit | None = None
    reason: str = ""


class CommandAuthority:
    """Capability-gated command authorization that only creates permits.

    audit_journal is expected to provide the existing DurableJournal-compatible
    append interface. This class does not call an OS/device API. Executing a
    permit is a separate adapter responsibility that must re-check its expiry,
    provider identity, local-only constraints and idempotency key.
    """
    def __init__(self, audit_journal: Any):
        if audit_journal is None or not callable(getattr(audit_journal, "append", None)):
            raise ValueError("a DurableJournal-compatible audit_journal is required")
        self._journal = audit_journal
        self._issued: dict[str, str] = {}
        self._used_idempotency: dict[str, str] = {}
        self._used_confirmations: set[str] = set()
        self._lock = threading.RLock()

    def _audit(self, request: CommandRequest, now_ns: int, status: AuthorityStatus, reason: str, **extra: Any) -> None:
        payload = {
            "request_id": request.request_id, "request_fingerprint": request.fingerprint,
            "principal_id": request.principal_id, "target_device_id": request.target_device_id,
            "operation": request.operation, "capability": request.required_capability,
            "risk": int(request.risk), "origin": request.origin.value,
            "status": status.value, "reason": reason,
            "evidence_refs": list(request.evidence_refs), "idempotency_key": request.idempotency_key, **extra,
        }
        self._journal.append("os.command.authority_decision", payload, timestamp_ns=now_ns)

    def authorize(
        self, request: CommandRequest, grant: CapabilityGrant,
        provider: RegisteredProvider | None, *, now_ns: int,
        confirmation: ConfirmationReceipt | None = None,
    ) -> AuthorityResult:
        _non_negative_int(now_ns, "now_ns")
        with self._lock:
            prior_fingerprint = self._issued.get(request.request_id)
            if prior_fingerprint is not None:
                if prior_fingerprint == request.fingerprint:
                    self._audit(request, now_ns, AuthorityStatus.DUPLICATE, "request already issued")
                    return AuthorityResult(AuthorityStatus.DUPLICATE, request.request_id, reason="request already issued")
                self._audit(request, now_ns, AuthorityStatus.DENIED, "request id reused with different content")
                return AuthorityResult(AuthorityStatus.DENIED, request.request_id, reason="request id conflict")
            used_request = self._used_idempotency.get(request.idempotency_key)
            if used_request is not None:
                self._audit(request, now_ns, AuthorityStatus.DUPLICATE, "idempotency key already consumed")
                return AuthorityResult(AuthorityStatus.DUPLICATE, request.request_id, reason="idempotency key already consumed")
            reason = ""
            status = AuthorityStatus.DENIED
            if now_ns < request.created_at_ns:
                reason = "request is from the future"
            elif now_ns >= request.expires_at_ns:
                status, reason = AuthorityStatus.EXPIRED, "command request expired"
            elif not (grant.valid_from_ns <= now_ns < grant.expires_at_ns):
                reason = "capability grant is not currently valid"
            elif grant.principal_id != request.principal_id:
                reason = "principal does not match capability grant"
            elif request.required_capability not in grant.capabilities:
                reason = "capability is not granted"
            elif "*" not in grant.allowed_targets and request.target_device_id not in grant.allowed_targets:
                reason = "target is outside grant scope"
            elif request.risk > grant.max_risk:
                reason = "risk exceeds grant ceiling"
            elif provider is None or provider.descriptor.device_id != request.target_device_id:
                reason = "target provider is not verified and registered"
            elif now_ns >= provider.trust_expires_ns:
                reason = "provider trust attestation expired"
            elif request.required_capability not in provider.descriptor.capabilities:
                reason = "provider does not implement required capability"
            elif request.schema_version not in provider.descriptor.schema_versions:
                reason = "provider does not support the command schema version"
            elif request.local_only and not provider.descriptor.local:
                reason = "local-only request cannot route to a remote provider"
            elif grant.local_only and not provider.descriptor.local:
                reason = "local-only grant cannot route to a remote provider"
            else:
                needs_confirmation = request.risk >= CommandRisk.HIGH or grant.requires_confirmation
                if needs_confirmation and confirmation is None:
                    status, reason = AuthorityStatus.NEEDS_CONFIRMATION, "explicit human confirmation is required"
                elif confirmation is not None and (
                    confirmation.confirmation_id in self._used_confirmations
                    or confirmation.request_id != request.request_id
                    or confirmation.principal_id != request.principal_id
                    or confirmation.confirmed_at_ns < request.created_at_ns
                    or confirmation.confirmed_at_ns > now_ns
                    or now_ns >= confirmation.expires_at_ns
                ):
                    reason = "confirmation receipt is invalid, expired, reused or not bound to this request"
                else:
                    status, reason = AuthorityStatus.PERMITTED, "capability and provider checks passed"
            if status is not AuthorityStatus.PERMITTED:
                self._audit(request, now_ns, status, reason, grant_id=grant.grant_id,
                            provider_fingerprint=provider.identity_fingerprint if provider else None)
                return AuthorityResult(status, request.request_id, reason=reason)
            permit = ExecutionPermit(
                request.request_id, request.fingerprint, request.target_device_id, request.operation,
                request.required_capability, grant.grant_id, provider.identity_fingerprint,
                request.idempotency_key, now_ns, min(request.expires_at_ns, grant.expires_at_ns, provider.trust_expires_ns),
                confirmation.confirmation_id if confirmation else None,
            )
            self._audit(request, now_ns, AuthorityStatus.PERMITTED, reason, grant_id=grant.grant_id,
                        provider_fingerprint=provider.identity_fingerprint,
                        confirmation_id=confirmation.confirmation_id if confirmation else None)
            self._issued[request.request_id] = request.fingerprint
            self._used_idempotency[request.idempotency_key] = request.request_id
            if confirmation is not None:
                self._used_confirmations.add(confirmation.confirmation_id)
            return AuthorityResult(AuthorityStatus.PERMITTED, request.request_id, permit, reason)


class OranthraOSLayer:
    """Small composition root for input ingress, provider discovery and authority."""
    def __init__(self, ingress: EventIngress, devices: DeviceRegistry, authority: CommandAuthority):
        self.ingress = ingress
        self.devices = devices
        self.authority = authority

    def receive(self, event: InputEvent, *, now_ns: int) -> IngressResult:
        return self.ingress.publish(event, now_ns=now_ns)

    def next_events(self, *, max_items: int = 64) -> tuple[InputEvent, ...]:
        return self.ingress.drain(max_items=max_items)

    def route(self, *, capability: str, now_ns: int, max_heartbeat_age_ns: int,
              schema_version: str = "os.event.v1", local_only: bool = False) -> RegisteredProvider | None:
        return self.devices.resolve(capability=capability, now_ns=now_ns,
                                    max_heartbeat_age_ns=max_heartbeat_age_ns,
                                    schema_version=schema_version, local_only=local_only)

    def authorize(self, request: CommandRequest, grant: CapabilityGrant,
                  provider: RegisteredProvider | None, *, now_ns: int,
                  confirmation: ConfirmationReceipt | None = None) -> AuthorityResult:
        return self.authority.authorize(request, grant, provider, now_ns=now_ns, confirmation=confirmation)
