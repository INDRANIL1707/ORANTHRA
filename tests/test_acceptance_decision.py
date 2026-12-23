from __future__ import annotations
import pytest
from hardware.models.acceptance_decision import evaluate_acceptance_decision
COMMIT="639d30027616ccab0173e2a6178dd9f0b0ab5166ce65b276e964ca68f0aaa520"
VERIFIED={"results":[{"artifact_id":"RAW-1","status":"VERIFIED","evidence_class":"MEASURED_BENCH"}]}
def rec(op="UPPER_LIMIT",x=4,u=.2,lim=5,cls="MEASURED_BENCH"):
 rule={"rule_id":"RULE-1","operator":op}
 if op=="UPPER_LIMIT":rule["upper_limit"]=lim
 elif op=="LOWER_LIMIT":rule["lower_limit"]=lim
 else:rule.update({"lower_limit":1,"upper_limit":5})
 return {"schema_version":"0.6.4","decision_id":"OR-DEC-T1","requirement_id":"OPT-001","requirement_status":"APPROVED","approval_ref":"ADR-1","owner_role":"owner","test_id":"OR-TST-OPTICAL","test_status":"PASS","evidence_class":cls,"source_commit":COMMIT,"configuration_sha256":"a"*64,"artifact_ids":["RAW-1"],"primary_artifact_id":"RAW-1","instrument_ref":"INST-1","calibration_ref":"CAL-1","uncertainty_budget_ref":"U-1","decision_rule_ref":"RULE-1","measurement_method_ref":"METHOD-1","unit":"mm","author_id":"author","reviewer_id":"reviewer","review_ref":"REVIEW-1","governance_ref":None,"decision_rule":rule,"measurement":{"value":x,"expanded_uncertainty":u,"unit":"mm","uncertainty_interpretation":"COVERAGE_INTERVAL"}}
def out(r,v=VERIFIED):return evaluate_acceptance_decision(r,v)["decision_outcome"]
def test_upper_guard_band():
 assert out(rec(x=4,u=.2,lim=5))=="PASS_WITH_GUARD_BAND"
 assert out(rec(x=6,u=.2,lim=5))=="FAIL_OUTSIDE_LIMIT"
 assert out(rec(x=4.9,u=.2,lim=5))=="INDETERMINATE_UNCERTAINTY_OVERLAP"
def test_lower_guard_band():
 assert out(rec("LOWER_LIMIT",4,.2,3))=="PASS_WITH_GUARD_BAND"
 assert out(rec("LOWER_LIMIT",2,.2,3))=="FAIL_OUTSIDE_LIMIT"
 assert out(rec("LOWER_LIMIT",3,.2,3))=="INDETERMINATE_UNCERTAINTY_OVERLAP"
def test_interval_guard_band():
 assert out(rec("WITHIN_INTERVAL",3,.2))=="PASS_WITH_GUARD_BAND"
 assert out(rec("WITHIN_INTERVAL",6,.2))=="FAIL_OUTSIDE_LIMIT"
 assert out(rec("WITHIN_INTERVAL",5,.2))=="INDETERMINATE_UNCERTAINTY_OVERLAP"
def test_unapproved_or_planned_open():
 r=rec();r["requirement_status"]="PROPOSED";assert out(r)=="OPEN_UNAPPROVED_REQUIREMENT"
 r=rec();r["test_status"]="PLANNED";assert out(r)=="OPEN_TEST_NOT_PASSED"
def test_synthetic_record_ineligible():assert out(rec(cls="SYNTHETIC"))=="NOT_ELIGIBLE_EVIDENCE_CLASS"
def test_artifact_class_matching_required():
 v={"results":[{"artifact_id":"RAW-1","status":"VERIFIED","evidence_class":"SYNTHETIC"}]}
 assert out(rec(),v)=="OPEN_ARTIFACT_EVIDENCE_CLASS"
def test_invalid_artifact_open():
 assert out(rec(),{"results":[{"artifact_id":"RAW-1","status":"HASH_MISMATCH","evidence_class":"MEASURED_BENCH"}]})=="OPEN_ARTIFACT_INTEGRITY"
def test_reviewer_must_differ():
 r=rec();r["reviewer_id"]="author";assert out(r)=="OPEN_NOT_INDEPENDENTLY_REVIEWED"
def test_units_match():
 r=rec();r["measurement"]["unit"]="cd/m2";assert out(r)=="OPEN_UNIT_MISMATCH"
def test_calibration_required():
 r=rec();r["calibration_ref"]=None;assert out(r)=="OPEN_METROLOGY_PROVENANCE_MISSING"
def test_user_study_governance():
 r=rec(cls="MEASURED_USER_STUDY");v={"results":[{"artifact_id":"RAW-1","status":"VERIFIED","evidence_class":"MEASURED_USER_STUDY"}]}
 assert out(r,v)=="OPEN_GOVERNANCE_MISSING"
 r["governance_ref"]="GOV";assert out(r,v)=="PASS_WITH_GUARD_BAND"
def test_negative_uncertainty_rejected():
 r=rec();r["measurement"]["expanded_uncertainty"]=-1
 with pytest.raises(ValueError,match="non-negative"):evaluate_acceptance_decision(r,VERIFIED)
def test_invalid_interval_rejected():
 r=rec("WITHIN_INTERVAL");r["decision_rule"].update({"lower_limit":7,"upper_limit":5})
 with pytest.raises(ValueError,match="must not exceed"):evaluate_acceptance_decision(r,VERIFIED)
def test_nan_rejected():
 r=rec();r["measurement"]["value"]=float("nan")
 with pytest.raises(ValueError,match="finite number"):evaluate_acceptance_decision(r,VERIFIED)
def test_missing_verification_open():assert evaluate_acceptance_decision(rec(),None)["decision_outcome"]=="OPEN_ARTIFACT_INTEGRITY"
