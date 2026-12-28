from __future__ import annotations
import pytest

from oranthra.coupling import TaskCapsule
from oranthra.interaction_activation import (
    ActivationChannel,ActivationEvidence,ActivationStatus,ConsequenceTier,
    InteractionCandidate,TargetEvidence,
)
from oranthra.os_layer import (
    CommandAuthority,EventIngress,OranthraOSLayer,PrivacyClass,
)
from oranthra.os_runtime import ORANTHRAOSRuntime
from oranthra.system_fabric import (
    ComputeTier,ConnectivityPlane,LinkDescriptor,NodeDescriptor,
)
from oranthra.interlink import (
    CapabilityNegotiator,CapabilityOffer,DiscoveryMechanism,PeerAdvertisement,
    PeerAttestation,PeerRole,PlaneRequirement,
)
from oranthra.handoff import (
    HandoffCoordinator,HandoffReadiness,SessionCommitProof,SessionContinuitySnapshot,
    SessionLease,SurfaceContinuity,
)


def make_runtime(*,handoff=None):
    devices=type("DeviceRegistryStub",(),{"resolve":lambda *args,**kwargs:None})()
    layer=OranthraOSLayer(EventIngress(capacity=32),devices,CommandAuthority(audit_journal=None))
    return ORANTHRAOSRuntime(os_layer=layer,handoff_coordinator=handoff)


def node(node_id,tier):
    return NodeDescriptor(
        node_id=node_id,owner_domain="owner-a",tier=tier,
        capabilities=frozenset({"spatial.present","task.handoff"}),
        max_payload_bytes=2_000_000,max_processing_privacy=PrivacyClass.BIOMETRIC,
        identity_verified=True,identity_valid_until_ns=10000,
        heartbeat_at_ns=100,heartbeat_ttl_ns=1000,
        protocols=frozenset({"oranthra.control.v1"}),
    )


def advertisement(node_id):
    return PeerAdvertisement(
        advertisement_id="adv:"+node_id,node_id=node_id,display_label=node_id,
        roles=frozenset({PeerRole.VISOR,PeerRole.PHONE}),
        mechanism=DiscoveryMechanism.MDNS,discovered_at_ns=100,expires_at_ns=5000,
        transport_hints=frozenset({"wifi","ble"}),
    )


def capability_offer(plane):
    return CapabilityOffer(
        capability_id="task.handoff",schema_id="task.handoff.v1",
        major_version=1,minimum_minor_version=0,maximum_minor_version=2,
        planes=frozenset({plane}),max_privacy_class=PrivacyClass.BIOMETRIC,
        max_payload_bytes=100000,max_rate_hz=60.0,
        supports_cancel=True,supports_resume=True,supports_deduplication=True,
    )


def admit(runtime,node_desc):
    runtime.discover_federated_peer(advertisement(node_desc.node_id),now_ns=110)
    local=capability_offer(ConnectivityPlane.CONTROL)
    remote=capability_offer(ConnectivityPlane.CONTROL)
    negotiation=CapabilityNegotiator.negotiate((local,),(remote,))
    attestation=PeerAttestation(
        node_id=node_desc.node_id,owner_domain="owner-a",
        verifier_ref="trust:"+node_desc.node_id,identity_ref="key:"+node_desc.node_id,
        verified=True,valid_until_ns=9000,
        permitted_capabilities=frozenset({"task.handoff"}),
    )
    decision=runtime.admit_federated_peer(node_desc,attestation,negotiation,now_ns=120)
    assert decision.status.value=="admitted"


def make_task():
    return TaskCapsule(
        task_id="task-1",schema_version="task-capsule.v1",goal="Continue spatial task",
        success_criteria=("editor restored",),progress=0.5,evidence_ids=("ev:1",),
        dependencies=(),required_capabilities=("spatial.present",),
        permission_refs=("permission:1",),last_verified_result_ref=None,
        state_version=2,updated_at_ns=100,
    )


def test_os_peer_admission_and_interlink_bundle_use_multiple_planes():
    runtime=make_runtime()
    visor=node("visor",ComputeTier.R0_PERSONAL)
    phone=node("phone",ComputeTier.R1_PORTABLE)
    admit(runtime,visor); admit(runtime,phone)
    for plane in (ConnectivityPlane.CONTROL,ConnectivityPlane.DATA,ConnectivityPlane.EVENT_TIME):
        runtime.register_federated_link(LinkDescriptor(
            link_id="v-p-"+plane.value,source_node_id="visor",target_node_id="phone",
            planes=frozenset({plane}),bandwidth_bytes_per_s=20_000_000,
            latency_p95_ns=1_000_000,energy_uj_per_mib=1.0,max_payload_bytes=2_000_000,
            measured_at_ns=120,measurement_ttl_ns=1000,
            confidentiality_verified=True,integrity_verified=True,
        ),now_ns=130)
    result=runtime.plan_interlink_bundle(
        "visor","phone",(
            PlaneRequirement(ConnectivityPlane.CONTROL,256),
            PlaneRequirement(ConnectivityPlane.DATA,500_000),
            PlaneRequirement(ConnectivityPlane.EVENT_TIME,256),
        ),now_ns=140,
    )
    assert result.status.value=="ready"
    assert set(result.bundle.routes)=={
        ConnectivityPlane.CONTROL,ConnectivityPlane.DATA,ConnectivityPlane.EVENT_TIME,
    }


def test_os_rejects_link_registration_before_both_peers_are_admitted():
    runtime=make_runtime()
    visor=node("visor",ComputeTier.R0_PERSONAL)
    phone=node("phone",ComputeTier.R1_PORTABLE)
    admit(runtime,visor)
    link=LinkDescriptor(
        link_id="v-p",source_node_id="visor",target_node_id="phone",
        planes=frozenset({ConnectivityPlane.CONTROL}),bandwidth_bytes_per_s=1000,
        latency_p95_ns=100,energy_uj_per_mib=0,max_payload_bytes=1000,
        measured_at_ns=120,measurement_ttl_ns=1000,
        confidentiality_verified=True,integrity_verified=True,
    )
    with pytest.raises(PermissionError,match="both link endpoints"):
        runtime.register_federated_link(link,now_ns=130)


def test_os_activation_gate_separates_gaze_target_and_activation():
    runtime=make_runtime()
    candidate=InteractionCandidate(
        candidate_id="c1",intent_id="i1",principal_id="user-1",
        operation="open.workspace",consequence=ConsequenceTier.LOW,
        created_at_ns=100,expires_at_ns=10000,target_ref="surface:editor",
    )
    target=TargetEvidence(
        target_ref="surface:editor",associated_intent_id="i1",
        event_time_ns=900,timestamp_uncertainty_ns=1,valid_until_ns=9000,
        frame_ref="world",calibration_ref="cal:world",upper_position_error_m=0.01,
        provenance_ref="gaze:target",
    )
    gaze=ActivationEvidence(
        activation_id="gaze-only",intent_id="i1",principal_id="user-1",
        channel=ActivationChannel.GAZE,event_time_ns=910,timestamp_uncertainty_ns=1,
        valid_until_ns=9000,direct_user_input=True,provenance_ref="gaze",
    )
    result=runtime.evaluate_interaction_activation(candidate,(gaze,),now_ns=920,target=target)
    assert result.status is ActivationStatus.NON_ACTIVATING_CHANNEL
    gesture=ActivationEvidence(
        activation_id="gesture-1",intent_id="i1",principal_id="user-1",
        channel=ActivationChannel.GESTURE,event_time_ns=910,timestamp_uncertainty_ns=1,
        valid_until_ns=9000,direct_user_input=True,provenance_ref="gesture",
    )
    assert runtime.evaluate_interaction_activation(candidate,(gesture,),now_ns=920,target=target).status is ActivationStatus.READY_FOR_CFR


def test_os_handoff_requires_admitted_source_and_destination_and_fences_epoch():
    coordinator=HandoffCoordinator(proof_verifier=lambda proof:True)
    runtime=make_runtime(handoff=coordinator)
    visor=node("visor",ComputeTier.R0_PERSONAL); phone=node("phone",ComputeTier.R1_PORTABLE)
    admit(runtime,visor); admit(runtime,phone)
    runtime.register_session_lease(
        SessionLease("session-1","visor",1,"lease:visor:1",900),now_ns=130,
    )
    task=make_task()
    snapshot=SessionContinuitySnapshot(
        session_id="session-1",source_node_id="visor",source_epoch=1,
        created_at_ns=140,expires_at_ns=800,task_capsules=(task,),
        surfaces=(SurfaceContinuity(
            surface_id="surface:editor",task_id="task-1",layout_ref="layout:1",
            content_checkpoint_ref="checkpoint:editor",world_anchor_ref="anchor:1",
            source_world_frame_ref="world:visor",presentation_mode="spatial",
            z_order=1,focused=True,visible=True,
        ),),
        scene_checkpoint_ref="scene:1",interaction_context_refs=("interaction:1",),
        attention_target_ref="surface:editor",attention_target_expires_at_ns=500,
        permission_refs=("permission:1",),checkpoint_refs=("checkpoint:editor","model:baseline"),
    )
    txn=runtime.prepare_session_handoff(
        "handoff-1",snapshot,"phone",expected_epoch=1,now_ns=150,
    )
    readiness=HandoffReadiness(
        handoff_id="handoff-1",destination_node_id="phone",
        snapshot_digest=snapshot.snapshot_digest,
        accepted_task_schema_versions=frozenset({"task-capsule.v1"}),
        supported_presentation_modes=frozenset({"spatial","2d"}),
        destination_world_frame_ref="world:phone",anchor_relocalized=False,
        supports_2d_reflow=True,
        checkpoint_refs_available=frozenset({"checkpoint:editor","model:baseline"}),
        resource_lease_ref="resource:phone",ready_until_ns=700,
    )
    txn=runtime.mark_handoff_destination_ready("handoff-1",readiness,now_ns=180)
    assert txn.transition_plan.surfaces[0].strategy.value=="flat_reflow"
    runtime.mark_handoff_commit_pending("handoff-1",now_ns=190)
    lease=runtime.commit_session_handoff(
        "handoff-1",SessionCommitProof(
            session_id="session-1",source_node_id="visor",destination_node_id="phone",
            previous_epoch=1,new_epoch=2,handoff_id="handoff-1",
            authority_ref="session-authority:commit",
            source_release_receipt_ref="source:release",
            destination_acquire_receipt_ref="phone:acquire",
            committed_at_ns=200,new_lease_ref="lease:phone:2",
            new_lease_valid_until_ns=900,
        ),
    )
    assert lease.owner_node_id=="phone" and lease.epoch==2
    completed=runtime.reconcile_session_handoff(
        "handoff-1",verified_outcome_refs=("receipt:reconciled",),
        unresolved_operation_refs=(),now_ns=210,
    )
    assert completed.phase.value=="completed"
