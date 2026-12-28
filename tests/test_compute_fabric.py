from __future__ import annotations
from dataclasses import replace
import pytest

from oranthra.compute_fabric import (
    AcceleratorKind,AcceleratorProfile,ComputeFabricCoordinator,ComputeNodeProfile,
    ComputeNodeRole,ComputeStageContract,ExecutionState,MemoryDomain,MemoryPoolProfile,
    ModelResidency,ModelResidencyState,PowerMode,ProviderExecutionReceipt,
    ProviderReceiptKind,PuckBindingManager,PuckClockSyncEvidence,PuckLinkBudget,
    PuckTransport,PuckConnectionSupervisor,PuckLinkHealthSnapshot,PuckPlaneHealth,
    PuckLinkState,
)
from oranthra.os_layer import PrivacyClass
from oranthra.placement import (
    ComputeWorkload,LocalityPolicy,ProfileEvidence,ProviderResources,RuntimeProfile,
)
from oranthra.system_fabric import (
    ComputeTier,ConnectivityPlane,LinkDescriptor,NodeDescriptor,SystemFabric,
)


MiB=1024*1024


def node(node_id,role_tier=ComputeTier.R0_PERSONAL,privacy=PrivacyClass.BIOMETRIC):
    return NodeDescriptor(
        node_id=node_id,owner_domain="owner-1",tier=role_tier,
        capabilities=frozenset({"rt-jepa.inference","spatial.sensor.ingest","spatial.present"}),
        max_payload_bytes=4*MiB,max_processing_privacy=privacy,
        identity_verified=True,identity_valid_until_ns=20_000,
        heartbeat_at_ns=100,heartbeat_ttl_ns=10_000,
        protocols=frozenset({"oranthra.control.v1"}),
    )


def make_profile(node_id,role,*,free=300*MiB,transports=()):
    engine=AcceleratorProfile(
        engine_id=node_id+":npu0",kind=AcceleratorKind.NPU,
        vendor="test-vendor",architecture="test-npu-v1",
        supported_kernel_ids=frozenset({"rt-jepa.step"}),
        supported_capabilities=frozenset({"rt-jepa.inference"}),
        supported_precisions=frozenset({"fp16","int8"}),
        supported_runtimes=frozenset({"executorch"}),
        max_concurrent_contexts=1,max_tensor_bytes=4*MiB,profile_epoch=1,
    )
    pool=MemoryPoolProfile(
        pool_id=node_id+":secure-unified",domain=MemoryDomain.SECURE,
        capacity_bytes=512*MiB,free_bytes=free,
        privacy_ceiling=PrivacyClass.BIOMETRIC,secure=True,
        zero_copy_local=True,dma_buf_import=True,
        observed_at_ns=100,valid_for_ns=10_000,
    )
    return ComputeNodeProfile(
        node_id=node_id,role=role,profile_id="profile:"+node_id,
        configuration_epoch=1,accelerators=(engine,),memory_pools=(pool,),
        runtime_ids=frozenset({"executorch"}),power_mode=PowerMode.BATTERY,
        local_sensor_ingress=frozenset({"gaze","imu","neural"}),
        local_fallback_capabilities=frozenset({"gaze.select","gesture.confirm"}),
        secure_boot_verified=True,secure_execution_available=True,
        power_headroom_mw=15_000,thermal_headroom_millic=20_000,
        profiled_at_ns=100,valid_for_ns=10_000,
        supported_puck_transports=frozenset(transports),
    )


def resources(node_id,*,free=300*MiB):
    kernel=RuntimeProfile(
        kernel_id="rt-jepa.step",p50_runtime_ns=1_000_000,
        p95_runtime_ns=2_000_000,energy_uj=100,
        memory_required_bytes=100*MiB,average_power_mw=1000,
        thermal_rise_millic=500,evidence=ProfileEvidence.MEASURED,
        profiled_at_ns=100,valid_for_ns=10_000,
    )
    return ProviderResources(
        node_id=node_id,free_memory_bytes=free,power_headroom_mw=15_000,
        thermal_headroom_millic=20_000,active_jobs=0,max_concurrent_jobs=2,
        queue_delay_p95_ns=100_000,observed_at_ns=100,valid_for_ns=10_000,
        kernel_profiles={"rt-jepa.step":kernel},
    )


def workload(workload_id="work-1"):
    return ComputeWorkload(
        workload_id=workload_id,kernel_id="rt-jepa.step",source_node_id="puck",
        owner_domain="owner-1",required_capabilities=frozenset({"rt-jepa.inference"}),
        privacy_class=PrivacyClass.BIOMETRIC,locality=LocalityPolicy.SAME_DEVICE,
        input_bytes=1024,output_bytes=1024,created_at_ns=110,
        deadline_ns=10_000,memory_required_bytes=100*MiB,
        hard_deadline=True,require_measured_profile=True,
    )


def stage(stage_id="stage-1",sha="a"*64,work=None):
    return ComputeStageContract(
        stage_id=stage_id,workload=work or workload(),
        required_engine=AcceleratorKind.NPU,precision="fp16",
        runtime_id="executorch",required_model_id="rt-jepa-wsm",
        required_model_version="0.1",required_model_sha256=sha,
        require_warm_model=True,require_secure_memory=True,
        required_memory_domain=MemoryDomain.SECURE,
        stateful=True,state_schema_id="rt-jepa.hidden-state.v1",
        input_buffer_refs=("buffer:features",),
    )


def coordinator(*,free=300*MiB):
    fabric=SystemFabric()
    fabric.register_node(node("puck"))
    compute=ComputeFabricCoordinator(fabric=fabric,profile_verifier=lambda profile,resources:True,residency_verifier=lambda residency:True,receipt_verifier=lambda receipt:True,clock_sync_verifier=lambda evidence:True,health_verifier=lambda snapshot:True)
    profile=make_profile("puck",ComputeNodeRole.MAIN_COMPUTE_PUCK,free=free)
    compute.register_endpoint(profile,resources("puck",free=free))
    compute.register_model_residency(ModelResidency(
        node_id="puck",model_id="rt-jepa-wsm",model_version="0.1",
        checkpoint_sha256="a"*64,engine_ids=frozenset({"puck:npu0"}),
        memory_bytes=100*MiB,privacy_class=PrivacyClass.BIOMETRIC,
        state=ModelResidencyState.WARM,
        loaded_at_ns=100,valid_until_ns=9_000,runtime_id="executorch",
        state_schema_id="rt-jepa.hidden-state.v1",
    ))
    return fabric,compute


def receipt(reservation,kind,*,receipt_id,execution="exec-1",time_ns=120,
            outputs=(),result_sha=None):
    return ProviderExecutionReceipt(
        receipt_id=receipt_id,reservation_id=reservation.reservation_id,
        workload_id=reservation.workload_id,node_id=reservation.node_id,
        execution_id=execution,engine_id=reservation.engine_id,
        provider_identity_ref="identity:puck",verifier_ref="trust:provider",
        signature_ref="signature:"+receipt_id,
        configuration_epoch=reservation.configuration_epoch,
        lease_epoch=reservation.lease_epoch,model_sha256=reservation.model_sha256,
        kind=kind,event_time_ns=time_ns,output_buffer_refs=tuple(outputs),
        result_sha256=result_sha,failure_code="device_error" if kind is ProviderReceiptKind.FAILED else None,
        idempotency_key="workload:"+reservation.workload_id,
    )


def test_compute_stage_requires_exact_engine_model_memory_and_runtime():
    _,compute=coordinator()
    plan=compute.plan_stage(stage(),now_ns=120)
    assert plan.decision.placement.status.value=="proposed_measured"
    assert plan.decision.placement.selected_node_id=="puck"
    assert plan.decision.selected_engine_id=="puck:npu0"
    assert plan.decision.selected_memory_pool_id=="puck:secure-unified"
    assert plan.decision.model_residency.state is ModelResidencyState.WARM


def test_compute_stage_does_not_run_on_wrong_model_checkpoint():
    _,compute=coordinator()
    plan=compute.plan_stage(stage(sha="b"*64),now_ns=120)
    assert plan.decision.placement.selected_node_id is None
    assert "exact required model checkpoint is not resident" in plan.decision.reason


def test_execution_reservation_requires_provider_receipts_and_releases_on_success():
    _,compute=coordinator()
    compute.plan_stage(stage(),now_ns=120)
    reservation=compute.reserve("stage-1",reservation_id="reserve-1",now_ns=121,lease_duration_ns=1000)
    assert reservation.state is ExecutionState.RESERVED
    accepted=compute.accept_provider_receipt(receipt(
        reservation,ProviderReceiptKind.ACCEPTED,receipt_id="receipt-1",time_ns=130,
    ),now_ns=131)
    assert accepted is ExecutionState.ACCEPTED
    running=compute.accept_provider_receipt(receipt(
        reservation,ProviderReceiptKind.STARTED,receipt_id="receipt-2",time_ns=140,
    ),now_ns=141)
    assert running is ExecutionState.RUNNING
    completed=compute.accept_provider_receipt(receipt(
        reservation,ProviderReceiptKind.SUCCEEDED,receipt_id="receipt-3",time_ns=150,
        outputs=("buffer:result",),result_sha="c"*64,
    ),now_ns=151)
    assert completed is ExecutionState.SUCCEEDED
    assert compute.reservation("reserve-1").state is ExecutionState.SUCCEEDED
    assert compute.accept_provider_receipt(receipt(
        reservation,ProviderReceiptKind.SUCCEEDED,receipt_id="receipt-3",time_ns=150,
        outputs=("buffer:result",),result_sha="c"*64,
    ),now_ns=152) is ExecutionState.SUCCEEDED


def test_unknown_execution_is_not_released_or_assumed_failed():
    _,compute=coordinator(free=300*MiB)
    compute.plan_stage(stage("stage-1"),now_ns=120)
    reservation=compute.reserve("stage-1",reservation_id="reserve-1",now_ns=121,lease_duration_ns=1000)
    state=compute.accept_provider_receipt(receipt(
        reservation,ProviderReceiptKind.UNKNOWN,receipt_id="receipt-unknown",time_ns=130,
    ),now_ns=131)
    assert state is ExecutionState.UNKNOWN
    second=compute.plan_stage(stage("stage-2",work=workload("work-2")),now_ns=140)
    assert second.decision.placement.selected_node_id is None


def test_cancel_is_a_request_until_provider_confirms_cancellation():
    _,compute=coordinator()
    compute.plan_stage(stage(),now_ns=120)
    reservation=compute.reserve("stage-1",reservation_id="reserve-1",now_ns=121,lease_duration_ns=1000)
    compute.accept_provider_receipt(receipt(
        reservation,ProviderReceiptKind.ACCEPTED,receipt_id="accepted",time_ns=130,
    ),now_ns=131)
    requested=compute.request_cancel("reserve-1")
    assert requested.state is ExecutionState.CANCEL_REQUESTED
    confirmed=compute.accept_provider_receipt(receipt(
        reservation,ProviderReceiptKind.CANCELLED,receipt_id="cancelled",time_ns=140,
    ),now_ns=141)
    assert confirmed is ExecutionState.CANCELLED


def test_unverified_or_stale_provider_receipt_is_rejected():
    fabric,compute=coordinator()
    compute.receipt_verifier=lambda receipt:False
    compute.plan_stage(stage(),now_ns=120)
    reservation=compute.reserve("stage-1",reservation_id="reserve-1",now_ns=121,lease_duration_ns=1000)
    with pytest.raises(PermissionError,match="verification failed"):
        compute.accept_provider_receipt(receipt(
            reservation,ProviderReceiptKind.ACCEPTED,receipt_id="bad",time_ns=130,
        ),now_ns=131)


def test_puck_binding_requires_bidirectional_control_data_event_time_and_measured_clock():
    fabric=SystemFabric()
    fabric.register_node(node("puck"))
    fabric.register_node(node("visor"))
    for plane in (ConnectivityPlane.CONTROL,ConnectivityPlane.DATA,ConnectivityPlane.EVENT_TIME):
        for source,target in (("puck","visor"),("visor","puck")):
            fabric.register_link(LinkDescriptor(
                link_id=f"{source}-{target}-{plane.value}",
                source_node_id=source,target_node_id=target,
                planes=frozenset({plane}),bandwidth_bytes_per_s=100*MiB,
                latency_p95_ns=500_000,energy_uj_per_mib=1.0,
                max_payload_bytes=4*MiB,measured_at_ns=100,
                measurement_ttl_ns=10_000,
                confidentiality_verified=True,integrity_verified=True,
                transport_id=PuckTransport.WIFI_DIRECT.value,
            ))
    puck_profile=make_profile("puck",ComputeNodeRole.MAIN_COMPUTE_PUCK,
                              transports=(PuckTransport.WIFI_DIRECT,))
    visor_profile=make_profile("visor",ComputeNodeRole.VISOR_EDGE,
                               transports=(PuckTransport.WIFI_DIRECT,))
    manager=PuckBindingManager(fabric,{"puck":puck_profile,"visor":visor_profile},clock_sync_verifier=lambda evidence:True)
    binding=manager.bind(
        "binding-1","puck","visor",
        plane_transports={
            ConnectivityPlane.CONTROL:PuckTransport.WIFI_DIRECT,
            ConnectivityPlane.DATA:PuckTransport.WIFI_DIRECT,
            ConnectivityPlane.EVENT_TIME:PuckTransport.WIFI_DIRECT,
        },
        budget=PuckLinkBudget(
            control_max_p95_ns=2_000_000,data_max_p95_ns=2_000_000,
            event_time_max_p95_ns=2_000_000,
            minimum_data_bandwidth_bytes_per_s=20*MiB,
            require_direct_data_link=True,maximum_event_time_uncertainty_ns=1000,
        ),
        power_mode=PowerMode.BATTERY,
        clock_sync=PuckClockSyncEvidence(
            endpoint_a="puck",endpoint_b="visor",reference_clock_id="puck-clock",
            offset_ns=1200,drift_ppb=10,uncertainty_ns=300,
            observed_at_ns=110,valid_until_ns=900,sample_count=100,
            method_ref="clock-sync:hardware-timestamps",
        ),
        now_ns=120,
    )
    assert set(binding.routes)=={
        ConnectivityPlane.CONTROL,ConnectivityPlane.DATA,ConnectivityPlane.EVENT_TIME,
    }
    assert binding.routes[ConnectivityPlane.DATA].first_to_second.link_path==("puck-visor-data",)
    assert binding.routes[ConnectivityPlane.DATA].second_to_first.link_path==("visor-puck-data",)
    assert binding.event_time_uncertainty_ns==301


def test_puck_binding_rejects_one_way_only_sensor_path():
    fabric=SystemFabric()
    fabric.register_node(node("puck")); fabric.register_node(node("visor"))
    for plane in (ConnectivityPlane.CONTROL,ConnectivityPlane.DATA,ConnectivityPlane.EVENT_TIME):
        fabric.register_link(LinkDescriptor(
            link_id="puck-visor-"+plane.value,source_node_id="puck",target_node_id="visor",
            planes=frozenset({plane}),bandwidth_bytes_per_s=100*MiB,
            latency_p95_ns=500_000,energy_uj_per_mib=1.0,max_payload_bytes=4*MiB,
            measured_at_ns=100,measurement_ttl_ns=10_000,
            confidentiality_verified=True,integrity_verified=True,
        ))
    profiles={
        "puck":make_profile("puck",ComputeNodeRole.MAIN_COMPUTE_PUCK,transports=(PuckTransport.WIFI_DIRECT,)),
        "visor":make_profile("visor",ComputeNodeRole.VISOR_EDGE,transports=(PuckTransport.WIFI_DIRECT,)),
    }
    manager=PuckBindingManager(fabric,profiles,clock_sync_verifier=lambda evidence:True)
    with pytest.raises(RuntimeError,match="peripheral-to-puck"):
        manager.bind(
            "binding-1","puck","visor",
            plane_transports={
                ConnectivityPlane.CONTROL:PuckTransport.WIFI_DIRECT,
                ConnectivityPlane.DATA:PuckTransport.WIFI_DIRECT,
                ConnectivityPlane.EVENT_TIME:PuckTransport.WIFI_DIRECT,
            },
            budget=PuckLinkBudget(2_000_000,2_000_000,2_000_000,20*MiB),
            power_mode=PowerMode.BATTERY,
            clock_sync=PuckClockSyncEvidence("puck","visor","clock",0,0.0,100,110,900,10,"sync:test"),
            now_ns=120,
        )


def _make_puck_binding():
    fabric=SystemFabric()
    fabric.register_node(node("puck"))
    fabric.register_node(node("visor"))
    for plane in (ConnectivityPlane.CONTROL,ConnectivityPlane.DATA,ConnectivityPlane.EVENT_TIME):
        for source,target in (("puck","visor"),("visor","puck")):
            fabric.register_link(LinkDescriptor(
                link_id=f"{source}-{target}-{plane.value}",
                source_node_id=source,target_node_id=target,
                planes=frozenset({plane}),bandwidth_bytes_per_s=100*MiB,
                latency_p95_ns=500_000,energy_uj_per_mib=1.0,
                max_payload_bytes=4*MiB,measured_at_ns=100,
                measurement_ttl_ns=10_000,
                confidentiality_verified=True,integrity_verified=True,
                transport_id=PuckTransport.WIFI_DIRECT.value,
            ))
    profiles={
        "puck":make_profile("puck",ComputeNodeRole.MAIN_COMPUTE_PUCK,
                            transports=(PuckTransport.WIFI_DIRECT,)),
        "visor":make_profile("visor",ComputeNodeRole.VISOR_EDGE,
                             transports=(PuckTransport.WIFI_DIRECT,)),
    }
    budget=PuckLinkBudget(
        control_max_p95_ns=2_000_000,data_max_p95_ns=2_000_000,
        event_time_max_p95_ns=2_000_000,
        minimum_data_bandwidth_bytes_per_s=20*MiB,
        maximum_event_time_uncertainty_ns=1000,
        maximum_loss_ppm=1000,healthy_samples_to_recover=2,
    )
    binding=PuckBindingManager(fabric,profiles,clock_sync_verifier=lambda evidence:True).bind(
        "binding-health","puck","visor",
        plane_transports={
            ConnectivityPlane.CONTROL:PuckTransport.WIFI_DIRECT,
            ConnectivityPlane.DATA:PuckTransport.WIFI_DIRECT,
            ConnectivityPlane.EVENT_TIME:PuckTransport.WIFI_DIRECT,
        },
        budget=budget,power_mode=PowerMode.BATTERY,
        clock_sync=PuckClockSyncEvidence(
            endpoint_a="puck",endpoint_b="visor",reference_clock_id="clock",
            offset_ns=1,drift_ppb=1.0,uncertainty_ns=100,
            observed_at_ns=110,valid_until_ns=900,sample_count=100,
            method_ref="clock-sync:hw",
        ),
        now_ns=120,
    )
    return binding,budget


def _health(binding_id, observed_at, *, data_loss=10):
    planes={
        plane:PuckPlaneHealth(
            plane=plane,forward_latency_p95_ns=500_000,
            reverse_latency_p95_ns=600_000,
            bandwidth_bytes_per_s=50*MiB,
            loss_ppm=data_loss if plane is ConnectivityPlane.DATA else 10,
            event_time_uncertainty_ns=200 if plane is ConnectivityPlane.EVENT_TIME else 0,
            observed_at_ns=observed_at,valid_for_ns=100,
            sample_count=100,
        )
        for plane in (ConnectivityPlane.CONTROL,ConnectivityPlane.DATA,ConnectivityPlane.EVENT_TIME)
    }
    return PuckLinkHealthSnapshot(
        binding_id=binding_id,observed_at_ns=observed_at,
        valid_for_ns=100,planes=planes,source_measurement_ref=f"health:{observed_at}",
    )


def test_puck_link_health_degrades_immediately_and_recovers_with_hysteresis():
    binding,budget=_make_puck_binding()
    supervisor=PuckConnectionSupervisor(health_verifier=lambda snapshot:True)
    assert supervisor.register(binding,budget,now_ns=150).state is PuckLinkState.BOUND
    assert supervisor.observe(_health(binding.binding_id,200),now_ns=201).state is PuckLinkState.RECOVERING
    assert supervisor.observe(_health(binding.binding_id,220),now_ns=221).state is PuckLinkState.READY
    degraded=supervisor.observe(_health(binding.binding_id,230,data_loss=5000),now_ns=231)
    assert degraded.state is PuckLinkState.DEGRADED
    assert degraded.healthy_consecutive_samples==0
    assert supervisor.observe(_health(binding.binding_id,240),now_ns=241).state is PuckLinkState.RECOVERING
    assert supervisor.observe(_health(binding.binding_id,250),now_ns=251).state is PuckLinkState.READY


def test_puck_health_rejects_stale_and_non_monotonic_measurements():
    binding,budget=_make_puck_binding()
    supervisor=PuckConnectionSupervisor(health_verifier=lambda snapshot:True)
    supervisor.register(binding,budget,now_ns=150)
    supervisor.observe(_health(binding.binding_id,200),now_ns=201)
    with pytest.raises(ValueError,match="measurement time must advance"):
        supervisor.observe(_health(binding.binding_id,200),now_ns=202)
    with pytest.raises(ValueError,match="expired"):
        supervisor.observe(_health(binding.binding_id,250),now_ns=400)


def test_reservation_lease_epoch_is_distinct_and_monotonic():
    _,compute=coordinator()
    compute.plan_stage(stage("stage-1"),now_ns=120)
    first=compute.reserve("stage-1",reservation_id="r-1",now_ns=121,lease_duration_ns=1000)
    failed=receipt(first,ProviderReceiptKind.FAILED,receipt_id="failed-r1",time_ns=130)
    assert compute.accept_provider_receipt(failed,now_ns=131) is ExecutionState.FAILED
    compute.plan_stage(stage("stage-2",work=workload("work-2")),now_ns=140)
    second=compute.reserve("stage-2",reservation_id="r-2",now_ns=141,lease_duration_ns=1000)
    assert second.configuration_epoch==first.configuration_epoch
    assert second.lease_epoch==first.lease_epoch+1


def test_dynamic_telemetry_refresh_does_not_require_hardware_reconfiguration():
    _,compute=coordinator()
    prior=compute.endpoint_profiles()["puck"]
    pool=replace(prior.memory_pools[0],free_bytes=250*MiB,observed_at_ns=130)
    refreshed=replace(
        prior,memory_pools=(pool,),power_headroom_mw=12_000,
        thermal_headroom_millic=15_000,profiled_at_ns=130,
    )
    compute.update_endpoint(refreshed,resources("puck"),now_ns=135)
    assert compute.endpoint_profiles()["puck"].profiled_at_ns==130


def test_static_hardware_change_requires_new_configuration_epoch():
    _,compute=coordinator()
    prior=compute.endpoint_profiles()["puck"]
    engine=replace(prior.accelerators[0],architecture="changed-npu")
    changed=replace(prior,accelerators=(engine,),profiled_at_ns=130)
    with pytest.raises(ValueError,match="configuration epoch"):
        compute.update_endpoint(changed,resources("puck"),now_ns=135)


def test_hardware_epoch_cannot_change_while_execution_is_unresolved():
    _,compute=coordinator()
    compute.plan_stage(stage("stage-1"),now_ns=120)
    compute.reserve("stage-1",reservation_id="r-1",now_ns=121,lease_duration_ns=1000)
    prior=compute.endpoint_profiles()["puck"]
    changed=replace(prior,configuration_epoch=2,profiled_at_ns=130)
    with pytest.raises(RuntimeError,match="executions remain unresolved"):
        compute.update_endpoint(changed,resources("puck"),now_ns=135)
    assert compute.reservation("r-1").state is ExecutionState.RESERVED
