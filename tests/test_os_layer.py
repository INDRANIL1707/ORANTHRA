import json

import pytest

from oranthra.os_layer import (
    AuthorityStatus, CapabilityGrant, CommandAuthority, CommandOrigin, CommandRequest,
    CommandRisk, ConfirmationChannel, ConfirmationReceipt, DeviceRegistry, EventIngress,
    IngressStatus, InputChannel, InputEvent, OranthraOSLayer, PrivacyClass,
    ProviderDescriptor, ProviderTrustStatus, RegistrationStatus, TrustDecision,
)


def event(event_id="e1", seq=1, now=100, *, source="mic", channel=InputChannel.VOICE,
          payload=None, expires=None, uncertainty=10):
    return InputEvent(event_id, source, seq, channel, "sample", now, uncertainty,
                      "trace:" + event_id, payload or {"value": "hello"}, 0.9,
                      PrivacyClass.PERSONAL, expires)


def descriptor(device="phone-local", *, local=True, caps=frozenset({"display.show", "device.lock"}), last_seen=100):
    return ProviderDescriptor(device, device, "android", caps,
                              frozenset({"os.event.v1", "os.command.v1"}), local, last_seen)


def verifier(provider, now):
    return TrustDecision(ProviderTrustStatus.VERIFIED, "fingerprint:" + provider.device_id,
                         "attestation:" + provider.device_id, now + 10_000)


def request(*, request_id="r1", risk=CommandRisk.LOW, local_only=False, operation="display.show"):
    capability = "device.lock" if operation == "device.lock" else "display.show"
    return CommandRequest(request_id, "user-1", "phone-local", operation,
                          capability, "idem:" + request_id,
                          {"text": "Hello ORANTHRA"}, ("evidence:e1",), 100, 500,
                          risk, CommandOrigin.MODEL_HYPOTHESIS, local_only=local_only)


def grant(*, max_risk=CommandRisk.LOW, local_only=False, confirmation=False):
    return CapabilityGrant("grant-1", "user-1", frozenset({"display.show", "device.lock"}),
                           frozenset({"phone-local"}), max_risk, 0, 1000, local_only, confirmation)


def registry(provider=None):
    reg = DeviceRegistry(verifier)
    result = reg.register(provider or descriptor(), now_ns=100)
    assert result.status is RegistrationStatus.ACCEPTED
    return reg


def test_input_event_is_canonical_and_rejects_nonfinite_payload():
    a = event(payload={"b": 2, "a": 1})
    b = event(event_id="e1", payload={"a": 1, "b": 2})
    assert a.fingerprint == b.fingerprint
    with pytest.raises(ValueError):
        event(payload={"bad": float("nan")})
    nested = event(payload={"nested": {"items": [1]}})
    with pytest.raises(TypeError):
        nested.payload["nested"]["x"] = 2
    with pytest.raises(TypeError):
        nested.payload["nested"]["items"][0] = 2
    with pytest.raises(ValueError):
        InputEvent("e", "s", 0, InputChannel.VOICE, "x", 0, -1, "p", {})


def test_ingress_accepts_then_deduplicates_and_does_not_mutate_sequence_on_duplicate():
    ingress = EventIngress(capacity=2, max_age_ns=1000)
    assert ingress.publish(event(), now_ns=100).status is IngressStatus.ACCEPTED
    assert ingress.publish(event(), now_ns=100).status is IngressStatus.DUPLICATE
    assert ingress.publish(event(event_id="e2", seq=1), now_ns=100).status is IngressStatus.OUT_OF_ORDER
    assert [e.event_id for e in ingress.drain()] == ["e1"]


def test_ingress_detects_event_id_conflict():
    ingress = EventIngress(max_age_ns=1000)
    assert ingress.publish(event(), now_ns=100).status is IngressStatus.ACCEPTED
    altered = event(payload={"value": "different"})
    assert ingress.publish(altered, now_ns=100).status is IngressStatus.EVENT_ID_CONFLICT


def test_ingress_expires_stale_future_oversize_and_backpressure():
    ingress = EventIngress(capacity=1, max_age_ns=10, max_future_skew_ns=2, max_payload_bytes=32)
    assert ingress.publish(event("expired", now=100, expires=101), now_ns=101).status is IngressStatus.EXPIRED
    assert ingress.publish(event("stale", now=1), now_ns=100).status is IngressStatus.STALE
    assert ingress.publish(event("future", now=200), now_ns=100).status is IngressStatus.FUTURE_EVENT
    big = event("big", now=100, payload={"x": "x" * 50})
    assert ingress.publish(big, now_ns=100).status is IngressStatus.TOO_LARGE
    assert ingress.publish(event("ok", now=100), now_ns=100).status is IngressStatus.ACCEPTED
    assert ingress.publish(event("blocked", seq=2, now=100), now_ns=100).status is IngressStatus.BACKPRESSURE
    assert ingress.depth == 1


def test_ingress_drain_requires_positive_count():
    with pytest.raises(ValueError):
        EventIngress().drain(max_items=0)


def test_registry_fails_closed_without_verifier_and_rejects_expired_trust():
    desc = descriptor()
    assert DeviceRegistry(None).register(desc, now_ns=100).status is RegistrationStatus.UNTRUSTED
    expired = DeviceRegistry(lambda p, now: TrustDecision(ProviderTrustStatus.VERIFIED, "fp", "att", now))
    assert expired.register(desc, now_ns=100).status is RegistrationStatus.STALE


def test_registry_routes_local_first_and_local_only_never_selects_remote():
    reg = DeviceRegistry(verifier)
    assert reg.register(descriptor("remote", local=False, last_seen=99), now_ns=100).status is RegistrationStatus.ACCEPTED
    assert reg.register(descriptor("phone-local", local=True, last_seen=90), now_ns=100).status is RegistrationStatus.ACCEPTED
    assert reg.resolve(capability="display.show", now_ns=100, max_heartbeat_age_ns=100).descriptor.device_id == "phone-local"
    assert reg.resolve(capability="display.show", now_ns=100, max_heartbeat_age_ns=100, local_only=True).descriptor.device_id == "phone-local"
    assert reg.resolve(capability="missing", now_ns=100, max_heartbeat_age_ns=100) is None


def test_registry_rejects_stale_heartbeat_and_schema_mismatch():
    reg = registry(descriptor(last_seen=0))
    assert reg.resolve(capability="display.show", now_ns=100, max_heartbeat_age_ns=10) is None
    assert reg.resolve(capability="display.show", now_ns=100, max_heartbeat_age_ns=100,
                       schema_version="os.event.v9") is None


def test_low_risk_command_requires_grant_and_verified_provider_and_emits_audit():
    class Audit:
        def __init__(self): self.events = []
        def append(self, event_type, payload, *, timestamp_ns=None): self.events.append((event_type, payload, timestamp_ns))
    audit = Audit()
    auth = CommandAuthority(audit)
    provider = registry().get("phone-local", now_ns=101)
    result = auth.authorize(request(), grant(), provider, now_ns=120)
    assert result.status is AuthorityStatus.PERMITTED and result.permit is not None
    assert audit.events[-1][0] == "os.command.authority_decision"
    assert audit.events[-1][1]["origin"] == "model_hypothesis"
    assert auth.authorize(request(), grant(), provider, now_ns=121).status is AuthorityStatus.DUPLICATE


def test_high_risk_command_requires_request_bound_direct_user_confirmation():
    auth = CommandAuthority(type("Audit", (), {"append": lambda self, *a, **k: None})())
    provider = registry().get("phone-local", now_ns=101)
    req = request(risk=CommandRisk.HIGH, operation="device.lock")
    g = grant(max_risk=CommandRisk.HIGH)
    assert auth.authorize(req, g, provider, now_ns=120).status is AuthorityStatus.NEEDS_CONFIRMATION
    confirmation = ConfirmationReceipt("confirm-1", req.request_id, req.principal_id,
        ConfirmationChannel.PHYSICAL_CONTROL, 119, 200, "human-intent-verifier", "att:confirm-1")
    permitted = auth.authorize(req, g, provider, now_ns=120, confirmation=confirmation)
    assert permitted.status is AuthorityStatus.PERMITTED
    assert permitted.permit.confirmation_id == "confirm-1"
    assert auth.authorize(request(request_id="r2", risk=CommandRisk.HIGH, operation="device.lock"),
                          g, provider, now_ns=120, confirmation=confirmation).status is AuthorityStatus.DENIED


def test_authority_denies_wrong_principal_target_capability_risk_and_locality():
    auth = CommandAuthority(type("Audit", (), {"append": lambda self, *a, **k: None})())
    provider = registry().get("phone-local", now_ns=101)
    req = request(local_only=True)
    assert auth.authorize(req, grant(local_only=True), None, now_ns=120).status is AuthorityStatus.DENIED
    assert auth.authorize(req, grant(max_risk=CommandRisk.LOW), provider, now_ns=600).status is AuthorityStatus.EXPIRED
    wrong = CapabilityGrant("wrong", "other-user", frozenset({"display.show"}),
                            frozenset({"phone-local"}), CommandRisk.LOW, 0, 1000)
    assert auth.authorize(request(request_id="r2"), wrong, provider, now_ns=120).status is AuthorityStatus.DENIED
    no_cap = CapabilityGrant("no-cap", "user-1", frozenset({"camera.capture"}),
                             frozenset({"phone-local"}), CommandRisk.LOW, 0, 1000)
    assert auth.authorize(request(request_id="r3"), no_cap, provider, now_ns=120).status is AuthorityStatus.DENIED
    bad_schema_desc = ProviderDescriptor("schema-device", "schema-device", "android", frozenset({"display.show"}),
                                         frozenset({"os.event.v1"}), True, 100)
    bad_schema_reg = DeviceRegistry(verifier)
    assert bad_schema_reg.register(bad_schema_desc, now_ns=100).status is RegistrationStatus.ACCEPTED
    bad_schema_provider = bad_schema_reg.get("schema-device", now_ns=101)
    schema_req = CommandRequest("schema-r", "user-1", "schema-device", "display.show", "display.show",
                                "schema-idem", {}, (), 100, 500, CommandRisk.LOW, CommandOrigin.HUMAN_DIRECT)
    schema_grant = CapabilityGrant("schema-grant", "user-1", frozenset({"display.show"}),
                                   frozenset({"schema-device"}), CommandRisk.LOW, 0, 1000)
    assert auth.authorize(schema_req, schema_grant, bad_schema_provider, now_ns=120).status is AuthorityStatus.DENIED
    remote_desc = descriptor("remote", local=False)
    remote_reg = registry(remote_desc)
    remote = remote_reg.get("remote", now_ns=101)
    assert auth.authorize(req, grant(local_only=False), remote, now_ns=120).status is AuthorityStatus.DENIED


def test_runtime_composes_ingress_registry_and_command_authority():
    class Audit:
        def append(self, *args, **kwargs): pass
    reg = registry()
    runtime = OranthraOSLayer(EventIngress(), reg, CommandAuthority(Audit()))
    assert runtime.receive(event(), now_ns=100).status is IngressStatus.ACCEPTED
    assert runtime.next_events()[0].event_id == "e1"
    assert runtime.route(capability="display.show", now_ns=101, max_heartbeat_age_ns=100).descriptor.device_id == "phone-local"


def test_schema_files_are_valid_json_and_match_v1_contracts():
    from pathlib import Path
    schema_dir = Path(__file__).parents[1] / "schemas"
    event_schema = json.loads((schema_dir / "os_input_event_v1.schema.json").read_text())
    command_schema = json.loads((schema_dir / "os_command_request_v1.schema.json").read_text())
    assert event_schema["$schema"].endswith("2020-12/schema")
    assert event_schema["properties"]["event_id"]["type"] == "string"
    assert command_schema["properties"]["schema_version"]["const"] == "os.command.v1"
