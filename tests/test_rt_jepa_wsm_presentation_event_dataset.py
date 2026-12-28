from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training" / "rt_jepa_wsm"))

import pytest

torch = pytest.importorskip("torch")

from synthetic_presentation import make_synthetic_presentation_batch
from presentation_event_dataset import build_presentation_lifecycle_records


def test_synthetic_presentation_batch_builds_valid_visual_and_nonvisual_lifecycles():
    batch = make_synthetic_presentation_batch(
        episodes=32, horizon=12, seed=901, max_horizons=3,
    )
    events = build_presentation_lifecycle_records(batch)
    kinds = {event["event_kind"] for event in events}
    assert "PRESENTATION_PROPOSED" in kinds
    assert "PRESENTATION_ADMITTED" in kinds
    assert "PRESENTATION_REJECTED" in kinds
    assert "SCANOUT_RECEIPT" in kinds
    assert "NONVISUAL_OUTPUT_RECEIPT" in kinds
    assert "SUBSEQUENT_RESPONSE" in kinds
    assert "OUTCOME_ASSESSMENT" in kinds
    assert "OPTICAL_MEASUREMENT" not in kinds


def test_nonvisual_receipt_is_not_a_visual_or_optical_measurement():
    batch = make_synthetic_presentation_batch(
        episodes=32, horizon=12, seed=902, max_horizons=3,
    )
    events = build_presentation_lifecycle_records(batch)
    receipts = [e for e in events if e["event_kind"] == "NONVISUAL_OUTPUT_RECEIPT"]
    assert receipts
    for event in receipts:
        assert event["physical_effect"]["modality"] in {"AUDIO", "HAPTIC", "CONVENTIONAL"}
        assert event["physical_effect"]["output_status"] == "REPORTED"
        assert event["event_time"]["semantics"] == "OUTPUT_TIME"
        assert event["evidence_class"] == "SIMULATED"


def test_every_synthetic_plan_has_one_proposal_and_one_outcome():
    batch = make_synthetic_presentation_batch(
        episodes=4, horizon=6, seed=903, max_horizons=2,
    )
    events = build_presentation_lifecycle_records(batch)
    proposals = [e for e in events if e["event_kind"] == "PRESENTATION_PROPOSED"]
    outcomes = [e for e in events if e["event_kind"] == "OUTCOME_ASSESSMENT"]
    assert len(proposals) == 4 * 6
    assert len(outcomes) == len(proposals)
    assert len({e["plan_id"] for e in proposals}) == len(proposals)
    assert all(e["evidence_class"] == "SIMULATED" for e in events)


def test_synthetic_ledger_events_are_not_model_features():
    batch = make_synthetic_presentation_batch(
        episodes=3, horizon=6, seed=904, max_horizons=2,
    )
    inputs = batch.agent_inputs()
    assert "presentation_event_records" not in inputs
    assert "evaluator_truth" not in inputs
