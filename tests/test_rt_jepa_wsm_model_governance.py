from __future__ import annotations
import pytest
from oranthra.rt_jepa_wsm.model_governance import (
    CandidateState,EvidenceLevel,EvaluationEvidence,ModelArtifact,
    ModelGovernance,PromotionPolicy,
)

def artifact(version,sha,trained=10):
    return ModelArtifact(
        model_id="oranthra.rt-jepa-wsm",model_version=version,
        checkpoint_sha256=sha*64,architecture_sha256="a"*64,
        source_commit="b"*40,trained_at_ns=trained,
        dataset_permission_refs=("dataset-permission:1",),
        training_run_manifest_sha256="c"*64,
    )

def evidence(candidate_sha,baseline_sha,level=EvidenceLevel.PARTICIPANT_HELD_OUT):
    return EvaluationEvidence(
        evaluation_id="eval-1",candidate_sha256=candidate_sha,
        baseline_sha256=baseline_sha,evidence_level=level,
        split_manifest_sha256="d"*64,dataset_permission_refs=("dataset-permission:1",),
        metrics={"joint_nll":0.80,"latent_error":0.90,"ece":0.051,
                 "p95_latency_ms":9.5,"energy_mj_per_prediction":0.9,
                 "false_activation_per_hour":0.0},
        baseline_metrics={"joint_nll":1.0,"latent_error":1.0,"ece":0.05,
                          "p95_latency_ms":9.0,"energy_mj_per_prediction":1.0,
                          "false_activation_per_hour":0.0},
        sample_count=500,completed_at_ns=50,result_manifest_sha256="e"*64,
    )

def test_synthetic_only_candidate_cannot_be_promoted():
    active=artifact("0.1","1"); candidate=artifact("0.2","2",trained=20)
    governance=ModelGovernance(active); governance.register_candidate("candidate-1",candidate)
    governance.attach_evaluation("candidate-1",evidence(candidate.checkpoint_sha256,
        active.checkpoint_sha256,EvidenceLevel.SYNTHETIC_ONLY))
    decision=governance.evaluate_promotion("candidate-1",
        policy=PromotionPolicy(minimum_sample_count=100),reviewer_acceptance_ref="review:human")
    assert not decision.accepted
    assert "evidence_level_below_promotion_threshold" in decision.reason_codes

def test_candidate_requires_exact_active_baseline_checkpoint():
    active=artifact("0.1","1"); candidate=artifact("0.2","2",trained=20)
    governance=ModelGovernance(active); governance.register_candidate("candidate-1",candidate)
    with pytest.raises(ValueError,match="baseline checkpoint"):
        governance.attach_evaluation("candidate-1",evidence(candidate.checkpoint_sha256,"f"*64))

def test_candidate_requires_reviewer_acceptance_and_metric_gates():
    active=artifact("0.1","1"); candidate=artifact("0.2","2",trained=20)
    governance=ModelGovernance(active); governance.register_candidate("candidate-1",candidate)
    governance.attach_evaluation("candidate-1",evidence(candidate.checkpoint_sha256,active.checkpoint_sha256))
    missing=governance.evaluate_promotion("candidate-1",policy=PromotionPolicy())
    assert not missing.accepted
    assert "explicit_reviewer_acceptance_required" in missing.reason_codes
    accepted=governance.evaluate_promotion("candidate-1",policy=PromotionPolicy(),
        reviewer_acceptance_ref="review:human-1")
    assert accepted.accepted

def test_promotion_and_rollback_are_explicit():
    active=artifact("0.1","1"); candidate=artifact("0.2","2",trained=20)
    governance=ModelGovernance(active); governance.register_candidate("candidate-1",candidate)
    governance.attach_evaluation("candidate-1",evidence(candidate.checkpoint_sha256,active.checkpoint_sha256))
    promoted=governance.promote("candidate-1",policy=PromotionPolicy(),
        reviewer_acceptance_ref="review:human-1",now_ns=100)
    assert promoted.artifact.checkpoint_sha256==candidate.checkpoint_sha256
    assert governance.candidate_state("candidate-1") is CandidateState.ACTIVE
    restored=governance.rollback(reviewer_acceptance_ref="review:rollback-1",now_ns=200)
    assert restored.artifact.checkpoint_sha256==active.checkpoint_sha256
    assert governance.candidate_state("candidate-1") is CandidateState.ROLLED_BACK
