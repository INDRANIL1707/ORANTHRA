from __future__ import annotations

import pytest

from oranthra.rt_jepa_wsm.presentation_events import PresentationLifecycleLedger


def event(
    event_id: str,
    kind: str,
    effect: str,
    component: str,
    semantics: str,
    *,
    sequence: int = 1,
    parent_ids: tuple[str, ...] = (),
    episode: str = "episode-1",
    trace: str = "trace-1",
    plan: str = "plan-1",
    modality: str = "VISUAL",
):
    record = {
        "schema_version": "oranthra.presentation.event.v1",
        "event_id": event_id,
        "episode_id": episode,
        "trace_id": trace,
        "plan_id": plan,
        "event_kind": kind,
        "producer": {"producer_id": f"producer:{component}", "component": component},
        "producer_sequence": sequence,
        "event_time": {
            "time_ns": 10_000 * sequence,
            "clock_id": f"clock:{component}",
            "clock_epoch": "epoch-1",
            "uncertainty_ns": 10,
            "semantics": semantics,
        },
        "ingest_time": {
            "time_ns": 100_000 + sequence,
            "clock_id": "runtime-clock",
            "clock_epoch": "runtime-epoch-1",
            "uncertainty_ns": 20,
        },
        "causal_parent_ids": list(parent_ids),
        "effect_state": effect,
        "evidence_class": "SYSTEM_RECORDED",
        "privacy_class": "PERSONAL",
    }
    if kind == "PRESENTATION_PROPOSED":
        record["semantic_action"] = {
            "modality": modality,
            "content_ref": "content:reticle",
            "anchor_mode": "WORLD_LOCKED",
            "target_frame_id": "world",
            "region": "FOVEAL",
            "detail_class": "NORMAL",
            "focus_class": "FIXED_FOCUS",
            "priority": 4,
            "expires_at_ns": 1_000_000,
            "explicit_fallback_refs": ["fallback:head-locked"],
        }
    if kind == "PRESENTATION_ADMITTED":
        record["admission"] = {
            "decision": "ADMITTED",
            "reason_codes": [],
            "fallback_action_ref": None,
            "optical_state_report_ref": "optical-state:1",
        }
        record["optical_configuration_sha256"] = "a" * 64
        record["calibration_refs"] = ["cal:ode:1", "cal:pose:1"]
    if kind == "PRESENTATION_REJECTED":
        record["admission"] = {
            "decision": "REJECTED",
            "reason_codes": ["POSE_STALE"],
            "fallback_action_ref": None,
            "optical_state_report_ref": "optical-state:1",
        }
    if kind == "COMPOSITOR_COMMITTED":
        record["optical_configuration_sha256"] = "a" * 64
        record["calibration_refs"] = ["cal:ode:1"]
        record["physical_effect"] = {"compositor_frame_id": "frame:1"}
    if kind == "SCANOUT_RECEIPT":
        record["physical_effect"] = {
            "compositor_frame_id": "frame:1",
            "scanout_sequence": 1,
            "provider_receipt_ref": "scanout-receipt:1",
            "output_status": "REPORTED",
            "measurement_refs": [],
        }
    if kind == "OPTICAL_MEASUREMENT":
        record["evidence_class"] = "MEASURED_BENCH"
        record["raw_artifact_sha256"] = "b" * 64
        record["optical_configuration_sha256"] = "a" * 64
        record["calibration_refs"] = ["cal:photometer:1", "cal:pupil:1"]
        record["physical_effect"] = {
            "provider_receipt_ref": "scanout-receipt:1",
            "output_status": "REPORTED",
            "measurement_refs": ["measurement:eye-plane:1"],
        }
    if kind == "SUBSEQUENT_RESPONSE":
        record["response_refs"] = ["ois-observation:1"]
    if kind == "OUTCOME_ASSESSMENT":
        record["task_outcome"] = {
            "status": "SUCCESS",
            "criterion_ref": "task-criterion:1",
            "evidence_refs": ["verified-task-outcome:1"],
            "assessor_revision": "assessor:0.1",
        }
    return record


def append_valid_display_chain(ledger: PresentationLifecycleLedger):
    records = [
        event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME"),
        event("admission", "PRESENTATION_ADMITTED", "ADMITTED", "ODE_ADMISSION", "DECISION_TIME", parent_ids=("proposal",)),
        event("commit", "COMPOSITOR_COMMITTED", "COMMITTED", "COMPOSITOR", "COMMIT_TIME", parent_ids=("admission",)),
        event("scanout", "SCANOUT_RECEIPT", "SCANNED_OUT", "DISPLAY_CONTROLLER", "SCANOUT_TIME", parent_ids=("commit",)),
        event("measurement", "OPTICAL_MEASUREMENT", "MEASURED", "OPTICAL_METROLOGY", "MEASUREMENT_TIME", parent_ids=("scanout",)),
        event("response", "SUBSEQUENT_RESPONSE", "RESPONSE_OBSERVED", "OIS", "CAPTURE_TIME", parent_ids=("scanout", "measurement")),
        event("outcome", "OUTCOME_ASSESSMENT", "OUTCOME_ASSESSED", "TASK_OUTCOME_ASSESSOR", "ASSESSMENT_TIME", parent_ids=("response", "measurement")),
    ]
    for record in records:
        ledger.append(record)
    return records


def test_valid_presentation_chain_preserves_all_physical_stages():
    ledger = PresentationLifecycleLedger()
    records = append_valid_display_chain(ledger)
    assert ledger.count == len(records)
    assert [x["event_kind"] for x in ledger.events_for_plan("episode-1", "plan-1")] == [
        "PRESENTATION_PROPOSED",
        "PRESENTATION_ADMITTED",
        "COMPOSITOR_COMMITTED",
        "SCANOUT_RECEIPT",
        "OPTICAL_MEASUREMENT",
        "SUBSEQUENT_RESPONSE",
        "OUTCOME_ASSESSMENT",
    ]


def test_exact_duplicate_event_is_idempotent_but_changed_content_conflicts():
    ledger = PresentationLifecycleLedger()
    proposal = event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME")
    first = ledger.append(proposal)
    replay = ledger.append(proposal)
    assert first.inserted is True
    assert replay.inserted is False
    changed = dict(proposal)
    changed["privacy_class"] = "SENSITIVE"
    with pytest.raises(ValueError, match="reused with different content"):
        ledger.append(changed)


def test_admission_requires_a_proposal_from_same_plan_and_episode():
    ledger = PresentationLifecycleLedger()
    proposal = event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME")
    ledger.append(proposal)
    invalid = event(
        "admission", "PRESENTATION_ADMITTED", "ADMITTED", "ODE_ADMISSION", "DECISION_TIME",
        parent_ids=("proposal",), plan="different-plan",
    )
    with pytest.raises(ValueError, match="mismatched plan_id"):
        ledger.append(invalid)


def test_rejected_presentation_cannot_become_a_compositor_commit():
    ledger = PresentationLifecycleLedger()
    proposal = event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME")
    rejected = event("rejected", "PRESENTATION_REJECTED", "DENIED", "ODE_ADMISSION", "DECISION_TIME", parent_ids=("proposal",))
    ledger.append(proposal)
    ledger.append(rejected)
    commit = event("commit", "COMPOSITOR_COMMITTED", "COMMITTED", "COMPOSITOR", "COMMIT_TIME", parent_ids=("rejected",))
    with pytest.raises(ValueError, match="missing required causal presentation parent"):
        ledger.append(commit)


def test_optical_measurement_needs_measured_evidence_and_raw_hash():
    ledger = PresentationLifecycleLedger()
    proposal, admission, commit, scanout = [
        event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME"),
        event("admission", "PRESENTATION_ADMITTED", "ADMITTED", "ODE_ADMISSION", "DECISION_TIME", parent_ids=("proposal",)),
        event("commit", "COMPOSITOR_COMMITTED", "COMMITTED", "COMPOSITOR", "COMMIT_TIME", parent_ids=("admission",)),
        event("scanout", "SCANOUT_RECEIPT", "SCANNED_OUT", "DISPLAY_CONTROLLER", "SCANOUT_TIME", parent_ids=("commit",)),
    ]
    for record in (proposal, admission, commit, scanout):
        ledger.append(record)
    measurement = event("measurement", "OPTICAL_MEASUREMENT", "MEASURED", "OPTICAL_METROLOGY", "MEASUREMENT_TIME", parent_ids=("scanout",))
    measurement.pop("raw_artifact_sha256")
    with pytest.raises(ValueError, match="raw artifact SHA-256"):
        ledger.append(measurement)


def test_event_time_is_not_compared_to_ingest_time_across_unmapped_clocks():
    ledger = PresentationLifecycleLedger()
    record = event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME")
    record["event_time"]["time_ns"] = 90_000_000_000
    record["ingest_time"]["time_ns"] = 100
    assert ledger.append(record).inserted


def test_event_time_semantics_must_match_physical_stage():
    ledger = PresentationLifecycleLedger()
    record = event("scanout", "SCANOUT_RECEIPT", "SCANNED_OUT", "DISPLAY_CONTROLLER", "DECISION_TIME")
    record["causal_parent_ids"] = ["unknown-parent"]
    with pytest.raises(ValueError, match="requires SCANOUT_TIME semantics"):
        ledger.append(record)


def test_low_level_optical_controls_are_rejected():
    ledger = PresentationLifecycleLedger()
    record = event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME")
    record["laser_current_ma"] = 1.0
    with pytest.raises(ValueError, match="low-level optical controls"):
        ledger.append(record)


def test_producer_sequence_must_be_monotonic_within_one_clock_epoch():
    ledger = PresentationLifecycleLedger()
    first = event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME", sequence=2)
    ledger.append(first)
    second = event("proposal-2", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME", sequence=1, plan="plan-2")
    with pytest.raises(ValueError, match="producer sequence must increase"):
        ledger.append(second)


def test_outcome_assessment_requires_observed_response_or_optical_measurement_parent():
    ledger = PresentationLifecycleLedger()
    proposal = event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME")
    ledger.append(proposal)
    outcome = event("outcome", "OUTCOME_ASSESSMENT", "OUTCOME_ASSESSED", "TASK_OUTCOME_ASSESSOR", "ASSESSMENT_TIME", parent_ids=("proposal",))
    with pytest.raises(ValueError, match="missing required causal presentation parent"):
        ledger.append(outcome)


def test_plan_cannot_be_both_admitted_and_rejected():
    ledger = PresentationLifecycleLedger()
    proposal = event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME")
    admission = event("admission", "PRESENTATION_ADMITTED", "ADMITTED", "ODE_ADMISSION", "DECISION_TIME", parent_ids=("proposal",))
    rejected = event("rejected", "PRESENTATION_REJECTED", "DENIED", "ODE_ADMISSION", "DECISION_TIME", parent_ids=("proposal",))
    ledger.append(proposal)
    ledger.append(admission)
    with pytest.raises(ValueError, match="terminal admission decision"):
        ledger.append(rejected)


def test_low_level_optical_controls_are_rejected_recursively():
    ledger = PresentationLifecycleLedger()
    record = event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME")
    record["semantic_action"]["raw_scan_waveform"] = [0.1, 0.2]
    with pytest.raises(ValueError, match="low-level optical controls"):
        ledger.append(record)


def test_wrong_producer_component_for_lifecycle_stage_is_rejected():
    ledger = PresentationLifecycleLedger()
    record = event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "DISPLAY_CONTROLLER", "DECISION_TIME")
    with pytest.raises(ValueError, match="producer component"):
        ledger.append(record)


def test_unknown_privacy_or_evidence_class_is_rejected():
    ledger = PresentationLifecycleLedger()
    record = event("proposal", "PRESENTATION_PROPOSED", "PROPOSED", "INTERACTION_COMPILER", "DECISION_TIME")
    record["privacy_class"] = "UNDECLARED"
    with pytest.raises(ValueError, match="privacy_class"):
        ledger.append(record)


def test_nonvisual_provider_output_has_own_receipt_and_response_path():
    ledger = PresentationLifecycleLedger()
    proposal = event(
        "audio-proposal", "PRESENTATION_PROPOSED", "PROPOSED",
        "INTERACTION_COMPILER", "DECISION_TIME", modality="AUDIO",
    )
    admission = event(
        "audio-admission", "PRESENTATION_ADMITTED", "ADMITTED",
        "INTERACTION_OUTPUT_PROVIDER", "DECISION_TIME",
        parent_ids=("audio-proposal",),
    )
    admission["provider_configuration_sha256"] = "c" * 64
    admission["provider_calibration_refs"] = ["cal:audio-output:1"]
    output = event(
        "audio-output", "NONVISUAL_OUTPUT_RECEIPT", "OUTPUT_REPORTED",
        "INTERACTION_OUTPUT_PROVIDER", "OUTPUT_TIME",
        parent_ids=("audio-admission",),
    )
    output["physical_effect"] = {
        "modality": "AUDIO",
        "provider_receipt_ref": "audio-receipt:1",
        "output_status": "REPORTED",
    }
    response = event(
        "audio-response", "SUBSEQUENT_RESPONSE", "RESPONSE_OBSERVED",
        "OIS", "CAPTURE_TIME",
        parent_ids=("audio-output",),
    )
    response["response_refs"] = ["response:audio-following-gaze:1"]

    for record in (proposal, admission, output, response):
        ledger.append(record)

    assert ledger.count == 4
    assert [row["event_kind"] for row in ledger.events_for_plan("episode-1", "plan-1")] == [
        "PRESENTATION_PROPOSED",
        "PRESENTATION_ADMITTED",
        "NONVISUAL_OUTPUT_RECEIPT",
        "SUBSEQUENT_RESPONSE",
    ]


def test_nonvisual_output_cannot_mismatch_proposed_modality():
    ledger = PresentationLifecycleLedger()
    proposal = event(
        "visual-proposal", "PRESENTATION_PROPOSED", "PROPOSED",
        "INTERACTION_COMPILER", "DECISION_TIME", modality="VISUAL",
    )
    admission = event(
        "visual-admission", "PRESENTATION_ADMITTED", "ADMITTED",
        "ODE_ADMISSION", "DECISION_TIME",
        parent_ids=("visual-proposal",),
    )
    ledger.append(proposal)
    ledger.append(admission)
    receipt = event(
        "wrong-audio", "NONVISUAL_OUTPUT_RECEIPT", "OUTPUT_REPORTED",
        "INTERACTION_OUTPUT_PROVIDER", "OUTPUT_TIME",
        parent_ids=("visual-admission",),
    )
    receipt["physical_effect"] = {
        "modality": "AUDIO",
        "provider_receipt_ref": "audio-receipt:wrong",
        "output_status": "REPORTED",
    }
    with pytest.raises(ValueError, match="does not match"):
        ledger.append(receipt)


def test_nonvisual_output_cannot_follow_rejected_plan():
    ledger = PresentationLifecycleLedger()
    proposal = event(
        "audio-proposal", "PRESENTATION_PROPOSED", "PROPOSED",
        "INTERACTION_COMPILER", "DECISION_TIME", modality="AUDIO",
    )
    rejected = event(
        "audio-rejected", "PRESENTATION_REJECTED", "DENIED",
        "INTERACTION_OUTPUT_PROVIDER", "DECISION_TIME",
        parent_ids=("audio-proposal",),
    )
    ledger.append(proposal)
    ledger.append(rejected)
    receipt = event(
        "audio-output", "NONVISUAL_OUTPUT_RECEIPT", "OUTPUT_REPORTED",
        "INTERACTION_OUTPUT_PROVIDER", "OUTPUT_TIME",
        parent_ids=("audio-rejected",),
    )
    receipt["physical_effect"] = {
        "modality": "AUDIO",
        "provider_receipt_ref": "audio-receipt:denied",
        "output_status": "REPORTED",
    }
    with pytest.raises(ValueError, match="missing required causal presentation parent"):
        ledger.append(receipt)


def test_visual_admission_accepts_interaction_provider_receipt_config_too():
    ledger = PresentationLifecycleLedger()
    proposal = event(
        "visual-proposal", "PRESENTATION_PROPOSED", "PROPOSED",
        "INTERACTION_COMPILER", "DECISION_TIME", modality="VISUAL",
    )
    admission = event(
        "visual-admission", "PRESENTATION_ADMITTED", "ADMITTED",
        "ODE_ADMISSION", "DECISION_TIME",
        parent_ids=("visual-proposal",),
    )
    # An optical provider can continue to use the legacy optical-specific fields.
    ledger.append(proposal)
    ledger.append(admission)
    assert ledger.count == 2


def test_nonvisual_provider_output_has_own_receipt_and_response_path():
    ledger = PresentationLifecycleLedger()
    proposal = event(
        "audio-proposal", "PRESENTATION_PROPOSED", "PROPOSED",
        "INTERACTION_COMPILER", "DECISION_TIME", modality="AUDIO",
    )
    admission = event(
        "audio-admission", "PRESENTATION_ADMITTED", "ADMITTED",
        "INTERACTION_OUTPUT_PROVIDER", "DECISION_TIME",
        parent_ids=("audio-proposal",),
    )
    admission["provider_configuration_sha256"] = "c" * 64
    admission["provider_calibration_refs"] = ["cal:audio-output:1"]
    output = event(
        "audio-output", "NONVISUAL_OUTPUT_RECEIPT", "OUTPUT_REPORTED",
        "INTERACTION_OUTPUT_PROVIDER", "OUTPUT_TIME",
        parent_ids=("audio-admission",),
    )
    output["physical_effect"] = {
        "modality": "AUDIO",
        "provider_receipt_ref": "audio-receipt:1",
        "output_status": "REPORTED",
    }
    response = event(
        "audio-response", "SUBSEQUENT_RESPONSE", "RESPONSE_OBSERVED",
        "OIS", "CAPTURE_TIME",
        parent_ids=("audio-output",),
    )
    response["response_refs"] = ["response:audio-following-gaze:1"]

    for record in (proposal, admission, output, response):
        ledger.append(record)

    assert ledger.count == 4
    assert [row["event_kind"] for row in ledger.events_for_plan("episode-1", "plan-1")] == [
        "PRESENTATION_PROPOSED",
        "PRESENTATION_ADMITTED",
        "NONVISUAL_OUTPUT_RECEIPT",
        "SUBSEQUENT_RESPONSE",
    ]


def test_nonvisual_output_cannot_mismatch_proposed_modality():
    ledger = PresentationLifecycleLedger()
    proposal = event(
        "visual-proposal", "PRESENTATION_PROPOSED", "PROPOSED",
        "INTERACTION_COMPILER", "DECISION_TIME", modality="VISUAL",
    )
    admission = event(
        "visual-admission", "PRESENTATION_ADMITTED", "ADMITTED",
        "ODE_ADMISSION", "DECISION_TIME",
        parent_ids=("visual-proposal",),
    )
    ledger.append(proposal)
    ledger.append(admission)
    receipt = event(
        "wrong-audio", "NONVISUAL_OUTPUT_RECEIPT", "OUTPUT_REPORTED",
        "INTERACTION_OUTPUT_PROVIDER", "OUTPUT_TIME",
        parent_ids=("visual-admission",),
    )
    receipt["physical_effect"] = {
        "modality": "AUDIO",
        "provider_receipt_ref": "audio-receipt:wrong",
        "output_status": "REPORTED",
    }
    with pytest.raises(ValueError, match="does not match"):
        ledger.append(receipt)


def test_nonvisual_output_cannot_follow_rejected_plan():
    ledger = PresentationLifecycleLedger()
    proposal = event(
        "audio-proposal", "PRESENTATION_PROPOSED", "PROPOSED",
        "INTERACTION_COMPILER", "DECISION_TIME", modality="AUDIO",
    )
    rejected = event(
        "audio-rejected", "PRESENTATION_REJECTED", "DENIED",
        "INTERACTION_OUTPUT_PROVIDER", "DECISION_TIME",
        parent_ids=("audio-proposal",),
    )
    ledger.append(proposal)
    ledger.append(rejected)
    receipt = event(
        "audio-output", "NONVISUAL_OUTPUT_RECEIPT", "OUTPUT_REPORTED",
        "INTERACTION_OUTPUT_PROVIDER", "OUTPUT_TIME",
        parent_ids=("audio-rejected",),
    )
    receipt["physical_effect"] = {
        "modality": "AUDIO",
        "provider_receipt_ref": "audio-receipt:denied",
        "output_status": "REPORTED",
    }
    with pytest.raises(ValueError, match="missing required causal presentation parent"):
        ledger.append(receipt)
