from __future__ import annotations
import pytest
from oranthra.coupling import TaskCapsule
from oranthra.handoff import (
    HandoffCoordinator,HandoffPhase,HandoffReadiness,SessionCommitProof,
    SessionContinuitySnapshot,SessionLease,SurfaceContinuity,SurfaceStrategy,
)


def capsule():
    return TaskCapsule(
        task_id="task-1",schema_version="task-capsule.v1",goal="Continue spatial work",
        success_criteria=("workspace restored",),progress=0.4,
        evidence_ids=("evidence:1",),dependencies=(),required_capabilities=("spatial.present",),
        permission_refs=("permission:workspace",),last_verified_result_ref=None,
        state_version=4,updated_at_ns=100,
    )


def snapshot():
    return SessionContinuitySnapshot(
        session_id="session-1",source_node_id="visor",source_epoch=1,
        created_at_ns=110,expires_at_ns=1000,task_capsules=(capsule(),),
        surfaces=(SurfaceContinuity(
            surface_id="surface:editor",task_id="task-1",layout_ref="layout:1",
            content_checkpoint_ref="checkpoint:editor",world_anchor_ref="anchor:1",
            source_world_frame_ref="world:visor",presentation_mode="spatial",
            z_order=1,focused=True,visible=True,
        ),),
        scene_checkpoint_ref="scene:1",interaction_context_refs=("context:1",),
        attention_target_ref="target:editor",attention_target_expires_at_ns=500,
        permission_refs=("permission:workspace",),
        checkpoint_refs=("checkpoint:editor","model:baseline"),
    )


def setup():
    coordinator=HandoffCoordinator(proof_verifier=lambda p:True,crossfade_duration_ms=160)
    coordinator.register_session(SessionLease("session-1","visor",1,"lease:visor:1",900))
    return coordinator


def ready(txn,*,relocated=False,reflow=True):
    return HandoffReadiness(
        handoff_id=txn.handoff_id,destination_node_id="phone",
        snapshot_digest=txn.snapshot.snapshot_digest,
        accepted_task_schema_versions=frozenset({"task-capsule.v1"}),
        supported_presentation_modes=frozenset({"spatial","2d"}),
        destination_world_frame_ref="world:phone",anchor_relocalized=relocated,
        supports_2d_reflow=reflow,
        checkpoint_refs_available=frozenset({"checkpoint:editor","model:baseline"}),
        resource_lease_ref="resource:phone",ready_until_ns=800,
    )


def proof():
    return SessionCommitProof(
        session_id="session-1",source_node_id="visor",destination_node_id="phone",
        previous_epoch=1,new_epoch=2,handoff_id="handoff-1",authority_ref="authority:commit",
        source_release_receipt_ref="receipt:source-release",
        destination_acquire_receipt_ref="receipt:destination-acquire",
        committed_at_ns=200,new_lease_ref="lease:phone:2",new_lease_valid_until_ns=900,
    )


def test_handoff_preserves_tasks_focus_and_reflows_when_world_frame_differs():
    c=setup()
    txn=c.prepare("handoff-1",snapshot(),"phone",expected_epoch=1,now_ns=120)
    assert txn.phase is HandoffPhase.PREPARED
    assert c.lease("session-1").owner_node_id=="visor"
    txn=c.mark_destination_ready("handoff-1",ready(txn),now_ns=150)
    surface=txn.transition_plan.surfaces[0]
    assert surface.strategy is SurfaceStrategy.FLAT_REFLOW
    assert surface.preserve_focus is True
    assert txn.transition_plan.crossfade_duration_ms==160
    assert txn.transition_plan.input_epoch_after==2


def test_commit_switches_single_owner_and_increments_fencing_epoch():
    c=setup()
    txn=c.prepare("handoff-1",snapshot(),"phone",expected_epoch=1,now_ns=120)
    c.mark_destination_ready("handoff-1",ready(txn,relocated=True),now_ns=150)
    c.mark_commit_pending("handoff-1",now_ns=160)
    lease=c.commit("handoff-1",proof())
    assert lease.owner_node_id=="phone"
    assert lease.epoch==2
    assert c.transaction("handoff-1").phase is HandoffPhase.RECONCILING


def test_unknown_side_effects_remain_reconciling_not_completed():
    c=setup()
    txn=c.prepare("handoff-1",snapshot(),"phone",expected_epoch=1,now_ns=120)
    c.mark_destination_ready("handoff-1",ready(txn),now_ns=150)
    c.mark_commit_pending("handoff-1",now_ns=160)
    c.commit("handoff-1",proof())
    pending=c.reconcile(
        "handoff-1",verified_outcome_refs=(),
        unresolved_operation_refs=("provider-operation:unknown",),now_ns=210,
    )
    assert pending.phase is HandoffPhase.RECONCILING
    done=c.reconcile(
        "handoff-1",verified_outcome_refs=("receipt:verified",),
        unresolved_operation_refs=(),now_ns=220,
    )
    assert done.phase is HandoffPhase.COMPLETED


def test_abort_before_commit_leaves_source_as_owner():
    c=setup()
    c.prepare("handoff-1",snapshot(),"phone",expected_epoch=1,now_ns=120)
    c.abort("handoff-1",reason="destination lost connectivity")
    assert c.lease("session-1").owner_node_id=="visor"
    assert c.lease("session-1").epoch==1


def test_old_epoch_or_unverified_commit_proof_is_rejected():
    c=HandoffCoordinator(proof_verifier=lambda p:False)
    c.register_session(SessionLease("session-1","visor",1,"lease:1",900))
    txn=c.prepare("handoff-1",snapshot(),"phone",expected_epoch=1,now_ns=120)
    c.mark_destination_ready("handoff-1",ready(txn,relocated=True),now_ns=150)
    c.mark_commit_pending("handoff-1",now_ns=160)
    with pytest.raises(PermissionError,match="rejected"):
        c.commit("handoff-1",proof())
    assert c.lease("session-1").owner_node_id=="visor"


def test_wrong_expected_epoch_cannot_prepare_second_owner():
    c=setup()
    with pytest.raises(RuntimeError,match="fenced"):
        c.prepare("handoff-2",snapshot(),"desktop",expected_epoch=2,now_ns=120)
