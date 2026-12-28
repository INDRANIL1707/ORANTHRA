from __future__ import annotations
import pytest
torch=pytest.importorskip("torch")
from oranthra.os_layer import CommandAuthority,EventIngress,OranthraOSLayer
from oranthra.os_runtime import ORANTHRAOSRuntime
from oranthra.rt_jepa_wsm.model import RTJEPAWSM,RTJEPAWSMConfig
from oranthra.rt_jepa_wsm.model_governance import (
    EvidenceLevel,EvaluationEvidence,ModelArtifact,ModelGovernance,PromotionPolicy,
)
from oranthra.rt_jepa_wsm.runtime import RTJEPAWSMRuntime
from oranthra.rt_jepa_wsm.streaming import RTJEPAStreamingService

def test_os_rejects_stale_backend_after_model_promotion():
    active=ModelArtifact("oranthra.rt-jepa-wsm","0.1","1"*64,"a"*64,"b"*40,0,
                         ("permission:dataset",),"c"*64)
    candidate=ModelArtifact("oranthra.rt-jepa-wsm","0.2","2"*64,"a"*64,"d"*40,10,
                            ("permission:dataset",),"e"*64)
    governance=ModelGovernance(active); governance.register_candidate("candidate",candidate)
    evidence=EvaluationEvidence(
        evaluation_id="eval",candidate_sha256=candidate.checkpoint_sha256,
        baseline_sha256=active.checkpoint_sha256,evidence_level=EvidenceLevel.PARTICIPANT_HELD_OUT,
        split_manifest_sha256="f"*64,dataset_permission_refs=("permission:dataset",),
        metrics={"joint_nll":0.8,"latent_error":0.9,"ece":0.04,
                 "p95_latency_ms":9.0,"energy_mj_per_prediction":0.9,
                 "false_activation_per_hour":0.0},
        baseline_metrics={"joint_nll":1.0,"latent_error":1.0,"ece":0.04,
                          "p95_latency_ms":9.0,"energy_mj_per_prediction":1.0,
                          "false_activation_per_hour":0.0},
        sample_count=1000,completed_at_ns=20,result_manifest_sha256="9"*64)
    governance.attach_evaluation("candidate",evidence)
    model=RTJEPAWSM(RTJEPAWSMConfig(
        modality_dims={"vision":4},action_dim=2,quality_dim=4,time_feature_dim=2,
        latent_dim=8,memory_dim=8,width=16,max_horizons=2,
        observation_classes=4,successor_state_classes=4))
    predictive=RTJEPAWSMRuntime()
    service=RTJEPAStreamingService(model=model,runtime=predictive,
        feature_schema_ids={"vision":"vision.v1"},model_id=active.model_id,
        model_version=active.model_version,checkpoint_sha256=active.checkpoint_sha256)
    devices=type("DeviceRegistryStub",(),{"resolve":lambda *args,**kwargs:None})()
    layer=OranthraOSLayer(EventIngress(capacity=16),devices,CommandAuthority(audit_journal=None))
    runtime=ORANTHRAOSRuntime(os_layer=layer,predictive_runtime=predictive,
        streaming_wsm_service=service,model_governance=governance)
    runtime.promote_model_candidate("candidate",policy=PromotionPolicy(),
        reviewer_acceptance_ref="review:human",now_ns=30)
    with pytest.raises(RuntimeError,match="promoted model artifact"):
        runtime.advance_wsm_session("session",watermark_ns=100)
