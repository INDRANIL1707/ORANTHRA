from oranthra.os_layer import PrivacyClass
from oranthra.placement import (
    ComputePlacementBroker, ComputeWorkload, EffectClass, LocalityPolicy,
    PlacementStatus, ProfileEvidence, ProviderResources, RuntimeProfile,
)
from oranthra.system_fabric import (
    ComputeTier, ConnectivityPlane, LinkDescriptor, NodeDescriptor, SystemFabric,
)


def make_node(node_id, tier):
    return NodeDescriptor(
        node_id=node_id, owner_domain="owner-a", tier=tier,
        capabilities=frozenset({"nira.inference"}), max_payload_bytes=10_000_000,
        max_processing_privacy=PrivacyClass.BIOMETRIC,
        identity_verified=True, identity_valid_until_ns=100_000,
        heartbeat_at_ns=100, heartbeat_ttl_ns=10_000,
    )


def make_provider(node_id, runtime, *, evidence=ProfileEvidence.MEASURED):
    profile = RuntimeProfile(
        kernel_id="nira.encoder", p50_runtime_ns=runtime // 2,
        p95_runtime_ns=runtime, energy_uj=100, memory_required_bytes=1024,
        average_power_mw=200, thermal_rise_millic=100,
        evidence=evidence, profiled_at_ns=100, valid_for_ns=10_000,
    )
    return ProviderResources(
        node_id=node_id, free_memory_bytes=1_000_000, power_headroom_mw=500,
        thermal_headroom_millic=1_000, active_jobs=0, max_concurrent_jobs=2,
        queue_delay_p95_ns=1_000, observed_at_ns=100, valid_for_ns=10_000,
        kernel_profiles={"nira.encoder": profile},
    )


def workload(source="r0", **kwargs):
    values = dict(
        workload_id="w1", kernel_id="nira.encoder", source_node_id=source,
        owner_domain="owner-a", required_capabilities=frozenset({"nira.inference"}),
        privacy_class=PrivacyClass.BIOMETRIC, locality=LocalityPolicy.OWNER_DOMAIN,
        input_bytes=0, output_bytes=0, created_at_ns=100, deadline_ns=50_000,
        memory_required_bytes=1024, effect_class=EffectClass.PURE,
    )
    values.update(kwargs)
    return ComputeWorkload(**values)


def test_local_measured_candidate_is_proposed_not_dispatched():
    fabric = SystemFabric()
    fabric.register_node(make_node("r0", ComputeTier.R0_PERSONAL))
    decision = ComputePlacementBroker().plan(
        workload(), [make_provider("r0", 5_000)], fabric=fabric, now_ns=200,
    )
    assert decision.status is PlacementStatus.PROPOSED_MEASURED
    assert decision.selected_node_id == "r0"
    assert "proposal only" in decision.reason


def test_hard_deadline_rejects_assumed_runtime_profile():
    fabric = SystemFabric()
    fabric.register_node(make_node("r0", ComputeTier.R0_PERSONAL))
    decision = ComputePlacementBroker().plan(
        workload(), [make_provider("r0", 5_000, evidence=ProfileEvidence.ASSUMED)],
        fabric=fabric, now_ns=200,
    )
    assert decision.status is PlacementStatus.NO_FEASIBLE_TARGET
    assert "hard_deadline_requires_profiled_or_measured_runtime" in decision.candidates[0].reasons


def test_remote_biometric_requires_explicit_permission_and_routes():
    fabric = SystemFabric()
    fabric.register_node(make_node("r0", ComputeTier.R0_PERSONAL))
    fabric.register_node(make_node("cloud", ComputeTier.REMOTE))
    for plane in (ConnectivityPlane.DATA, ConnectivityPlane.EVENT_TIME):
        fabric.register_link(LinkDescriptor(
            link_id=plane.value + "-up", source_node_id="r0", target_node_id="cloud",
            planes=frozenset({plane}), bandwidth_bytes_per_s=10_000_000,
            latency_p95_ns=1_000, energy_uj_per_mib=1.0, max_payload_bytes=10_000_000,
            measured_at_ns=100, measurement_ttl_ns=10_000,
            confidentiality_verified=True, integrity_verified=True,
        ))
        if plane is ConnectivityPlane.DATA:
            fabric.register_link(LinkDescriptor(
                link_id=plane.value + "-down", source_node_id="cloud", target_node_id="r0",
                planes=frozenset({plane}), bandwidth_bytes_per_s=10_000_000,
                latency_p95_ns=1_000, energy_uj_per_mib=1.0, max_payload_bytes=10_000_000,
                measured_at_ns=100, measurement_ttl_ns=10_000,
                confidentiality_verified=True, integrity_verified=True,
            ))
    providers = [make_provider("cloud", 5_000)]
    denied = ComputePlacementBroker().plan(
        workload(locality=LocalityPolicy.ANY_TRUSTED, allow_remote=True),
        providers, fabric=fabric, now_ns=200,
    )
    assert denied.status is PlacementStatus.NO_FEASIBLE_TARGET
    assert "explicit_remote_consent_reference_required" in denied.candidates[0].reasons
    admitted = ComputePlacementBroker().plan(
        workload(locality=LocalityPolicy.ANY_TRUSTED, allow_remote=True, remote_consent_ref="consent:remote-7"),
        providers, fabric=fabric, now_ns=200,
    )
    assert admitted.status is PlacementStatus.PROPOSED_MEASURED
    assert admitted.selected_node_id == "cloud"
