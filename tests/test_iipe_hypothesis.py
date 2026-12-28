from __future__ import annotations

import pytest

from oranthra.hypothesis_runtime import (
    HypothesisRisk,
    HypothesisStatus,
    IntentHypothesis,
)
from oranthra.iipe.hypothesis import (
    IIPEIntentBinding,
    IIPEIntentHypothesis,
    IIPEIntentHypothesisAdapter,
)
from oranthra.iipe.streaming import IIPEEventAssessment


def assessment(
    *,
    intent="window.open",
    target="window-a",
    expires=500,
):
    return IIPEEventAssessment(
        assessment_id="iipe:session-1:7",
        event_id="event-7",
        session_id="session-1",
        candidate_id="candidate-1",
        model_id="oranthra.iipe",
        model_version="0.1.0",
        checkpoint_sha256="a" * 64,
        intent_scores_uncalibrated=(0.1, 0.8, 0.1),
        target_scores_uncalibrated=(0.1, 0.9),
        state_scores_uncalibrated=(0.9, 0.1),
        abstain_score_uncalibrated=0.2,
        top_intent_label=intent,
        top_target_label=target,
        top_state_label="IDLE",
        evidence_refs=("event-7", "provenance-7", "calibration-7", "clock-map-7"),
        calibration_ref="calibration-7",
        created_at_ns=100,
        expires_at_ns=expires,
    )


def adapter():
    return IIPEIntentHypothesisAdapter(
        intent_bindings={
            "window.open": IIPEIntentBinding(
                "window.open", "Open the selected workspace window", "window.open"
            ),
        },
        target_refs={"window-a": "spatial:window:workspace-a"},
    )


def test_hypothesis_is_schema_aligned_but_never_authoritative():
    result = adapter().adapt(assessment(), run_id="run-42", now_ns=120)
    assert isinstance(result, IntentHypothesis)
    assert isinstance(result, IIPEIntentHypothesis)
    assert result.risk is HypothesisRisk.UNCLASSIFIED
    assert result.producer_layer == "interaction_model"
    assert result.producer_component_id == "oranthra.iipe"
    data = result.to_dict()
    assert data["schema_version"] == "os.intent-hypothesis.v1"
    assert data["candidate_id"] == "candidate-1"
    assert data["goal"] == "Open the selected workspace window"
    assert data["action"] == "window.open"
    assert data["target_ref"] == "spatial:window:workspace-a"
    assert data["risk"] == "unclassified"
    assert data["status"] == "needs_disambiguation"
    assert data["producer"] == {
        "layer": "interaction_model",
        "component_id": "oranthra.iipe",
        "version": "0.1.0",
        "run_id": "run-42",
    }
    assert data["parameters"] == {}
    assert any("model_scores_uncalibrated" in code for code in data["reason_codes"])
    assert not any(key in data for key in ("permit", "capability", "command_request"))


def test_no_intent_produces_abstained_hypothesis_without_action():
    data = adapter().adapt(
        assessment(intent="NO_INTENT"), run_id="run-42", now_ns=120
    ).to_dict()
    assert data["status"] == "abstained"
    assert data["action"] is None
    assert data["target_ref"] is None


def test_unmapped_intent_or_target_cannot_be_promoted():
    data = adapter().adapt(
        assessment(intent="unregistered.action", target="unknown-target"),
        run_id="run-42",
        now_ns=120,
    ).to_dict()
    assert data["status"] == "abstained"
    assert data["action"] is None
    assert data["target_ref"] is None
    assert "intent_label_unmapped" in data["reason_codes"]
    assert "target_label_unmapped" in data["reason_codes"]


def test_expired_assessment_cannot_create_live_proposal():
    data = adapter().adapt(
        assessment(expires=120), run_id="run-42", now_ns=120
    ).to_dict()
    assert data["status"] == "expired"
    assert data["action"] is None
    assert data["target_ref"] is None


def test_no_intent_and_no_target_labels_cannot_be_bound():
    with pytest.raises(ValueError, match="NO_INTENT"):
        IIPEIntentHypothesisAdapter(
            {"NO_INTENT": IIPEIntentBinding("NO_INTENT", "none", "none")},
            target_refs={},
        )


def test_adapter_rejects_non_shadow_or_future_assessments():
    item = assessment()
    non_shadow = IIPEEventAssessment(
        **{
            **item.__dict__,
            "decision_status": "committed",
        }
    )
    with pytest.raises(ValueError, match="shadow-only"):
        adapter().adapt(non_shadow, run_id="run-42", now_ns=120)

    future = IIPEEventAssessment(
        **{
            **item.__dict__,
            "created_at_ns": 121,
        }
    )
    with pytest.raises(ValueError, match="future"):
        adapter().adapt(future, run_id="run-42", now_ns=120)
