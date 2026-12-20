import hashlib
import pytest

from oranthra.federation import (
    AdmissionPolicy, AdmissionStatus, ProviderDescriptor, TransferLedger,
    TransferManifest, TransferStatus, admit_provider, validate_transfer,
)


def provider(pid, *, identity=True, abi=(1, 2), payload=1024, protocols=("state-v1",), features=("snapshot-json",),
             capabilities=("state:read", "state:write")):
    return ProviderDescriptor(pid, abi[0], abi[1], frozenset(protocols), frozenset(features),
                              frozenset(capabilities), payload, identity, "fixture-identity", "test-attestation")


def policy():
    return AdmissionPolicy(1, 1, "state-v1", frozenset({"snapshot-json"}),
                           frozenset({"state:write"}), 512, frozenset({"source", "target"}))


def manifest(payload):
    return TransferManifest("transfer-1", "idem-1", "source", "target", "snapshot-v1", "application/json",
                            len(payload), hashlib.sha256(payload).hexdigest(), 10, 100,
                            frozenset({"state:write"}), 1, 2, 1, 2)


def test_provider_admission_checks_identity_abi_protocol_feature_and_allowlist():
    good = provider("source")
    assert admit_provider(good, policy()).status is AdmissionStatus.ADMITTED
    assert admit_provider(provider("source", identity=False), policy()).status is AdmissionStatus.IDENTITY_UNVERIFIED
    assert admit_provider(provider("source", abi=(2, 0)), policy()).status is AdmissionStatus.ABI_MISMATCH
    assert admit_provider(provider("source", protocols=("legacy",)), policy()).status is AdmissionStatus.PROTOCOL_MISMATCH
    assert admit_provider(provider("source", features=()), policy()).status is AdmissionStatus.FEATURE_MISSING
    assert admit_provider(provider("unknown"), policy()).status is AdmissionStatus.PROVIDER_NOT_ALLOWED


def test_transfer_requires_matching_payload_hash_size_ttl_and_capabilities():
    payload = b'{"state":"checkpoint","version":1}'
    m = manifest(payload)
    source, target = provider("source"), provider("target")
    assert validate_transfer(m, payload, source=source, target=target, policy=policy(), now_ns=50).status is AdmissionStatus.ADMITTED
    assert validate_transfer(m, payload + b"x", source=source, target=target, policy=policy(), now_ns=50).status is AdmissionStatus.PAYLOAD_LIMIT
    with pytest.raises(ValueError):
        TransferManifest("t","k","s","t","v","application/json",1,"bad",1,2,frozenset(),1,0,1,0)
    assert validate_transfer(m, payload, source=source, target=target, policy=policy(), now_ns=100).status is AdmissionStatus.PAYLOAD_LIMIT


def test_transfer_ledger_is_idempotent_and_requires_send_before_ack():
    payload = b'abc'
    m = manifest(payload)
    ledger = TransferLedger()
    prepared = ledger.prepare(m)
    assert ledger.prepare(m) == prepared
    with pytest.raises(ValueError):
        ledger.acknowledge("idem-1")
    sent = ledger.mark_sent("idem-1")
    assert sent.status is TransferStatus.SENT and sent.attempts == 1
    assert ledger.mark_sent("idem-1") == sent
    ack = ledger.acknowledge("idem-1")
    assert ack.status is TransferStatus.ACKNOWLEDGED
    assert ledger.acknowledge("idem-1") == ack
    with pytest.raises(ValueError):
        ledger.fail("idem-1", "late error")


def test_transfer_ledger_rejects_same_idempotency_key_for_different_manifest():
    ledger = TransferLedger()
    a = manifest(b"a")
    b = TransferManifest("transfer-2", a.idempotency_key, a.source_provider_id, a.target_provider_id,
                         a.schema_version, a.content_type, 1, hashlib.sha256(b"b").hexdigest(),
                         a.created_at_ns, a.expires_at_ns, a.required_capabilities,
                         a.source_abi_major, a.source_abi_minor, a.target_abi_major, a.target_abi_minor)
    ledger.prepare(a)
    with pytest.raises(ValueError, match="different manifest"):
        ledger.prepare(b)



def test_transfer_manifest_hash_is_canonical_for_capability_order():
    import dataclasses
    from oranthra.federation import _canonical_manifest_digest
    payload=b"stable"
    first=manifest(payload)
    second=dataclasses.replace(first, required_capabilities=frozenset(reversed(sorted(first.required_capabilities))))
    assert _canonical_manifest_digest(first) == _canonical_manifest_digest(second)
