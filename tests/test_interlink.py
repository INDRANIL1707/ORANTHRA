from __future__ import annotations
import pytest
from oranthra.os_layer import PrivacyClass
from oranthra.system_fabric import (
    ComputeTier,ConnectivityPlane,LinkDescriptor,NodeDescriptor,SystemFabric,RouteStatus,
)
from oranthra.interlink import (
    BundleStatus,CapabilityNegotiator,CapabilityOffer,DiscoveryMechanism,
    FederationStatus,InterLinkPlanner,PeerAdvertisement,PeerAttestation,
    PeerDirectory,PeerLifecycle,PeerRole,PlaneRequirement,
)


def node(node_id,*,caps=("spatial.present","task.handoff"),tier=ComputeTier.R1_PORTABLE):
    return NodeDescriptor(
        node_id=node_id,owner_domain="owner-1",tier=tier,
        capabilities=frozenset(caps),max_payload_bytes=2_000_000,
        max_processing_privacy=PrivacyClass.BIOMETRIC,
        identity_verified=True,identity_valid_until_ns=10000,
        heartbeat_at_ns=100,heartbeat_ttl_ns=1000,
        protocols=frozenset({"oranthra.control.v1"}),
    )


def offer(capability="task.handoff",minor=(0,3),privacy=PrivacyClass.BIOMETRIC,
          planes=(ConnectivityPlane.CONTROL,ConnectivityPlane.EVENT_TIME)):
    return CapabilityOffer(
        capability_id=capability,schema_id="task.handoff.v1",major_version=1,
        minimum_minor_version=minor[0],maximum_minor_version=minor[1],
        planes=frozenset(planes),max_privacy_class=privacy,max_payload_bytes=100000,
        max_rate_hz=60.0,supports_cancel=True,supports_resume=True,
        supports_deduplication=True,
    )


def advertisement(node_id,now=100):
    return PeerAdvertisement(
        advertisement_id="adv:"+node_id,node_id=node_id,display_label=node_id,
        roles=frozenset({PeerRole.VISOR,PeerRole.PHONE}),
        mechanism=DiscoveryMechanism.MDNS,discovered_at_ns=now,expires_at_ns=5000,
        transport_hints=frozenset({"wifi","ble"}),
        advertised_service_ids=frozenset({"task.handoff"}),
    )


def test_negotiation_intersects_schema_version_privacy_and_semantics():
    a=offer(minor=(0,4),privacy=PrivacyClass.BIOMETRIC)
    b=offer(minor=(2,3),privacy=PrivacyClass.PERSONAL)
    result=CapabilityNegotiator.negotiate((a,),(b,))
    assert result.status.value=="negotiated"
    selected=result.negotiated[0]
    assert selected.selected_minor_version==3
    assert selected.max_privacy_class is PrivacyClass.PERSONAL
    assert selected.supports_resume and selected.supports_deduplication


def test_discovery_does_not_admit_peer_until_attestation_and_negotiation():
    directory=PeerDirectory()
    directory.discover(advertisement("phone"),now_ns=110)
    descriptor=node("phone")
    attestation=PeerAttestation(
        node_id="phone",owner_domain="owner-1",verifier_ref="trust:1",
        identity_ref="key:phone",verified=False,valid_until_ns=9000,
        permitted_capabilities=frozenset({"task.handoff"}),
    )
    negotiated=CapabilityNegotiator.negotiate((offer(),),(offer(),))
    result=directory.admit(descriptor,attestation,negotiated,now_ns=120)
    assert result.status is FederationStatus.REJECTED
    assert result.peer.lifecycle is PeerLifecycle.QUARANTINED


def test_peer_admission_requires_trust_and_limits_negotiated_privacy():
    directory=PeerDirectory()
    directory.discover(advertisement("workstation"),now_ns=110)
    descriptor=node("workstation")
    attestation=PeerAttestation(
        node_id="workstation",owner_domain="owner-1",verifier_ref="trust:2",
        identity_ref="key:workstation",verified=True,valid_until_ns=9000,
        permitted_capabilities=frozenset({"task.handoff"}),
    )
    result=directory.admit(
        descriptor,attestation,
        CapabilityNegotiator.negotiate((offer(),),(offer(),)),now_ns=120,
    )
    assert result.status is FederationStatus.ADMITTED
    assert result.peer.lifecycle is PeerLifecycle.ADMITTED
    assert directory.heartbeat("workstation",now_ns=130).lifecycle is PeerLifecycle.ADMITTED


def test_peer_directory_rejects_unadmitted_or_expired_peers():
    directory=PeerDirectory()
    directory.discover(advertisement("phone",now=100),now_ns=110)
    assert directory.get("phone").lifecycle is PeerLifecycle.DISCOVERED
    assert directory.get("phone").identity_ref is None
    directory.revoke("phone",reason="user revoked")
    assert directory.get("phone").lifecycle is PeerLifecycle.REVOKED


def test_independent_control_data_and_event_time_paths_form_one_interlink_bundle():
    fabric=SystemFabric()
    fabric.register_node(node("visor",tier=ComputeTier.R0_PERSONAL))
    fabric.register_node(node("phone",tier=ComputeTier.R1_PORTABLE))
    common=dict(
        source_node_id="visor",target_node_id="phone",
        bandwidth_bytes_per_s=50_000_000,latency_p95_ns=2_000_000,
        energy_uj_per_mib=2.0,max_payload_bytes=2_000_000,
        measured_at_ns=100,measurement_ttl_ns=1000,
        confidentiality_verified=True,integrity_verified=True,
    )
    for plane in (ConnectivityPlane.CONTROL,ConnectivityPlane.DATA,ConnectivityPlane.EVENT_TIME):
        fabric.register_link(LinkDescriptor(
            link_id="visor-phone-"+plane.value,planes=frozenset({plane}),**common,
        ))
    decision=InterLinkPlanner(fabric).plan(
        "visor","phone",(
            PlaneRequirement(ConnectivityPlane.CONTROL,512),
            PlaneRequirement(ConnectivityPlane.DATA,100000),
            PlaneRequirement(ConnectivityPlane.EVENT_TIME,256),
            PlaneRequirement(ConnectivityPlane.MANAGEMENT,256,required=False),
        ),now_ns=150,
    )
    assert decision.status is BundleStatus.PARTIAL
    assert set(decision.bundle.routes)=={
        ConnectivityPlane.CONTROL,ConnectivityPlane.DATA,ConnectivityPlane.EVENT_TIME,
    }
    assert decision.bundle.missing_optional_planes==(ConnectivityPlane.MANAGEMENT,)


def test_required_event_time_route_missing_blocks_bundle():
    fabric=SystemFabric()
    fabric.register_node(node("visor")); fabric.register_node(node("desktop"))
    fabric.register_link(LinkDescriptor(
        link_id="control",source_node_id="visor",target_node_id="desktop",
        planes=frozenset({ConnectivityPlane.CONTROL}),bandwidth_bytes_per_s=1000000,
        latency_p95_ns=1,max_payload_bytes=100000,energy_uj_per_mib=0,
        measured_at_ns=100,measurement_ttl_ns=1000,
        confidentiality_verified=True,integrity_verified=True,
    ))
    result=InterLinkPlanner(fabric).plan(
        "visor","desktop",(
            PlaneRequirement(ConnectivityPlane.CONTROL,10),
            PlaneRequirement(ConnectivityPlane.EVENT_TIME,10),
        ),now_ns=110,
    )
    assert result.status is BundleStatus.UNROUTABLE
