from __future__ import annotations
import pytest

from oranthra.buffer_fabric import (
    BufferAccessMode,BufferAccessRequest,BufferDataClass,BufferTransferMode,
    BufferTransferPlanner,ComputeBufferDescriptor,ComputeBufferRegistry,
)
from oranthra.compute_fabric import (
    AcceleratorKind,AcceleratorProfile,ComputeNodeProfile,ComputeNodeRole,
    MemoryDomain,MemoryPoolProfile,PowerMode,
)
from oranthra.os_layer import PrivacyClass
from oranthra.system_fabric import (
    ComputeTier,ConnectivityPlane,LinkDescriptor,NodeDescriptor,SystemFabric,
)


def node(name):
    return NodeDescriptor(
        node_id=name,owner_domain="owner-1",tier=ComputeTier.R0_PERSONAL,
        capabilities=frozenset({"neural.feature.consume","spatial.scene.consume"}),
        max_payload_bytes=1_000_000,max_processing_privacy=PrivacyClass.BIOMETRIC,
        identity_verified=True,identity_valid_until_ns=10000,
        heartbeat_at_ns=100,heartbeat_ttl_ns=1000,
    )


def profile(name):
    return ComputeNodeProfile(
        node_id=name,role=ComputeNodeRole.MAIN_COMPUTE_PUCK if name=="puck" else ComputeNodeRole.PHONE,
        profile_id="profile:"+name,configuration_epoch=1,
        accelerators=(AcceleratorProfile(
            engine_id=name+":cpu",kind=AcceleratorKind.CPU,vendor="test",
            architecture="cpu-v1",supported_kernel_ids=frozenset({"buffer.consumer"}),
            supported_capabilities=frozenset({"neural.feature.consume","spatial.scene.consume"}),
            supported_precisions=frozenset({"fp32"}),supported_runtimes=frozenset({"native"}),
            max_concurrent_contexts=4,max_tensor_bytes=1_000_000,profile_epoch=1,
        ),),
        memory_pools=(MemoryPoolProfile(
            pool_id=name+":secure",domain=MemoryDomain.SECURE,
            capacity_bytes=1_000_000,free_bytes=1_000_000,
            privacy_ceiling=PrivacyClass.BIOMETRIC,secure=True,
            zero_copy_local=True,dma_buf_import=True,observed_at_ns=100,valid_for_ns=1000,
        ),),
        runtime_ids=frozenset({"native"}),power_mode=PowerMode.BATTERY,
        local_sensor_ingress=frozenset({"neural"}),local_fallback_capabilities=frozenset(),
        secure_boot_verified=True,secure_execution_available=True,
        power_headroom_mw=1000,thermal_headroom_millic=10000,
        profiled_at_ns=100,valid_for_ns=1000,
    )


def raw_descriptor(*,consent=None,consent_expiry=None):
    return ComputeBufferDescriptor(
        buffer_id="buffer:neural:1",producer_node_id="puck",owner_domain="owner-1",
        schema_id="nira.features.v1",format_id="float-vector",element_type="float32",
        shape=(4,),element_size_bytes=4,size_bytes=16,
        data_class=BufferDataClass.RAW_NEURAL,privacy_class=PrivacyClass.BIOMETRIC,
        memory_domain=MemoryDomain.SECURE,memory_pool_id="puck:secure",secure=True,
        created_at_ns=102,valid_until_ns=9000,event_time_ns=100,
        timestamp_uncertainty_ns=2,purpose_ref="purpose:online-inference",
        permission_ref="permission:local-neural",provenance_ref="nira:preprocess:1",
        calibration_ref="cal:nira:1",content_sha256="a"*64,
        storage_handle_ref="opaque-buffer-handle:1",export_consent_ref=consent,
        export_consent_expires_at_ns=consent_expiry,
    )


def setup():
    fabric=SystemFabric()
    fabric.register_node(node("puck")); fabric.register_node(node("phone"))
    fabric.register_link(LinkDescriptor(
        link_id="puck-phone-data",source_node_id="puck",target_node_id="phone",
        planes=frozenset({ConnectivityPlane.DATA}),bandwidth_bytes_per_s=10_000_000,
        latency_p95_ns=1_000_000,energy_uj_per_mib=1.0,max_payload_bytes=1_000_000,
        measured_at_ns=100,measurement_ttl_ns=1000,
        confidentiality_verified=True,integrity_verified=True,transport_id="wifi_direct",
    ))
    registry=ComputeBufferRegistry(descriptor_verifier=lambda descriptor:True)
    registry.register(raw_descriptor())
    profiles={"puck":profile("puck"),"phone":profile("phone")}
    return fabric,registry,profiles


def request(destination,**kwargs):
    base=dict(
        request_id="request:1",buffer_id="buffer:neural:1",
        destination_node_id=destination,access_mode=BufferAccessMode.READ,
        expected_schema_id="nira.features.v1",
        maximum_privacy_class=PrivacyClass.BIOMETRIC,
        required_memory_domain=MemoryDomain.SECURE,
        required_capability="neural.feature.consume",require_secure_memory=True,
    )
    base.update(kwargs)
    return BufferAccessRequest(**base)


def test_same_node_secure_buffer_can_use_local_zero_copy():
    fabric,registry,profiles=setup()
    plan=BufferTransferPlanner(fabric=fabric,profiles=profiles,registry=registry).plan(
        request("puck"),now_ns=120,
    )
    assert plan.mode is BufferTransferMode.LOCAL_ZERO_COPY
    assert plan.route is None
    assert plan.destination_memory_pool_id=="puck:secure"


def test_raw_neural_buffer_cannot_be_exported_without_matching_consent():
    fabric,registry,profiles=setup()
    plan=BufferTransferPlanner(fabric=fabric,profiles=profiles,registry=registry).plan(
        request("phone"),now_ns=120,
    )
    assert plan.mode is BufferTransferMode.REJECTED
    assert "remains local" in plan.reason


def test_raw_neural_export_requires_matching_unexpired_consent_and_authenticated_data_route():
    fabric,_,profiles=setup()
    registry=ComputeBufferRegistry(descriptor_verifier=lambda descriptor:True)
    registry.register(raw_descriptor(consent="consent:explicit-export",consent_expiry=500))
    plan=BufferTransferPlanner(fabric=fabric,profiles=profiles,registry=registry).plan(
        request("phone",allow_sensitive_export=True,export_consent_ref="consent:explicit-export"),
        now_ns=120,
    )
    assert plan.mode is BufferTransferMode.NETWORK_STREAM
    assert plan.route.link_path==("puck-phone-data",)
    expired=BufferTransferPlanner(fabric=fabric,profiles=profiles,registry=registry).plan(
        request("phone",allow_sensitive_export=True,export_consent_ref="consent:explicit-export"),
        now_ns=501,
    )
    assert expired.mode is BufferTransferMode.REJECTED


def test_buffer_rejects_privacy_mismatch_and_stale_or_revoked_lease():
    fabric,registry,profiles=setup()
    planner=BufferTransferPlanner(fabric=fabric,profiles=profiles,registry=registry)
    assert planner.plan(request("puck",maximum_privacy_class=PrivacyClass.PERSONAL),now_ns=120).mode is BufferTransferMode.REJECTED
    registry.revoke("buffer:neural:1")
    with pytest.raises(PermissionError,match="revoked"):
        planner.plan(request("puck"),now_ns=120)


def test_nested_buffer_metadata_never_exposes_raw_pointer_address():
    descriptor=raw_descriptor()
    assert descriptor.storage_handle_ref.startswith("opaque-")
    assert "0x" not in descriptor.storage_handle_ref
