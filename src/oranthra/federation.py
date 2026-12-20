"""Provider admission and state-transfer contract reference for federation."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import math
import threading
from functools import wraps


class AdmissionStatus(str, Enum):
    ADMITTED = "admitted"
    IDENTITY_UNVERIFIED = "identity_unverified"
    ABI_MISMATCH = "abi_mismatch"
    PROTOCOL_MISMATCH = "protocol_mismatch"
    FEATURE_MISSING = "feature_missing"
    PROVIDER_NOT_ALLOWED = "provider_not_allowed"
    PAYLOAD_LIMIT = "payload_limit"


class TransferStatus(str, Enum):
    PREPARED = "prepared"
    SENT = "sent"
    ACKNOWLEDGED = "acknowledged"
    FAILED = "failed"


@dataclass(frozen=True)
class ProviderDescriptor:
    provider_id: str
    abi_major: int
    abi_minor: int
    protocols: frozenset[str]
    features: frozenset[str]
    capabilities: frozenset[str]
    max_payload_bytes: int
    identity_verified: bool
    identity_reference: str
    identity_method: str

    def __post_init__(self) -> None:
        if not self.provider_id.strip() or not self.identity_reference.strip() or not self.identity_method.strip():
            raise ValueError("provider ID and identity provenance are required")
        if self.abi_major < 0 or self.abi_minor < 0 or self.max_payload_bytes < 1:
            raise ValueError("ABI values and payload budget are invalid")
        if not self.protocols or any(not x.strip() for x in self.protocols):
            raise ValueError("at least one protocol is required")


@dataclass(frozen=True)
class AdmissionPolicy:
    abi_major: int
    minimum_abi_minor: int
    required_protocol: str
    required_features: frozenset[str] = frozenset()
    required_capabilities: frozenset[str] = frozenset()
    max_payload_bytes: int = 16 * 1024 * 1024
    allowed_provider_ids: frozenset[str] = frozenset()
    require_verified_identity: bool = True

    def __post_init__(self) -> None:
        if self.abi_major < 0 or self.minimum_abi_minor < 0 or self.max_payload_bytes < 1:
            raise ValueError("admission version and payload limits are invalid")
        if not self.required_protocol.strip():
            raise ValueError("required_protocol is required")


@dataclass(frozen=True)
class AdmissionDecision:
    status: AdmissionStatus
    provider_id: str
    reason: str


def admit_provider(provider: ProviderDescriptor, policy: AdmissionPolicy) -> AdmissionDecision:
    if policy.allowed_provider_ids and provider.provider_id not in policy.allowed_provider_ids:
        return AdmissionDecision(AdmissionStatus.PROVIDER_NOT_ALLOWED, provider.provider_id, "provider is not in the allowlist")
    if policy.require_verified_identity and not provider.identity_verified:
        return AdmissionDecision(AdmissionStatus.IDENTITY_UNVERIFIED, provider.provider_id, "host identity verification is absent")
    if provider.abi_major != policy.abi_major or provider.abi_minor < policy.minimum_abi_minor:
        return AdmissionDecision(AdmissionStatus.ABI_MISMATCH, provider.provider_id, "provider ABI is incompatible")
    if policy.required_protocol not in provider.protocols:
        return AdmissionDecision(AdmissionStatus.PROTOCOL_MISMATCH, provider.provider_id, "required federation protocol is unsupported")
    missing_features = policy.required_features - provider.features
    missing_capabilities = policy.required_capabilities - provider.capabilities
    if missing_features or missing_capabilities:
        missing = sorted(missing_features | missing_capabilities)
        return AdmissionDecision(AdmissionStatus.FEATURE_MISSING, provider.provider_id, f"required features/capabilities missing: {missing}")
    if min(provider.max_payload_bytes, policy.max_payload_bytes) < 1:
        return AdmissionDecision(AdmissionStatus.PAYLOAD_LIMIT, provider.provider_id, "payload budget is invalid")
    return AdmissionDecision(AdmissionStatus.ADMITTED, provider.provider_id, "provider satisfies admission policy")


@dataclass(frozen=True)
class TransferManifest:
    transfer_id: str
    idempotency_key: str
    source_provider_id: str
    target_provider_id: str
    schema_version: str
    content_type: str
    payload_size_bytes: int
    payload_sha256: str
    created_at_ns: int
    expires_at_ns: int
    required_capabilities: frozenset[str]
    source_abi_major: int
    source_abi_minor: int
    target_abi_major: int
    target_abi_minor: int

    def __post_init__(self) -> None:
        for name in ("transfer_id", "idempotency_key", "source_provider_id", "target_provider_id",
                     "schema_version", "content_type", "payload_sha256"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if self.payload_size_bytes < 0 or self.created_at_ns < 0 or self.expires_at_ns <= self.created_at_ns:
            raise ValueError("payload size or transfer validity window is invalid")
        if self.source_abi_major < 0 or self.source_abi_minor < 0 or self.target_abi_major < 0 or self.target_abi_minor < 0:
            raise ValueError("ABI values must be non-negative")
        if len(self.payload_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.payload_sha256):
            raise ValueError("payload_sha256 must be lowercase SHA-256 hex")


def validate_transfer(
    manifest: TransferManifest,
    payload: bytes,
    *,
    source: ProviderDescriptor,
    target: ProviderDescriptor,
    policy: AdmissionPolicy,
    now_ns: int,
) -> AdmissionDecision:
    """Validate identity/admission, ABI, TTL, actual payload digest and size before transfer."""
    for provider in (source, target):
        decision = admit_provider(provider, policy)
        if decision.status is not AdmissionStatus.ADMITTED:
            return decision
    if manifest.source_provider_id != source.provider_id or manifest.target_provider_id != target.provider_id:
        return AdmissionDecision(AdmissionStatus.PROVIDER_NOT_ALLOWED, target.provider_id, "manifest source/target IDs do not match admitted providers")
    if (manifest.source_abi_major, manifest.source_abi_minor) != (source.abi_major, source.abi_minor):
        return AdmissionDecision(AdmissionStatus.ABI_MISMATCH, source.provider_id, "source ABI provenance does not match descriptor")
    if (manifest.target_abi_major, manifest.target_abi_minor) != (target.abi_major, target.abi_minor):
        return AdmissionDecision(AdmissionStatus.ABI_MISMATCH, target.provider_id, "target ABI provenance does not match descriptor")
    if now_ns < manifest.created_at_ns or now_ns >= manifest.expires_at_ns:
        return AdmissionDecision(AdmissionStatus.PAYLOAD_LIMIT, target.provider_id, "transfer is not currently valid")
    if not manifest.required_capabilities.issubset(target.capabilities):
        return AdmissionDecision(AdmissionStatus.FEATURE_MISSING, target.provider_id, "target lacks transfer-required capabilities")
    limit = min(source.max_payload_bytes, target.max_payload_bytes, policy.max_payload_bytes)
    if manifest.payload_size_bytes > limit or len(payload) != manifest.payload_size_bytes:
        return AdmissionDecision(AdmissionStatus.PAYLOAD_LIMIT, target.provider_id, "payload size does not match manifest or provider budget")
    actual = hashlib.sha256(payload).hexdigest()
    if actual != manifest.payload_sha256:
        return AdmissionDecision(AdmissionStatus.PAYLOAD_LIMIT, target.provider_id, "payload SHA-256 does not match transfer manifest")
    return AdmissionDecision(AdmissionStatus.ADMITTED, target.provider_id, "payload integrity and provider contracts validated")


@dataclass(frozen=True)
class TransferRecord:
    idempotency_key: str
    manifest_sha256: str
    status: TransferStatus
    attempts: int
    last_error: str | None = None


def _serialized(method):
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return wrapper


def _canonical_manifest_digest(manifest: TransferManifest) -> str:
    body = {
        "transfer_id": manifest.transfer_id,
        "idempotency_key": manifest.idempotency_key,
        "source_provider_id": manifest.source_provider_id,
        "target_provider_id": manifest.target_provider_id,
        "schema_version": manifest.schema_version,
        "content_type": manifest.content_type,
        "payload_size_bytes": manifest.payload_size_bytes,
        "payload_sha256": manifest.payload_sha256,
        "created_at_ns": manifest.created_at_ns,
        "expires_at_ns": manifest.expires_at_ns,
        "required_capabilities": sorted(manifest.required_capabilities),
        "source_abi_major": manifest.source_abi_major,
        "source_abi_minor": manifest.source_abi_minor,
        "target_abi_major": manifest.target_abi_major,
        "target_abi_minor": manifest.target_abi_minor,
    }
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class TransferLedger:
    """In-memory idempotent transfer state machine; persist its events with the CFR journal."""
    def __init__(self) -> None:
        self.records: dict[str, TransferRecord] = {}
        self._lock = threading.RLock()

    @_serialized
    def prepare(self, manifest: TransferManifest) -> TransferRecord:
        manifest_digest = _canonical_manifest_digest(manifest)
        previous = self.records.get(manifest.idempotency_key)
        if previous is not None:
            if previous.manifest_sha256 != manifest_digest:
                raise ValueError("transfer idempotency key reused for different manifest")
            return previous
        record = TransferRecord(manifest.idempotency_key, manifest_digest, TransferStatus.PREPARED, 0)
        self.records[manifest.idempotency_key] = record
        return record

    @_serialized
    def mark_sent(self, key: str) -> TransferRecord:
        record = self._get(key)
        if record.status not in {TransferStatus.PREPARED, TransferStatus.FAILED}:
            if record.status is TransferStatus.SENT:
                return record
            raise ValueError("only prepared/failed transfers may be sent")
        result = TransferRecord(key, record.manifest_sha256, TransferStatus.SENT, record.attempts + 1)
        self.records[key] = result
        return result

    @_serialized
    def acknowledge(self, key: str) -> TransferRecord:
        record = self._get(key)
        if record.status is TransferStatus.ACKNOWLEDGED:
            return record
        if record.status is not TransferStatus.SENT:
            raise ValueError("only sent transfers may be acknowledged")
        result = TransferRecord(key, record.manifest_sha256, TransferStatus.ACKNOWLEDGED, record.attempts)
        self.records[key] = result
        return result

    @_serialized
    def fail(self, key: str, error: str) -> TransferRecord:
        record = self._get(key)
        if record.status is TransferStatus.ACKNOWLEDGED:
            raise ValueError("acknowledged transfer cannot transition to failed")
        if not error or len(error) > 2048:
            raise ValueError("transfer error must be 1–2048 characters")
        result = TransferRecord(key, record.manifest_sha256, TransferStatus.FAILED, record.attempts, error)
        self.records[key] = result
        return result

    def _get(self, key: str) -> TransferRecord:
        try:
            return self.records[key]
        except KeyError as exc:
            raise KeyError(f"unknown transfer idempotency key: {key}") from exc
