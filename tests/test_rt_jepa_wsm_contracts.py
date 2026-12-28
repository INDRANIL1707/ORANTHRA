from __future__ import annotations
import math
import pytest

from oranthra.rt_jepa_wsm.contracts import (
    ActionKind, ActionRecord, CanonicalSourceKind, CanonicalWorldStateStore,
    CanonicalWorldUpdate, HorizonForecast, JointCategoricalLaw, Modality,
    ObservationKind, ObservationPacket, ObservedOutcome, PredictionKind,
    PredictionLedger, PredictionRecord, QualityValue, score_joint_outcome,
)


def packet(sequence=0, event_time=100, epoch="clock-1", event_id="obs-1"):
    return ObservationPacket(
        event_id=event_id, episode_id="ep-1", stream_id="gaze-1", source_id="ois-1",
        sequence=sequence, modality=Modality.GAZE, source_clock_domain="device-clock",
        source_epoch=epoch, event_time_ns=event_time, timestamp_uncertainty_ns=5,
        arrival_time_ns=event_time+10, observation_kind=ObservationKind.MEASURED,
        feature_schema_id="gaze.features.v1", feature_values=(0.1,0.2),
        feature_mask=(True,True), quality_metrics=(QualityValue("valid_fraction",0.99,"ratio"),),
        calibration_ref="cal-1", provenance_ref="prov:1", payload_ref="protected:1",
    )


def update(update_id="u1", version_vector=(0.1,0.2), event_time=100):
    return CanonicalWorldUpdate(
        update_id=update_id, subject_id="world:1", state_vector=version_vector,
        event_time_ns=event_time, source_kind=CanonicalSourceKind.DIRECT_OBSERVATION,
        evidence_refs=("evidence:1",), calibration_refs=("cal-1",), topology_epoch=1,
    )


def prediction():
    law=JointCategoricalLaw(
        observation_classes=("left","right"),
        successor_state_classes=("still","moving"),
        probabilities=(0.5,0.0,0.0,0.5),
    )
    return PredictionRecord(
        prediction_id="p1",model_id="rt-jepa",model_version="0.1",
        checkpoint_sha256="a"*64,episode_id="ep-1",subject_id="world:1",
        canonical_state_version=1,topology_epoch=1,generated_at_ns=100,
        valid_until_ns=1_000_000,context_evidence_refs=("evidence:1",),
        action_condition_refs=("candidate-action:1",),
        horizons=(HorizonForecast(10,(0.1,0.2),(0.1,0.1),law),),
        prediction_kind=PredictionKind.JOINT_OUTCOME,
    )


def test_canonical_store_accepts_only_evidence_backed_update_objects():
    store=CanonicalWorldStateStore()
    state=store.apply(update(),expected_version=0)
    assert state.version==1
    with pytest.raises(ValueError,match="CanonicalWorldUpdate"):
        store.apply(prediction(),expected_version=1)


def test_canonical_store_requires_compare_and_swap_and_monotonic_event_time():
    store=CanonicalWorldStateStore()
    store.apply(update(),expected_version=0)
    with pytest.raises(RuntimeError,match="version conflict"):
        store.apply(update("u2",(0.2,0.3),110),expected_version=0)
    with pytest.raises(ValueError,match="move backwards"):
        store.apply(update("u3",(0.2,0.3),90),expected_version=1)


def test_executed_action_requires_provider_receipt_and_time():
    with pytest.raises(ValueError,match="execution_receipt_ref"):
        ActionRecord("a1","ep-1",1,ActionKind.EXECUTED,"action.v1",(0.1,0.2),100,200)
    actual=ActionRecord(
        "a2","ep-1",2,ActionKind.EXECUTED,"action.v1",(0.1,0.2),100,200,
        execution_receipt_ref="receipt:2",executed_at_ns=110,
    )
    assert actual.executed_at_ns==110


def test_joint_law_preserves_dependence_that_factorized_marginals_remove():
    law=prediction().horizons[0].joint_outcome
    assert law.observation_marginal()==pytest.approx((0.5,0.5))
    assert law.successor_marginal()==pytest.approx((0.5,0.5))
    assert law.probability("left","moving")==0.0
    assert law.product_of_marginals_probability("left","moving")==pytest.approx(0.25)


def test_joint_outcome_scoring_compares_to_factorized_null():
    p=prediction()
    outcome=ObservedOutcome(
        "o1","p1",10,"left","still",110,("measured:1",),
        CanonicalSourceKind.DIRECT_OBSERVATION,
    )
    score=score_joint_outcome(p,outcome)
    assert score.joint_nll==pytest.approx(math.log(2))
    assert score.factorized_null_nll==pytest.approx(math.log(4))
    assert score.log_score_gain_over_factorized==pytest.approx(math.log(2))


def test_joint_scoring_rejects_outcome_before_forecast_horizon():
    p=prediction()
    outcome=ObservedOutcome("o1","p1",10,"left","still",105,("measured:1",),
                            CanonicalSourceKind.DIRECT_OBSERVATION)
    with pytest.raises(ValueError,match="precedes"):
        PredictionLedger().append(p)
        ledger=PredictionLedger()
        ledger.append(p)
        ledger.score(outcome)


def test_prediction_may_be_passive_with_no_action_condition_refs():
    p=prediction()
    passive=PredictionRecord(
        prediction_id="p2",model_id=p.model_id,model_version=p.model_version,
        checkpoint_sha256=p.checkpoint_sha256,episode_id=p.episode_id,subject_id=p.subject_id,
        canonical_state_version=p.canonical_state_version,topology_epoch=p.topology_epoch,
        generated_at_ns=p.generated_at_ns,valid_until_ns=p.valid_until_ns,
        context_evidence_refs=p.context_evidence_refs,action_condition_refs=(),
        horizons=p.horizons,prediction_kind=p.prediction_kind,
    )
    assert passive.action_condition_refs==()


def test_observation_requires_quality_calibration_and_provenance():
    x=packet()
    assert x.modality is Modality.GAZE
    with pytest.raises(ValueError,match="feature_mask"):
        ObservationPacket(
            **{**x.__dict__,"feature_mask":(False,False)}
        )
