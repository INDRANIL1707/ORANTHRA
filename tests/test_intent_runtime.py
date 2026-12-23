import pytest

from oranthra.intent_runtime import (
    AssessmentStatus,
    ConcurrentTransitionError,
    EvidenceQuality,
    EvidenceRole,
    ExperienceState,
    ExperienceStateMachine,
    IntentArbiter,
    IntentEvidence,
    IntentPolicy,
)

NOW = 1_000_000_000


def policy(**overrides):
    values = dict(
        required_roles=frozenset({EvidenceRole.COMMAND, EvidenceRole.TARGET, EvidenceRole.ACTIVATION}),
        max_temporal_skew_ns=250_000_000,
        max_evidence_age_ns=1_000_000_000,
        min_confidence_by_role={EvidenceRole.COMMAND: 0.70, EvidenceRole.TARGET: 0.60, EvidenceRole.ACTIVATION: 0.75},
        min_independent_channels=2,
        allow_degraded_evidence=False,
    )
    values.update(overrides)
    return IntentPolicy(**values)


def evidence(evidence_id, role, *, candidate="c1", at=920_000_000, channel=None,
             confidence=None, quality=EvidenceQuality.VALID, action=None, target=None,
             frame="world:session-1", epoch="cal-4", direct=None, valid_for=500_000_000,
             uncertainty=2_000_000, event_id=None, source=None):
    channels = {
        EvidenceRole.COMMAND: "voice",
        EvidenceRole.TARGET: "gaze",
        EvidenceRole.ACTIVATION: "gesture",
        EvidenceRole.CONTEXT: "optical",
        EvidenceRole.NEURAL_EVIDENCE: "neural",
    }
    confidences = {
        EvidenceRole.COMMAND: 0.91,
        EvidenceRole.TARGET: 0.86,
        EvidenceRole.ACTIVATION: 0.90,
        EvidenceRole.CONTEXT: 0.80,
        EvidenceRole.NEURAL_EVIDENCE: 0.70,
    }
    return IntentEvidence(
        evidence_id=evidence_id,
        event_id=event_id or f"event:{evidence_id}",
        source_id=source or f"source:{channels[role]}",
        channel=channel or channels[role],
        candidate_id=candidate,
        role=role,
        observed_at_ns=at,
        timestamp_uncertainty_ns=uncertainty,
        valid_for_ns=valid_for,
        quality=quality,
        confidence=confidences[role] if confidence is None else confidence,
        provenance_ref=f"trace:{evidence_id}",
        action=action if action is not None else ("document.open" if role is EvidenceRole.COMMAND else None),
        target_id=target if target is not None else ("spatial:document:Q4" if role is EvidenceRole.TARGET else None),
        frame_id=frame if role is EvidenceRole.TARGET else None,
        calibration_epoch=epoch if role is EvidenceRole.TARGET else None,
        is_direct_user_input=(role is EvidenceRole.ACTIVATION) if direct is None else direct,
    )


def complete_evidence(candidate="c1"):
    return [
        evidence("voice-1", EvidenceRole.COMMAND, candidate=candidate, at=900_000_000),
        evidence("gaze-1", EvidenceRole.TARGET, candidate=candidate, at=910_000_000),
        evidence("gesture-1", EvidenceRole.ACTIVATION, candidate=candidate, at=925_000_000),
    ]


def test_complete_cross_modal_intent_is_only_ready_for_authority():
    result = IntentArbiter.assess(complete_evidence(), now_ns=NOW, policy=policy())
    assert result.status is AssessmentStatus.READY_FOR_AUTHORITY
    assert result.action == "document.open"
    assert result.target_id == "spatial:document:Q4"
    assert set(result.supporting_channels) == {"voice", "gaze", "gesture"}
    assert "authority_gate_required" in result.reasons


def test_neural_evidence_cannot_substitute_for_command_target_or_activation():
    result = IntentArbiter.assess(
        [evidence("eeg", EvidenceRole.NEURAL_EVIDENCE)], now_ns=NOW, policy=policy()
    )
    assert result.status is AssessmentStatus.INCOMPLETE
    assert any(reason.startswith("missing_required_roles:") for reason in result.reasons)


def test_activation_requires_direct_user_input_at_the_evidence_boundary():
    with pytest.raises(ValueError, match="direct user input"):
        evidence("gesture", EvidenceRole.ACTIVATION, direct=False, channel="gesture")


def test_stale_evidence_abstains_instead_of_becoming_a_current_intent():
    old = [evidence("old", EvidenceRole.COMMAND, at=1, valid_for=10)]
    result = IntentArbiter.assess(old, now_ns=NOW, policy=policy())
    assert result.status is AssessmentStatus.ABSTAIN
    assert "stale_evidence" in result.reasons


def test_expired_evidence_is_rejected():
    expired = [evidence("exp", EvidenceRole.COMMAND, at=NOW - 100, valid_for=50)]
    result = IntentArbiter.assess(expired, now_ns=NOW, policy=policy())
    assert result.status is AssessmentStatus.ABSTAIN
    assert "expired_evidence" in result.reasons


def test_future_evidence_is_rejected_outside_its_uncertainty_interval():
    future = [evidence("future", EvidenceRole.COMMAND, at=NOW + 50_000_000, uncertainty=1)]
    result = IntentArbiter.assess(future, now_ns=NOW, policy=policy())
    assert result.status is AssessmentStatus.ABSTAIN
    assert "future_evidence" in result.reasons


def test_invalid_evidence_is_never_used_to_fill_a_required_role():
    items = complete_evidence()
    items[0] = evidence("voice-1", EvidenceRole.COMMAND, at=900_000_000, quality=EvidenceQuality.INVALID)
    result = IntentArbiter.assess(items, now_ns=NOW, policy=policy())
    assert result.status is AssessmentStatus.INCOMPLETE
    assert "invalid_quality" in result.reasons


def test_degraded_evidence_requires_an_explicit_policy_opt_in():
    items = complete_evidence()
    items[1] = evidence("gaze-1", EvidenceRole.TARGET, at=910_000_000, quality=EvidenceQuality.DEGRADED)
    assert IntentArbiter.assess(items, now_ns=NOW, policy=policy()).status is AssessmentStatus.INCOMPLETE
    permissive = policy(allow_degraded_evidence=True)
    assert IntentArbiter.assess(items, now_ns=NOW, policy=permissive).status is AssessmentStatus.READY_FOR_AUTHORITY


def test_role_specific_confidence_thresholds_are_not_averaged_away():
    items = complete_evidence()
    items[0] = evidence("voice-1", EvidenceRole.COMMAND, at=900_000_000, confidence=0.2)
    result = IntentArbiter.assess(items, now_ns=NOW, policy=policy())
    assert result.status is AssessmentStatus.INCOMPLETE
    assert "below_role_confidence_threshold" in result.reasons


def test_temporal_gate_includes_clock_uncertainty():
    items = [
        evidence("voice-1", EvidenceRole.COMMAND, at=800_000_000, uncertainty=100_000_000),
        evidence("gaze-1", EvidenceRole.TARGET, at=950_000_000, uncertainty=100_000_000),
        evidence("gesture-1", EvidenceRole.ACTIVATION, at=960_000_000, uncertainty=100_000_000),
    ]
    result = IntentArbiter.assess(items, now_ns=NOW, policy=policy(max_temporal_skew_ns=250_000_000))
    assert result.status is AssessmentStatus.ABSTAIN
    assert "temporal_skew_exceeded" in result.reasons


def test_conflicting_actions_require_disambiguation():
    items = complete_evidence()
    items.append(evidence("voice-2", EvidenceRole.COMMAND, at=920_000_000, action="document.delete"))
    result = IntentArbiter.assess(items, now_ns=NOW, policy=policy())
    assert result.status is AssessmentStatus.NEEDS_DISAMBIGUATION
    assert "conflicting_actions" in result.reasons


def test_conflicting_spatial_targets_require_disambiguation():
    items = complete_evidence()
    items.append(evidence("gaze-2", EvidenceRole.TARGET, at=920_000_000, target="spatial:document:Q5"))
    result = IntentArbiter.assess(items, now_ns=NOW, policy=policy())
    assert result.status is AssessmentStatus.NEEDS_DISAMBIGUATION
    assert "conflicting_targets" in result.reasons


def test_target_frames_are_not_silently_combined():
    items = complete_evidence()
    items.append(evidence("gaze-2", EvidenceRole.TARGET, at=920_000_000, frame="world:other", epoch="cal-4"))
    result = IntentArbiter.assess(items, now_ns=NOW, policy=policy())
    assert result.status is AssessmentStatus.NEEDS_DISAMBIGUATION
    assert "unmapped_target_frame_mismatch" in result.reasons


def test_calibration_epoch_change_is_not_treated_as_the_same_target_frame():
    items = complete_evidence()
    items.append(evidence("gaze-2", EvidenceRole.TARGET, at=920_000_000,
                          frame="world:session-1", epoch="cal-5"))
    result = IntentArbiter.assess(items, now_ns=NOW, policy=policy())
    assert result.status is AssessmentStatus.NEEDS_DISAMBIGUATION
    assert "unmapped_target_frame_mismatch" in result.reasons


def test_policy_must_require_command_evidence():
    with pytest.raises(ValueError, match="command evidence must be a required role"):
        policy(required_roles=frozenset({EvidenceRole.TARGET, EvidenceRole.ACTIVATION}))


def test_assess_rejects_untyped_evidence_with_stable_error():
    with pytest.raises(ValueError, match="IntentEvidence instances"):
        IntentArbiter.assess([object()], now_ns=NOW, policy=policy())


def test_competing_complete_hypotheses_are_not_ranked_by_arbitrary_order():
    items = complete_evidence("c1") + [
        evidence("voice-2", EvidenceRole.COMMAND, candidate="c2", action="mail.send", at=900_000_000),
        evidence("gaze-2", EvidenceRole.TARGET, candidate="c2", target="spatial:mail:1", at=910_000_000),
        evidence("gesture-2", EvidenceRole.ACTIVATION, candidate="c2", at=925_000_000),
    ]
    results = IntentArbiter.assess_many(items, now_ns=NOW, policy=policy())
    assert len(results) == 2
    assert {r.status for r in results} == {AssessmentStatus.NEEDS_DISAMBIGUATION}
    assert all("multiple_competing_hypotheses" in r.reasons for r in results)


def test_duplicate_evidence_id_with_different_payload_abstains():
    items = complete_evidence()
    conflicting = evidence("voice-1", EvidenceRole.COMMAND, action="document.delete", at=900_000_000)
    items.append(conflicting)
    result = IntentArbiter.assess_many(items, now_ns=NOW, policy=policy())
    assert result[0].status is AssessmentStatus.ABSTAIN
    assert "evidence_id_reused_with_different_content" in result[0].reasons


def test_policy_requires_explicit_thresholds_for_each_required_role():
    with pytest.raises(ValueError, match="each required role"):
        policy(min_confidence_by_role={EvidenceRole.COMMAND: 0.5})


def test_assess_does_not_silently_pick_one_from_multiple_candidates():
    with pytest.raises(ValueError, match="use assess_many"):
        IntentArbiter.assess(complete_evidence("c1") + [
            evidence("voice-2", EvidenceRole.COMMAND, candidate="c2", at=900_000_000),
            evidence("gaze-2", EvidenceRole.TARGET, candidate="c2", at=910_000_000),
            evidence("gesture-2", EvidenceRole.ACTIVATION, candidate="c2", at=925_000_000),
        ], now_ns=NOW, policy=policy())


def test_experience_state_machine_tracks_preview_authority_execution_and_observation():
    machine = ExperienceStateMachine()
    machine.transition(ExperienceState.ATTENTION_CANDIDATE, expected_version=0, now_ns=1, reason="target-hypothesis", target_id="spatial:doc:1")
    machine.transition(ExperienceState.INTENT_CANDIDATE, expected_version=1, now_ns=2, reason="command-grounded", intent_id="intent-7")
    machine.transition(ExperienceState.PREVIEWED, expected_version=2, now_ns=3, reason="preview-rendered")
    machine.transition(ExperienceState.AWAITING_AUTHORITY, expected_version=3, now_ns=4, reason="awaiting-policy-gate")
    machine.transition(ExperienceState.EXECUTING, expected_version=4, now_ns=5, reason="authority-approved")
    machine.transition(ExperienceState.VERIFYING, expected_version=5, now_ns=6, reason="provider-acknowledged", evidence_ref="provider-receipt:7")
    final = machine.transition(ExperienceState.COMPLETED, expected_version=6, now_ns=7, reason="state-independently-observed", evidence_ref="observer:state-verified")
    assert final.state is ExperienceState.COMPLETED
    assert final.version == 7
    assert final.intent_id == "intent-7"


def test_experience_state_machine_rejects_skipping_authority_or_verification():
    machine = ExperienceStateMachine()
    machine.transition(ExperienceState.ATTENTION_CANDIDATE, expected_version=0, now_ns=1, reason="gaze-target")
    machine.transition(ExperienceState.INTENT_CANDIDATE, expected_version=1, now_ns=2, reason="candidate", intent_id="intent-1")
    machine.transition(ExperienceState.PREVIEWED, expected_version=2, now_ns=3, reason="preview")
    with pytest.raises(ValueError, match="illegal interaction transition"):
        machine.transition(ExperienceState.COMPLETED, expected_version=3, now_ns=4, reason="unsafe-shortcut", evidence_ref="receipt")


def test_experience_state_machine_uses_compare_and_swap_versions():
    machine = ExperienceStateMachine()
    machine.transition(ExperienceState.ATTENTION_CANDIDATE, expected_version=0, now_ns=1, reason="gaze-target")
    with pytest.raises(ConcurrentTransitionError):
        machine.transition(ExperienceState.IDLE, expected_version=0, now_ns=2, reason="stale-writer")


def test_unknown_outcome_cannot_be_cleared_without_reconciliation_evidence():
    machine = ExperienceStateMachine()
    machine.transition(ExperienceState.ATTENTION_CANDIDATE, expected_version=0, now_ns=1, reason="target")
    machine.transition(ExperienceState.INTENT_CANDIDATE, expected_version=1, now_ns=2, reason="intent", intent_id="intent-1")
    machine.transition(ExperienceState.PREVIEWED, expected_version=2, now_ns=3, reason="preview")
    machine.transition(ExperienceState.AWAITING_AUTHORITY, expected_version=3, now_ns=4, reason="authority")
    machine.transition(ExperienceState.EXECUTING, expected_version=4, now_ns=5, reason="dispatch")
    machine.transition(ExperienceState.UNKNOWN, expected_version=5, now_ns=6, reason="timeout-after-send")
    with pytest.raises(ValueError, match="reconciliation evidence_ref"):
        machine.transition(ExperienceState.IDLE, expected_version=6, now_ns=7, reason="hide-uncertainty")
    recovered = machine.transition(ExperienceState.VERIFYING, expected_version=6, now_ns=8, reason="reconciliation-started", evidence_ref="reconcile:1")
    assert recovered.state is ExperienceState.VERIFYING
