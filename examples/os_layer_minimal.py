"""Minimal local-only Sensorium -> provider -> command-authority walkthrough."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic_ns

from oranthra.os_layer import (
    CapabilityGrant, CommandAuthority, CommandOrigin, CommandRequest, CommandRisk,
    DeviceRegistry, EventIngress, InputChannel, InputEvent, OranthraOSLayer,
    PrivacyClass, ProviderDescriptor, ProviderTrustStatus, TrustDecision,
)
from oranthra.runtime import DurableJournal


def main() -> None:
    with TemporaryDirectory(prefix="oranthra-os-demo-") as directory:
        now = monotonic_ns()
        journal = DurableJournal(Path(directory) / "os-audit.jsonl")
        ingress = EventIngress(capacity=128, max_age_ns=500_000_000)

        # This callable stands in for a platform trust adapter for the demo only.
        # Production must verify cryptographic identity, expiry and revocation.
        def trust_verifier(provider, current_ns):
            return TrustDecision(
                ProviderTrustStatus.VERIFIED,
                identity_fingerprint=f"demo-fingerprint:{provider.device_id}",
                attestation_ref=f"demo-attestation:{provider.device_id}",
                valid_until_ns=current_ns + 60_000_000_000,
            )

        devices = DeviceRegistry(trust_verifier)
        provider = ProviderDescriptor(
            device_id="workstation-local", display_name="Local workstation",
            platform="desktop", capabilities=frozenset({"display.show"}),
            schema_versions=frozenset({"os.event.v1", "os.command.v1"}),
            local=True, last_seen_ns=now,
        )
        if devices.register(provider, now_ns=now).status.value != "accepted":
            raise RuntimeError("demo provider registration failed")

        runtime = OranthraOSLayer(ingress, devices, CommandAuthority(journal))
        observation = InputEvent(
            event_id="demo-event-001", source_id="demo-gaze-adapter", sequence=1,
            channel=InputChannel.GAZE, event_type="target_fixation",
            observed_at_ns=now, timestamp_uncertainty_ns=2_000_000,
            provenance_ref="demo-recording:frame-001",
            payload={"target_ref": "app:notes", "coordinate_frame": "world-v1"},
            confidence=0.94, privacy=PrivacyClass.PERSONAL,
            expires_at_ns=now + 200_000_000, calibration_epoch="cal-gaze-demo-1",
        )
        print("event:", runtime.receive(observation, now_ns=now).status.value)
        provider_ref = runtime.route(
            capability="display.show", now_ns=now,
            max_heartbeat_age_ns=1_000_000_000, schema_version="os.command.v1",
            local_only=True,
        )
        request = CommandRequest(
            request_id="demo-command-001", principal_id="demo-user",
            target_device_id="workstation-local", operation="display.show",
            required_capability="display.show", idempotency_key="demo-idem-001",
            parameters={"target_ref": "app:notes", "mode": "subtle_overlay"},
            evidence_refs=("demo-event-001",), created_at_ns=now,
            expires_at_ns=now + 500_000_000, risk=CommandRisk.LOW,
            origin=CommandOrigin.HUMAN_DIRECT, schema_version="os.command.v1",
            local_only=True,
        )
        grant = CapabilityGrant(
            grant_id="demo-grant-001", principal_id="demo-user",
            capabilities=frozenset({"display.show"}),
            allowed_targets=frozenset({"workstation-local"}),
            max_risk=CommandRisk.LOW, valid_from_ns=now,
            expires_at_ns=now + 2_000_000_000, local_only=True,
        )
        result = runtime.authorize(request, grant, provider_ref, now_ns=now)
        print("authority:", result.status.value, "permit issued:", result.permit is not None)
        print("executed:", False, "(this reference runtime issues permits; it does not execute OS side effects)")


if __name__ == "__main__":
    main()
