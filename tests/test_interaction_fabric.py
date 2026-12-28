from __future__ import annotations

import pytest

from oranthra.intent_runtime import (
    AssessmentStatus, EvidenceRole, IntentPolicy,
)
from oranthra.interaction_fabric import (
    AcquisitionQuality, AcquisitionState, EngineFamily, EngineOutput,
    InteractionProfile, MultimodalInteractionCoordinator, QualityMetric,
)


def quality(state=AcquisitionState.VALID):
    return AcquisitionQuality(
        state=state,
        metrics=(
            QualityMetric("valid_fraction", 0.99, "ratio"),
            QualityMetric("snr", 18.0, "dB"),
        ),
        profile_id="profile-1",
        calibration_ref="calibration-1",
    )


def command():
    return EngineOutput(
        evidence_id="ev-command", event_id="evt-command", candidate_id="c1",
        source_id="nira-1", family=EngineFamily.NIRA, role=EvidenceRole.COMMAND,
        event_time_ns=1_000_000, timestamp_uncertainty_ns=10_000,
        valid_for_ns=100_000_000, confidence=0.94, quality=quality(),
        provenance_ref="protected://evidence/1", payload_ref="protected://payload/1",
        model_version="nira-test-1", action="open_workspace",
    )


def gaze():
    return EngineOutput(
        evidence_id="ev-target", event_id="evt-target", candidate_id="c1",
        source_id="ois-1", family=EngineFamily.OIS, role=EvidenceRole.TARGET,
        event_time_ns=1_001_000, timestamp_uncertainty_ns=10_000,
        valid_for_ns=100_000_000, confidence=0.91, quality=quality(),
        provenance_ref="protected://evidence/2", payload_ref="protected://payload/2",
        model_version="ois-test-1", target_id="scene:/World/Workspace",
        frame_id="world", calibration_epoch="cal-8",
    )


def gesture():
    return EngineOutput(
        evidence_id="ev-activation", event_id="evt-activation", candidate_id="c1",
        source_id="gie-1", family=EngineFamily.GIE, role=EvidenceRole.ACTIVATION,
        event_time_ns=1_002_000, timestamp_uncertainty_ns=10_000,
        valid_for_ns=100_000_000, confidence=0.97, quality=quality(),
        provenance_ref="protected://evidence/3", payload_ref="protected://payload/3",
        model_version="gie-test-1", direct_user_input=True,
    )


def profile():
    policy = IntentPolicy(
        required_roles=frozenset({
            EvidenceRole.COMMAND, EvidenceRole.TARGET, EvidenceRole.ACTIVATION,
        }),
        max_temporal_skew_ns=2_000_000,
        max_evidence_age_ns=500_000_000,
        min_confidence_by_role={
            EvidenceRole.COMMAND: 0.75,
            EvidenceRole.TARGET: 0.70,
            EvidenceRole.ACTIVATION: 0.80,
        },
        min_independent_channels=3,
    )
    return InteractionProfile("spatial-direct", policy, "Command + gaze target + explicit activation")


def test_nira_gaze_and_gesture_compose_without_authorizing_action():
    coordinator = MultimodalInteractionCoordinator()
    for item in (command(), gaze(), gesture()):
        coordinator.submit(item)
    result = coordinator.assess("c1", profile(), now_ns=1_010_000)
    assert result.assessment.status is AssessmentStatus.READY_FOR_AUTHORITY
    assert result.assessment.action == "open_workspace"
    assert result.assessment.target_id == "scene:/World/Workspace"
    assert result.authority_requested is False
    assert result.execution_started is False


def test_gaze_alone_cannot_become_a_command():
    coordinator = MultimodalInteractionCoordinator()
    coordinator.submit(gaze())
    result = coordinator.assess("c1", profile(), now_ns=1_010_000)
    assert result.assessment.status is AssessmentStatus.INCOMPLETE
    assert result.assessment.action is None


def test_activation_must_be_direct_user_input():
    with pytest.raises(ValueError, match="direct user input"):
        EngineOutput(
            evidence_id="ev-bad", event_id="evt-bad", candidate_id="c1",
            source_id="nira-1", family=EngineFamily.NIRA, role=EvidenceRole.ACTIVATION,
            event_time_ns=1, timestamp_uncertainty_ns=0, valid_for_ns=100,
            confidence=0.99, quality=quality(), provenance_ref="evidence",
            payload_ref="payload", model_version="nira-1", direct_user_input=False,
        )


def test_acquisition_quality_and_semantic_confidence_are_separate():
    degraded = EngineOutput(
        evidence_id="ev-command-degraded", event_id="evt-command-degraded",
        candidate_id="c1", source_id="nira-1", family=EngineFamily.NIRA,
        role=EvidenceRole.COMMAND, event_time_ns=1_000, timestamp_uncertainty_ns=0,
        valid_for_ns=100_000, confidence=0.99, quality=quality(AcquisitionState.DEGRADED),
        provenance_ref="evidence", payload_ref="payload", model_version="nira-1",
        action="open_workspace",
    )
    converted = degraded.to_intent_evidence()
    assert converted.confidence == pytest.approx(0.99)
    assert converted.quality.value == "degraded"


def test_conflicting_target_candidates_do_not_silently_choose_one():
    coordinator = MultimodalInteractionCoordinator()
    coordinator.submit(command())
    coordinator.submit(gaze())
    second = EngineOutput(
        evidence_id="ev-target-2", event_id="evt-target-2", candidate_id="c1",
        source_id="ois-2", family=EngineFamily.OIS, role=EvidenceRole.TARGET,
        event_time_ns=1_001_100, timestamp_uncertainty_ns=10_000,
        valid_for_ns=100_000_000, confidence=0.90, quality=quality(),
        provenance_ref="protected://evidence/4", payload_ref="protected://payload/4",
        model_version="ois-test-1", target_id="scene:/World/Desk",
        frame_id="world", calibration_epoch="cal-8",
    )
    coordinator.submit(second)
    coordinator.submit(gesture())
    result = coordinator.assess("c1", profile(), now_ns=1_010_000)
    assert result.assessment.status is AssessmentStatus.NEEDS_DISAMBIGUATION
    assert "conflicting_targets" in result.assessment.reasons


def test_stale_evidence_abstains():
    coordinator = MultimodalInteractionCoordinator()
    for item in (command(), gaze(), gesture()):
        coordinator.submit(item)
    result = coordinator.assess("c1", profile(), now_ns=900_000_000)
    assert result.assessment.status is AssessmentStatus.ABSTAIN


def test_duplicate_delivery_is_idempotent_but_content_reuse_conflicts():
    coordinator = MultimodalInteractionCoordinator()
    item = command()
    assert coordinator.submit(item) is True
    assert coordinator.submit(item) is False
    changed = EngineOutput(**{**item.__dict__, "confidence": 0.1})
    with pytest.raises(ValueError, match="reused"):
        coordinator.submit(changed)
