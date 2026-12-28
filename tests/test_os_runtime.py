from __future__ import annotations

from pathlib import Path

import pytest

from oranthra.coupling import TaskCapsule
from oranthra.interaction_fabric import MultimodalInteractionCoordinator
from oranthra.intent_runtime import AssessmentStatus, EvidenceRole, IntentPolicy
from oranthra.iipe.hypothesis import IIPEIntentBinding, IIPEIntentHypothesisAdapter
from oranthra.iipe.streaming import IIPEEventAssessment
from oranthra.hypothesis_runtime import HypothesisAdmissionStatus
from oranthra.interaction_fabric import (
    AcquisitionQuality, AcquisitionState, EngineFamily, EngineOutput,
    InteractionProfile, QualityMetric,
)
from oranthra.os_layer import (
    CommandAuthority, EventIngress, OranthraOSLayer,
)
from oranthra.os_runtime import ORANTHRAOSRuntime, TaskContinuityStore
from oranthra.runtime import DurableJournal


def make_runtime(tmp_path=None):
    ingress=EventIngress(capacity=8)
    devices=type("NoDeviceRegistry",(),{"resolve":lambda *args,**kwargs:None})()
    # No command route is used in this integration test; the production runtime
    # still receives the real OranthraOSLayer type and authority reference.
    journal=DurableJournal(str(Path(tmp_path)/"runtime.jsonl")) if tmp_path else None
    layer=OranthraOSLayer(ingress,devices,CommandAuthority(audit_journal=None))
    return ORANTHRAOSRuntime(os_layer=layer,journal=journal)


def make_capsule(version=1,progress=0.0,evidence=("ev-1",),verified=None,updated=100):
    return TaskCapsule(
        task_id="task-1",schema_version="task-capsule.v1",goal="Continue spatial workspace",
        success_criteria=("workspace visible","document restored"),progress=progress,
        evidence_ids=tuple(evidence),dependencies=(),required_capabilities=("spatial.present",),
        permission_refs=(),last_verified_result_ref=verified,state_version=version,updated_at_ns=updated,
    )


def make_output(role,family,evidence_id,event_id,*,action=None,target_id=None,frame=None):
    quality=AcquisitionQuality(
        AcquisitionState.VALID,(QualityMetric("valid_fraction",0.99,"ratio"),),
        "profile-1","cal-1",
    )
    return EngineOutput(
        evidence_id=evidence_id,event_id=event_id,candidate_id="c1",source_id=evidence_id,
        family=family,role=role,event_time_ns=1000,timestamp_uncertainty_ns=10,
        valid_for_ns=1_000_000,confidence=0.99,quality=quality,
        provenance_ref="evidence:"+evidence_id,payload_ref="protected:"+evidence_id,
        model_version="test-1",action=action,target_id=target_id,frame_id=frame,
        calibration_epoch="cal-1" if frame else None,
        direct_user_input=(role is EvidenceRole.ACTIVATION),
    )


def interaction_profile():
    return InteractionProfile(
        "direct-spatial",
        IntentPolicy(
            required_roles=frozenset({EvidenceRole.COMMAND,EvidenceRole.TARGET,EvidenceRole.ACTIVATION}),
            max_temporal_skew_ns=100_000,max_evidence_age_ns=500_000,
            min_confidence_by_role={
                EvidenceRole.COMMAND:0.5,EvidenceRole.TARGET:0.5,EvidenceRole.ACTIVATION:0.5,
            },
            min_independent_channels=3,
        ),
        "command-target-activation test profile",
    )


def test_runtime_composes_command_gaze_target_and_gesture_activation(tmp_path):
    runtime=make_runtime(tmp_path)
    runtime.submit_engine_output(make_output(
        EvidenceRole.COMMAND,EngineFamily.NIRA,"c","cmd",action="open_workspace"
    ),now_ns=1010)
    runtime.submit_engine_output(make_output(
        EvidenceRole.TARGET,EngineFamily.OIS,"t","gaze",
        target_id="scene:/World/Desk",frame="world"
    ),now_ns=1010)
    runtime.submit_engine_output(make_output(
        EvidenceRole.ACTIVATION,EngineFamily.GIE,"a","gesture"
    ),now_ns=1010)
    assessment=runtime.assess_interaction("c1",interaction_profile(),now_ns=1010)
    assert assessment.assessment.action=="open_workspace"
    assert assessment.assessment.target_id=="scene:/World/Desk"
    assert assessment.authority_requested is False
    assert Path(tmp_path,"runtime.jsonl").exists()


def test_task_store_uses_compare_and_swap_and_requires_verified_completion():
    store=TaskContinuityStore()
    store.create(make_capsule())
    updated=make_capsule(
        version=2,progress=0.5,evidence=("ev-1","ev-2"),updated=200
    )
    store.update(updated,expected_version=1,evidence_ref="ev-2",event_time_ns=200,event_type="progress")
    assert store.get("task-1").state_version==2
    with pytest.raises(RuntimeError,match="version conflict"):
        store.update(make_capsule(version=3,evidence=("ev-1","ev-3"),updated=300),
                     expected_version=1,evidence_ref="ev-3",event_time_ns=300,event_type="progress")


def test_task_cannot_be_marked_completed_without_verified_result():
    store=TaskContinuityStore()
    store.create(make_capsule())
    with pytest.raises(ValueError,match="independently verified"):
        store.update(
            make_capsule(version=2,progress=1.0,evidence=("ev-1","ev-2"),updated=200),
            expected_version=1,evidence_ref="ev-2",event_time_ns=200,event_type="complete",
        )


def test_handoff_exports_capsule_not_process_memory():
    store=TaskContinuityStore()
    store.create(make_capsule())
    handoff=store.export_handoff("task-1",destination_provider_id="phone",now_ns=500)
    assert handoff.capsule.task_id=="task-1"
    assert handoff.capsule.state_version==1
    assert not hasattr(handoff,"process_memory")


def test_os_runtime_stores_iipe_hypothesis_without_injecting_intent_evidence(tmp_path):
    runtime = make_runtime(tmp_path)
    assessment = IIPEEventAssessment(
        assessment_id="iipe:session-1:1",
        event_id="event-1",
        session_id="session-1",
        candidate_id="candidate-1",
        model_id="oranthra.iipe",
        model_version="0.1.0",
        checkpoint_sha256="a" * 64,
        intent_scores_uncalibrated=(0.1, 0.9),
        target_scores_uncalibrated=(0.2, 0.8),
        state_scores_uncalibrated=(0.8, 0.2),
        abstain_score_uncalibrated=0.2,
        top_intent_label="window.open",
        top_target_label="window-a",
        top_state_label="IDLE",
        evidence_refs=("event-1", "provenance-1", "calibration-1", "clock-map-1"),
        calibration_ref="calibration-1",
        created_at_ns=100,
        expires_at_ns=500,
    )
    adapter = IIPEIntentHypothesisAdapter(
        intent_bindings={
            "window.open": IIPEIntentBinding(
                "window.open", "Open a workspace window", "window.open"
            )
        },
        target_refs={"window-a": "spatial:window:workspace-a"},
    )
    proposal = adapter.adapt(assessment, run_id="run-1", now_ns=120)

    admission = runtime.submit_intent_hypothesis(
        proposal.to_dict(), now_ns=120
    )
    assert admission.status is HypothesisAdmissionStatus.ACCEPTED
    assert runtime.active_intent_hypotheses(
        "candidate-1", now_ns=121
    )[0].intent_id == proposal.intent_id

    # A proposal is stored in a separate inbox. It is not submitted to the
    # multimodal evidence coordinator and cannot make the candidate ready.
    result = runtime.assess_interaction(
        "candidate-1", interaction_profile(), now_ns=121
    )
    assert result.assessment.status is not AssessmentStatus.READY_FOR_AUTHORITY
    assert result.authority_requested is False
    assert result.execution_started is False
