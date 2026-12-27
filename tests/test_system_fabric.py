from oranthra.os_layer import PrivacyClass
from oranthra.system_fabric import (
    ComputeTier, ConnectivityPlane, LinkDescriptor, NodeDescriptor,
    RouteStatus, SystemFabric,
)


def node(node_id, tier=ComputeTier.R0_PERSONAL, *, heartbeat=100):
    return NodeDescriptor(
        node_id=node_id, owner_domain="owner-a", tier=tier,
        capabilities=frozenset({"inference"}), max_payload_bytes=10_000_000,
        max_processing_privacy=PrivacyClass.BIOMETRIC,
        identity_verified=True, identity_valid_until_ns=10_000,
        heartbeat_at_ns=heartbeat, heartbeat_ttl_ns=1_000,
    )


def link(link_id, source, target, *, planes=None, latency=10_000):
    return LinkDescriptor(
        link_id=link_id, source_node_id=source, target_node_id=target,
        planes=frozenset(planes or {ConnectivityPlane.DATA, ConnectivityPlane.EVENT_TIME}),
        bandwidth_bytes_per_s=10_000_000, latency_p95_ns=latency,
        energy_uj_per_mib=2.0, max_payload_bytes=10_000_000,
        measured_at_ns=100, measurement_ttl_ns=1_000,
        confidentiality_verified=True, integrity_verified=True,
    )


def test_route_uses_fresh_trusted_links_and_is_deterministic():
    fabric = SystemFabric()
    for item in (node("r0"), node("r1", ComputeTier.R1_PORTABLE), node("r2", ComputeTier.R2_STATIONARY)):
        fabric.register_node(item)
    fabric.register_link(link("slow", "r0", "r2", latency=90_000))
    fabric.register_link(link("fast-a", "r0", "r1", latency=10_000))
    fabric.register_link(link("fast-b", "r1", "r2", latency=10_000))
    result = fabric.route("r0", "r2", plane=ConnectivityPlane.DATA, payload_bytes=1024, now_ns=200)
    assert result.status is RouteStatus.ROUTED
    assert result.route.link_path == ("fast-a", "fast-b")


def test_same_node_route_does_not_require_a_network_link():
    fabric = SystemFabric()
    fabric.register_node(node("r0"))
    result = fabric.route("r0", "r0", plane=ConnectivityPlane.DATA, payload_bytes=0, now_ns=200)
    assert result.status is RouteStatus.ROUTED
    assert result.route.latency_p95_ns == 0


def test_unverified_or_stale_link_is_not_routable():
    fabric = SystemFabric()
    fabric.register_node(node("a"))
    fabric.register_node(node("b", ComputeTier.R1_PORTABLE))
    bad = link("ab", "a", "b")
    fabric.register_link(LinkDescriptor(
        **{**bad.__dict__, "confidentiality_verified": False}
    ))
    result = fabric.route("a", "b", plane=ConnectivityPlane.DATA, payload_bytes=100, now_ns=200)
    assert result.status is RouteStatus.NO_ROUTE


def test_power_safety_is_not_a_network_route():
    fabric = SystemFabric()
    fabric.register_node(node("a"))
    result = fabric.route(
        "a", "a", plane=ConnectivityPlane.POWER_RESET_SAFETY,
        payload_bytes=0, now_ns=200,
    )
    assert result.status is RouteStatus.INVALID_REQUEST


def test_intermediate_node_payload_budget_is_enforced():
    fabric = SystemFabric()
    fabric.register_node(node("source"))
    fabric.register_node(NodeDescriptor(
        node_id="middle", owner_domain="owner-a", tier=ComputeTier.R1_PORTABLE,
        capabilities=frozenset({"inference"}), max_payload_bytes=50,
        max_processing_privacy=PrivacyClass.BIOMETRIC,
        identity_verified=True, identity_valid_until_ns=10_000,
        heartbeat_at_ns=100, heartbeat_ttl_ns=1_000,
    ))
    fabric.register_node(node("target", ComputeTier.R2_STATIONARY))
    fabric.register_link(link("source-middle", "source", "middle"))
    fabric.register_link(link("middle-target", "middle", "target"))
    result = fabric.route(
        "source", "target", plane=ConnectivityPlane.DATA,
        payload_bytes=100, now_ns=200,
    )
    assert result.status is RouteStatus.NO_ROUTE
