import pytest
from oranthra.coupling import *
def make_e(eid="e1",t=100):
 return Evidence(eid,Component.BODY,"wrist","semg",t,5,"clock-1","cal-1",0.9,EvidenceKind.MEASURED,"synthetic://e","a"*64)
def make_h(hid="h1",supersedes=None):
 return Hypothesis(hid,Component.TASK,"grasp",InferenceStage.DIRECT_DECODE,0.8,(("none",0.2),),("e1",),110,200,"nira-1",supersedes)
def ch(cid,**kw):
 d=dict(modality="visual",available=True,reliability=0.95,information_capacity=5,latency_ms=80,energy_mj=2,interruption_cost=0.1,privacy_cost=0.1,supports_confirmation=False,usable_when_busy=False); d.update(kw)
 return Channel(cid,**d)
def req(consequence=Consequence.LOW_REVERSIBLE,**kw):
 d=dict(task_id="t1",required_information=1,deadline_ms=150,minimum_reliability=0.8,maximum_interruption=0.5,maximum_privacy_cost=0.5,consequence=consequence); d.update(kw)
 return Request(**d)
def test_ledger_keeps_evidence_and_hypothesis_separate():
 l=CouplingLedger(); l.append_evidence(make_e()); l.append_hypothesis(make_h()); l.advance(150)
 s=l.snapshot(); assert len(s.evidence)==1 and len(s.hypotheses)==1
def test_hypothesis_requires_evidence_and_ids_are_unique():
 l=CouplingLedger()
 with pytest.raises(ValueError,match="missing evidence"): l.append_hypothesis(make_h())
 l.append_evidence(make_e())
 with pytest.raises(ValueError,match="duplicate"): l.append_evidence(make_e())
def test_watermark_monotonic_and_late_evidence_rejected():
 l=CouplingLedger(); l.advance(1000)
 with pytest.raises(ValueError): l.advance(999)
 with pytest.raises(ValueError,match="behind"): l.append_evidence(make_e(t=100))
def test_hypothesis_revision_supersedes_prior_without_erasing_it():
 l=CouplingLedger(); l.append_evidence(make_e()); l.append_hypothesis(make_h())
 l.append_hypothesis(Hypothesis("h2",Component.TASK,"reach",InferenceStage.CONTEXT_CONDITIONED,0.7,(("none",0.3),),("e1",),120,220,"iipe-1","h1"))
 assert l.hypotheses["h1"].status is HypothesisStatus.SUPERSEDED
 l.advance(150); assert [h.hypothesis_id for h in l.snapshot().hypotheses]==["h2"]
def test_snapshot_excludes_expired_and_future_records():
 l=CouplingLedger(); l.append_evidence(make_e()); l.append_hypothesis(make_h()); l.advance(250)
 assert l.snapshot().hypotheses==()
def test_high_consequence_requires_confirmation_not_execution():
 p=compile_interaction(req(Consequence.HIGH),[ch("haptic",supports_confirmation=True)])
 assert p.action is Action.ASK_CONFIRMATION and p.channel_id=="haptic"
def test_high_consequence_defers_without_confirmation_channel():
 p=compile_interaction(req(Consequence.HIGH),[ch("screen")]); assert p.action is Action.DEFER
def test_channels_rejected_for_hard_constraints():
 p=compile_interaction(req(),[ch("offline",available=False),ch("late",latency_ms=500),ch("private",privacy_cost=0.9)])
 assert p.action is Action.NO_OP and dict(p.rejected)=={"late":"deadline_missed","offline":"unavailable","private":"privacy_cost_exceeded"}
def test_compiler_selects_least_cost_feasible_channel():
 p=compile_interaction(req(),[ch("screen",latency_ms=100,interruption_cost=0.3),ch("wrist",modality="haptic",latency_ms=30,interruption_cost=0.05)])
 assert p.channel_id=="wrist"
def test_attention_constraint_requires_channel_valid_when_busy():
 p=compile_interaction(req(attention_busy=True),[ch("screen"),ch("haptic",usable_when_busy=True)])
 assert p.channel_id=="haptic" and ("screen","attention_conflict") in p.rejected
def test_task_capsule_is_versioned_and_validates_progress():
 t=TaskCapsule("t1","capsule-v1","inspect motor",("complete inspection",),0.4,("e1",),("step0",),("machine.inspect",),("cap-read",),"receipt1",2,100)
 assert t.state_version==2
 with pytest.raises(ValueError): TaskCapsule("t","v1","g",(),1.2,(),(),(),(),None,1,0)
def test_invalid_evidence_digest_and_hypothesis_probability_rejected():
 with pytest.raises(ValueError): Evidence("e",Component.BODY,"s","eeg",1,0,"clock","cal",0.8,EvidenceKind.MEASURED,"r","bad")
 with pytest.raises(ValueError): Hypothesis("h",Component.TASK,"x",InferenceStage.PREDICTED,1.2,(),("e",),1,2,"m")
