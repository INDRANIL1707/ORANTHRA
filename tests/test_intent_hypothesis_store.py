from __future__ import annotations

import pytest

from oranthra.hypothesis_runtime import (
    HypothesisAdmissionStatus,
    HypothesisRisk,
    HypothesisStatus,
    IntentHypothesis,
    IntentHypothesisStore,
)


def hypothesis(
    intent_id="intent-1",
    *,
    candidate_id="candidate-1",
    created=100,
    expires=500,
    goal="Open the selected workspace",
    params=None,
):
    return IntentHypothesis(
        intent_id=intent_id,
        candidate_id=candidate_id,
        parent_intent_id=None,
        goal=goal,
        action="window.open",
        target_ref="spatial:window:workspace-a",
        parameters={} if params is None else params,
        evidence_refs=("event-1", "clock-map-1", "calibration-1"),
        producer_layer="interaction_model",
        producer_component_id="oranthra.iipe",
        producer_version="0.1.0",
        run_id="run-1",
        created_at_ns=created,
        expires_at_ns=expires,
        risk=HypothesisRisk.UNCLASSIFIED,
        status=HypothesisStatus.NEEDS_DISAMBIGUATION,
        reason_codes=("model_scores_uncalibrated", "clarification_required"),
    )


def test_hypothesis_roundtrips_exact_os_v1_contract():
    original = hypothesis()
    encoded = original.to_dict()
    restored = IntentHypothesis.from_dict(encoded)
    assert restored.to_dict() == encoded
    assert encoded["schema_version"] == "os.intent-hypothesis.v1"
    assert encoded["risk"] == "unclassified"
    assert encoded["status"] == "needs_disambiguation"


def test_hypothesis_store_accepts_and_exposes_proposal_without_authority():
    store = IntentHypothesisStore()
    item = hypothesis()
    result = store.submit(item, now_ns=120)
    assert result.status is HypothesisAdmissionStatus.ACCEPTED
    active = store.active_for_candidate("candidate-1", now_ns=121)
    assert active == (item,)
    assert not hasattr(item, "to_intent_evidence")
    assert item.__class__.__mro__ == (IntentHypothesis, object)


def test_hypothesis_store_is_idempotent_and_detects_id_reuse_conflict():
    store = IntentHypothesisStore()
    item = hypothesis()
    assert store.submit(item, now_ns=120).status is HypothesisAdmissionStatus.ACCEPTED
    assert store.submit(item, now_ns=121).status is HypothesisAdmissionStatus.DUPLICATE
    changed = hypothesis(goal="Close the selected workspace")
    result = store.submit(changed, now_ns=122)
    assert result.status is HypothesisAdmissionStatus.CONFLICT


def test_hypothesis_store_rejects_future_expired_and_excessive_ttl():
    store = IntentHypothesisStore(max_ttl_ns=1000)
    assert store.submit(
        hypothesis(created=200, expires=300), now_ns=199
    ).status is HypothesisAdmissionStatus.FUTURE_DATED
    assert store.submit(
        hypothesis(created=100, expires=200), now_ns=200
    ).status is HypothesisAdmissionStatus.EXPIRED
    with pytest.raises(ValueError, match="lifetime"):
        store.submit(
            hypothesis(created=100, expires=2000), now_ns=120
        )


def test_hypothesis_store_prunes_expired_entries_and_enforces_capacity():
    store = IntentHypothesisStore(max_hypotheses=1)
    first = hypothesis(intent_id="intent-1", expires=200)
    second = hypothesis(intent_id="intent-2", expires=500)
    assert store.submit(first, now_ns=120).status is HypothesisAdmissionStatus.ACCEPTED
    assert store.submit(second, now_ns=150).status is HypothesisAdmissionStatus.CAPACITY_REACHED
    assert store.prune(now_ns=200) == 1
    assert store.submit(second, now_ns=201).status is HypothesisAdmissionStatus.ACCEPTED
    assert store.get("intent-2", now_ns=500) is None
    assert store.size == 0


def test_hypothesis_parameters_are_deeply_immutable_and_json_finite():
    item = hypothesis(params={"scale": 0.5, "nested": {"values": [1, 2]}})
    with pytest.raises(TypeError):
        item.parameters["new"] = "value"
    with pytest.raises(TypeError):
        item.parameters["nested"]["new"] = "value"
    with pytest.raises(AttributeError):
        item.parameters["nested"]["values"].append(3)
    with pytest.raises(ValueError, match="non-finite"):
        hypothesis(params={"bad": float("nan")})


def test_hypothesis_mapping_rejects_unknown_fields_and_untrusted_schema():
    encoded = hypothesis().to_dict()
    encoded["authority"] = "granted"
    with pytest.raises(ValueError, match="fields mismatch"):
        IntentHypothesis.from_dict(encoded)

    encoded = hypothesis().to_dict()
    encoded["schema_version"] = "os.intent-hypothesis.v99"
    with pytest.raises(ValueError, match="schema_version"):
        IntentHypothesis.from_dict(encoded)


def test_hypothesis_rejects_actionless_proposed_status():
    item = hypothesis()
    with pytest.raises(ValueError, match="must identify an action"):
        IntentHypothesis(
            intent_id=item.intent_id,
            candidate_id=item.candidate_id,
            goal=item.goal,
            action=None,
            target_ref=None,
            parameters={},
            evidence_refs=item.evidence_refs,
            producer_layer=item.producer_layer,
            producer_component_id=item.producer_component_id,
            producer_version=item.producer_version,
            run_id=item.run_id,
            created_at_ns=item.created_at_ns,
            expires_at_ns=item.expires_at_ns,
            risk=item.risk,
            status=HypothesisStatus.PROPOSED,
            reason_codes=item.reason_codes,
        )
