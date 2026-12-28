from __future__ import annotations

from oranthra.buffer_fabric import (
    BufferAccessMode,BufferAccessRequest,BufferDataClass,BufferTransferMode,
    ComputeBufferDescriptor,ComputeBufferRegistry,
)
from oranthra.compute_fabric import (
    AcceleratorKind,AcceleratorProfile,ComputeFabricCoordinator,ComputeNodeProfile,
    ComputeNodeRole,ComputeStageContract,MemoryDomain,MemoryPoolProfile,
    ModelResidency,ModelResidencyState,PowerMode,ProviderExecutionReceipt,
    ProviderReceiptKind,
)
from oranthra.interlink import (
    CapabilityNegotiator,CapabilityOffer,DiscoveryMechanism,PeerAdvertisement,
    PeerAttestation,PeerRole,
)
from oranthra.os_layer import (
    CommandAuthority,EventIngress,OranthraOSLayer,PrivacyClass,
)
from oranthra.os_runtime import ORANTHRAOSRuntime
from oranthra.placement import (
    ComputeWorkload,LocalityPolicy,ProfileEvidence,ProviderResources,RuntimeProfile,
)
from oranthra.system_fabric import (
    ComputeTier,ConnectivityPlane,SystemFabric,NodeDescriptor,LinkDescriptor,
)


MiB=1024*1024


def node(node_id):
    return NodeDescriptor(
        node_id=node_id,owner_domain="owner-1",tier=ComputeTier.R0_PERSONAL,
        capabilities=frozenset({"rt-jepa.inference","spatial.present"}),
        max_payload_bytes=4*MiB,max_processing_privacy=PrivacyClass.BIOMETRIC,
        identity_verified=True,identity_valid_until_ns=20000,
        heartbeat_at_ns=100,heartbeat_ttl_ns=10000,
        protocols=frozenset({"oranthra.control.v1"}),
    )


def admit(runtime,node_id):
    roles={ "puck":PeerRole.PERSONAL_HUB, "visor":PeerRole.VISOR }
    runtime.discover_federated_peer(PeerAdvertisement(
        advertisement_id="adv:"+node_id,node_id=node_id,display_label=node_id,
        roles=frozenset({roles[node_id]}),mechanism=DiscoveryMechanism.MDNS,
        discovered_at_ns=100,expires_at_ns=10000,
        transport_hints=frozenset({"wifi-direct"}),
        advertised_service_ids=frozenset({"rt-jepa.inference"}),
    ),now_ns=110)
    offer=CapabilityOffer(
        capability_id="rt-jepa.inference",schema_id="rt-jepa-inference.v1",
        major_version=1,minimum_minor_version=0,maximum_minor_version=2,
        planes=frozenset({ConnectivityPlane.CONTROL,ConnectivityPlane.DATA,ConnectivityPlane.EVENT_TIME}),
        max_privacy_class=PrivacyClass.BIOMETRIC,max_payload_bytes=4*MiB,
        max_rate_hz=120.0,supports_cancel=True,supports_resume=True,
        supports_deduplication=True,
    )
    negotiation=CapabilityNegotiator.negotiate((offer,),(offer,))
    attestation=PeerAttestation(
        node_id=node_id,owner_domain="owner-1",verifier_ref="trust:"+node_id,
        identity_ref="identity:"+node_id,verified=True,valid_until_ns=9000,
        permitted_capabilities=frozenset({"rt-jepa.inference"}),
    )
    decision=runtime.admit_federated_peer(node(node_id),attestation,negotiation,now_ns=120)
    assert decision.status.value=="admitted"


def compute_profile(node_id,role=ComputeNodeRole.MAIN_COMPUTE_PUCK):
    return ComputeNodeProfile(
        node_id=node_id,role=role,
        profile_id="profile:"+node_id,configuration_epoch=1,
        accelerators=(AcceleratorProfile(
            engine_id="npu0",kind=AcceleratorKind.NPU,vendor="adapter",
            architecture="npu-v1",supported_kernel_ids=frozenset({"rt-jepa.step"}),
            supported_capabilities=frozenset({"rt-jepa.inference"}),
            supported_precisions=frozenset({"fp16"}),
            supported_runtimes=frozenset({"executorch"}),
            max_concurrent_contexts=1,max_tensor_bytes=4*MiB,profile_epoch=1,
        ),),
        memory_pools=(MemoryPoolProfile(
            pool_id="secure",domain=MemoryDomain.SECURE,
            capacity_bytes=512*MiB,free_bytes=300*MiB,
            privacy_ceiling=PrivacyClass.BIOMETRIC,secure=True,
            zero_copy_local=True,dma_buf_import=True,
            observed_at_ns=100,valid_for_ns=10000,
        ),),
        runtime_ids=frozenset({"executorch"}),power_mode=PowerMode.BATTERY,
        local_sensor_ingress=frozenset({"gaze","imu","neural"}),
        local_fallback_capabilities=frozenset({"gesture.confirm"}),
        secure_boot_verified=True,secure_execution_available=True,
        power_headroom_mw=10000,thermal_headroom_millic=10000,
        profiled_at_ns=100,valid_for_ns=10000,
        supported_puck_transports=frozenset({PuckTransport.BLE,PuckTransport.WIFI_DIRECT}),
    )


def resources(node_id):
    return ProviderResources(
        node_id=node_id,free_memory_bytes=300*MiB,power_headroom_mw=10000,
        thermal_headroom_millic=10000,active_jobs=0,max_concurrent_jobs=1,
        queue_delay_p95_ns=100000,observed_at_ns=100,valid_for_ns=10000,
        kernel_profiles={"rt-jepa.step":RuntimeProfile(
            kernel_id="rt-jepa.step",p50_runtime_ns=1000000,p95_runtime_ns=2000000,
            energy_uj=100,memory_required_bytes=100*MiB,average_power_mw=1000,
            thermal_rise_millic=500,evidence=ProfileEvidence.MEASURED,
            profiled_at_ns=100,valid_for_ns=10000,
        )},
    )


def test_os_exposes_model_aware_compute_reservation_and_provider_receipts():
    fabric=SystemFabric()
    coordinator=ComputeFabricCoordinator(fabric=fabric,profile_verifier=lambda profile,resources:True,residency_verifier=lambda residency:True,receipt_verifier=lambda receipt:True,clock_sync_verifier=lambda evidence:True,health_verifier=lambda snapshot:True)
    devices=type("DeviceRegistryStub",(),{"resolve":lambda *args,**kwargs:None})()
    layer=OranthraOSLayer(EventIngress(capacity=32),devices,CommandAuthority(audit_journal=None))
    runtime=ORANTHRAOSRuntime(os_layer=layer,fabric=fabric,compute_fabric=coordinator)
    admit(runtime,"puck")
    runtime.register_compute_endpoint(compute_profile("puck"),resources("puck"),now_ns=125)
    runtime.register_resident_model(ModelResidency(
        node_id="puck",model_id="rt-jepa-wsm",model_version="0.1",
        checkpoint_sha256="a"*64,engine_ids=frozenset({"npu0"}),
        memory_bytes=100*MiB,state=ModelResidencyState.WARM,
        loaded_at_ns=100,valid_until_ns=9000,runtime_id="executorch",
        state_schema_id="rt-jepa.hidden-state.v1",
    ),now_ns=130)

    runtime.register_compute_buffer(ComputeBufferDescriptor(
        buffer_id="buffer:gaze:1",producer_node_id="puck",owner_domain="owner-1",
        schema_id="gaze.features.v1",format_id="float-vector",element_type="float32",
        shape=(2,),element_size_bytes=4,size_bytes=8,
        data_class=BufferDataClass.DERIVED_FEATURE,privacy_class=PrivacyClass.BIOMETRIC,
        memory_domain=MemoryDomain.SECURE,memory_pool_id="secure",secure=True,
        created_at_ns=131,valid_until_ns=8000,event_time_ns=130,
        timestamp_uncertainty_ns=1,purpose_ref="purpose:spatial-fusion",
        permission_ref="permission:gaze-features",provenance_ref="ois:gaze:1",
        calibration_ref="cal:visor:1",content_sha256="f"*64,
        storage_handle_ref="opaque:gaze-buffer:1",
    ),now_ns=132)
    buffer_plan=runtime.plan_compute_buffer_transfer(BufferAccessRequest(
        request_id="buffer-request:1",buffer_id="buffer:gaze:1",
        destination_node_id="puck",access_mode=BufferAccessMode.READ,
        expected_schema_id="gaze.features.v1",
        maximum_privacy_class=PrivacyClass.BIOMETRIC,
        required_memory_domain=MemoryDomain.SECURE,
        required_capability="rt-jepa.inference",require_secure_memory=True,
    ),now_ns=133)
    assert buffer_plan.mode is BufferTransferMode.LOCAL_ZERO_COPY
    work=ComputeWorkload(
        workload_id="live-wsm-1",kernel_id="rt-jepa.step",source_node_id="puck",
        owner_domain="owner-1",required_capabilities=frozenset({"rt-jepa.inference"}),
        privacy_class=PrivacyClass.BIOMETRIC,locality=LocalityPolicy.SAME_DEVICE,
        input_bytes=1024,output_bytes=1024,created_at_ns=130,deadline_ns=9000,
        memory_required_bytes=100*MiB,require_measured_profile=True,
    )
    stage=ComputeStageContract(
        stage_id="stage-live-wsm",workload=work,required_engine=AcceleratorKind.NPU,
        precision="fp16",runtime_id="executorch",required_model_id="rt-jepa-wsm",
        required_model_version="0.1",required_model_sha256="a"*64,
        require_warm_model=True,require_secure_memory=True,
        required_memory_domain=MemoryDomain.SECURE,stateful=True,
        state_schema_id="rt-jepa.hidden-state.v1",
    )
    plan=runtime.plan_compute_stage(stage,now_ns=140)
    assert plan.decision.placement.selected_node_id=="puck"
    reservation=runtime.reserve_compute_stage(
        "stage-live-wsm",reservation_id="reservation-live-wsm",
        now_ns=141,lease_duration_ns=1000,
    )
    assert reservation.node_id=="puck"
    receipt=ProviderExecutionReceipt(
        receipt_id="provider-receipt-1",reservation_id=reservation.reservation_id,
        workload_id=reservation.workload_id,node_id=reservation.node_id,
        execution_id="execution-1",engine_id=reservation.engine_id,
        provider_identity_ref="identity:puck",verifier_ref="trust:provider",
        signature_ref="signature:provider-receipt-1",
        configuration_epoch=reservation.configuration_epoch,
        lease_epoch=reservation.lease_epoch,model_sha256=reservation.model_sha256,
        kind=ProviderReceiptKind.ACCEPTED,event_time_ns=150,
        idempotency_key="workload:live-wsm-1",
    )
    state=runtime.accept_compute_execution_receipt(receipt,now_ns=151)
    assert state.value=="accepted"


def test_os_binds_main_puck_to_visor_over_per_plane_transports_and_tracks_health():
    fabric=SystemFabric()
    coordinator=ComputeFabricCoordinator(
        fabric=fabric,
        profile_verifier=lambda profile,resources:True,
        residency_verifier=lambda residency:True,
        receipt_verifier=lambda receipt:True,
        clock_sync_verifier=lambda evidence:True,
        health_verifier=lambda snapshot:True,
    )
    devices=type("DeviceRegistryStub",(),{"resolve":lambda *args,**kwargs:None})()
    layer=OranthraOSLayer(EventIngress(capacity=32),devices,CommandAuthority(audit_journal=None))
    runtime=ORANTHRAOSRuntime(os_layer=layer,fabric=fabric,compute_fabric=coordinator)
    admit(runtime,"puck")
    admit(runtime,"visor")
    runtime.register_compute_endpoint(compute_profile("puck"),resources("puck"),now_ns=125)
    runtime.register_compute_endpoint(
        compute_profile("visor",ComputeNodeRole.VISOR_EDGE),resources("visor"),now_ns=125,
    )
    transports={
        ConnectivityPlane.CONTROL:PuckTransport.BLE,
        ConnectivityPlane.DATA:PuckTransport.WIFI_DIRECT,
        ConnectivityPlane.EVENT_TIME:PuckTransport.WIFI_DIRECT,
    }
    for plane,transport in transports.items():
        for source,target in (("puck","visor"),("visor","puck")):
            runtime.register_federated_link(LinkDescriptor(
                link_id=f"{source}-{target}-{plane.value}",
                source_node_id=source,target_node_id=target,
                planes=frozenset({plane}),bandwidth_bytes_per_s=100*MiB,
                latency_p95_ns=500_000,energy_uj_per_mib=1.0,
                max_payload_bytes=4*MiB,measured_at_ns=100,
                measurement_ttl_ns=10_000,
                confidentiality_verified=True,integrity_verified=True,
                transport_id=transport.value,
            ),now_ns=130)
    binding=runtime.bind_main_compute_puck(
        "puck-visor-binding","puck","visor",
        plane_transports=transports,
        budget=PuckLinkBudget(
            control_max_p95_ns=2_000_000,data_max_p95_ns=2_000_000,
            event_time_max_p95_ns=2_000_000,
            minimum_data_bandwidth_bytes_per_s=20*MiB,
            maximum_event_time_uncertainty_ns=1000,
            maximum_loss_ppm=1000,healthy_samples_to_recover=2,
        ),
        power_mode=PowerMode.BATTERY,
        clock_sync=PuckClockSyncEvidence(
            endpoint_a="puck",endpoint_b="visor",reference_clock_id="visor-puck-clock",
            offset_ns=15,drift_ppb=10.0,uncertainty_ns=200,
            observed_at_ns=130,valid_until_ns=1000,sample_count=100,
            method_ref="hardware-timestamp-sync:v1",
        ),
        now_ns=140,
    )
    assert binding.plane_transports[ConnectivityPlane.CONTROL] is PuckTransport.BLE
    assert binding.plane_transports[ConnectivityPlane.DATA] is PuckTransport.WIFI_DIRECT

    def health(time_ns,loss=10):
        planes={
            plane:PuckPlaneHealth(
                plane=plane,forward_latency_p95_ns=500_000,
                reverse_latency_p95_ns=600_000,bandwidth_bytes_per_s=50*MiB,
                loss_ppm=loss if plane is ConnectivityPlane.DATA else 10,
                event_time_uncertainty_ns=200 if plane is ConnectivityPlane.EVENT_TIME else 0,
                observed_at_ns=time_ns,valid_for_ns=100,sample_count=100,
            ) for plane in transports
        }
        return PuckLinkHealthSnapshot(
            binding_id=binding.binding_id,observed_at_ns=time_ns,valid_for_ns=100,
            planes=planes,source_measurement_ref=f"hw-health:{time_ns}",
        )

    first=runtime.observe_main_puck_link_health(health(150),now_ns=151)
    assert first.state.value=="recovering"
    ready=runtime.observe_main_puck_link_health(health(160),now_ns=161)
    assert ready.state.value=="ready"
    degraded=runtime.observe_main_puck_link_health(health(170,loss=5000),now_ns=171)
    assert degraded.state.value=="degraded"
    assert runtime.main_puck_connection(binding.binding_id).state.value=="degraded"
