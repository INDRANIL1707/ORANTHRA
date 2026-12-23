"""Guard-banded acceptance calculation; never closes the product matrix."""
from __future__ import annotations
import math,re
from collections.abc import Mapping
VERSION="0.6.4";GIT_ID=re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$");HASH=re.compile(r"^[0-9a-fA-F]{64}$")
MEASURED={"MEASURED_BENCH","MEASURED_USER_STUDY","INDEPENDENTLY_REPLICATED"}
def _finite(v,n):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(float(v)):raise ValueError(f"{n} must be a finite number")
    return float(v)
def _text(r,n):
    v=r.get(n)
    if not isinstance(v,str) or not v.strip():raise ValueError(f"{n} must be non-empty")
    return v.strip()
def evaluate_acceptance_decision(r,artifact_verification):
    if not isinstance(r,Mapping):raise ValueError("decision record must be an object")
    if r.get("schema_version")!=VERSION:raise ValueError(f"schema_version must be {VERSION}")
    did,rid,tid=(_text(r,n) for n in ("decision_id","requirement_id","test_id"))
    def opened(o,issues):return {"schema_version":VERSION,"decision_id":did,"requirement_id":rid,"test_id":tid,"decision_outcome":o,"measurement_interval":None,"issues":issues,"matrix_closure_effect":"NONE","production_or_safety_release_authorized":False,"independent_review_required":True}
    if r.get("requirement_status")!="APPROVED":return opened("OPEN_UNAPPROVED_REQUIREMENT",["approved requirement and rule required"])
    if not r.get("approval_ref") or not r.get("owner_role"):return opened("OPEN_REQUIREMENT_PROVENANCE_MISSING",["approval reference and owner required"])
    if r.get("test_status")!="PASS":return opened("OPEN_TEST_NOT_PASSED",["test must be recorded PASS"])
    cls=r.get("evidence_class")
    if cls not in MEASURED:return opened("NOT_ELIGIBLE_EVIDENCE_CLASS",[f"evidence class {cls!r} is not measured/independent"])
    commit,cfg=r.get("source_commit"),r.get("configuration_sha256")
    if not isinstance(commit,str) or not GIT_ID.fullmatch(commit) or not isinstance(cfg,str) or not HASH.fullmatch(cfg):return opened("OPEN_PROVENANCE_INCOMPLETE",["valid source commit and configuration hash required"])
    if not isinstance(artifact_verification,Mapping):return opened("OPEN_ARTIFACT_INTEGRITY",["verification record missing"])
    ids=r.get("artifact_ids")
    if not isinstance(ids,list) or not ids:return opened("OPEN_ARTIFACTS_MISSING",["raw/result artifact IDs required"])
    verified={str(x.get("artifact_id")):x for x in artifact_verification.get("results",[]) if isinstance(x,Mapping)}
    bad=[x for x in ids if x not in verified or verified[x].get("status")!="VERIFIED"]
    if bad:return opened("OPEN_ARTIFACT_INTEGRITY",["unverified artifact IDs: "+", ".join(str(x) for x in bad)])
    primary=r.get("primary_artifact_id")
    if not isinstance(primary,str) or primary not in ids:return opened("OPEN_PRIMARY_ARTIFACT_MISSING",["primary artifact must be listed"])
    classes={x:verified[x].get("evidence_class") for x in ids}
    if any(c not in MEASURED for c in classes.values()) or classes.get(primary)!=cls:return opened("OPEN_ARTIFACT_EVIDENCE_CLASS",["all result artifacts must be measured/independent and primary class must match"])
    for n in ("instrument_ref","calibration_ref","uncertainty_budget_ref","decision_rule_ref","measurement_method_ref","unit"):
        if not isinstance(r.get(n),str) or not r[n].strip():return opened("OPEN_METROLOGY_PROVENANCE_MISSING",[f"{n} required"])
    author,reviewer=r.get("author_id"),r.get("reviewer_id")
    if not isinstance(author,str) or not author.strip() or not isinstance(reviewer,str) or not reviewer.strip():return opened("OPEN_INDEPENDENT_REVIEW_MISSING",["author and reviewer required"])
    if author==reviewer:return opened("OPEN_NOT_INDEPENDENTLY_REVIEWED",["author and reviewer must differ"])
    if not r.get("review_ref"):return opened("OPEN_INDEPENDENT_REVIEW_MISSING",["review reference required"])
    if cls=="MEASURED_USER_STUDY" and not r.get("governance_ref"):return opened("OPEN_GOVERNANCE_MISSING",["user-study governance/consent reference required"])
    m=r.get("measurement")
    if not isinstance(m,Mapping):return opened("OPEN_MEASUREMENT_MISSING",["measurement object required"])
    x,u=_finite(m.get("value"),"measurement.value"),_finite(m.get("expanded_uncertainty"),"measurement.expanded_uncertainty")
    if u<0:raise ValueError("measurement.expanded_uncertainty must be non-negative")
    if m.get("unit")!=r.get("unit"):return opened("OPEN_UNIT_MISMATCH",["measurement and decision units differ"])
    interp=m.get("uncertainty_interpretation")
    if interp not in {"COVERAGE_INTERVAL","CONSERVATIVE_ABSOLUTE_BOUND"}:return opened("OPEN_UNCERTAINTY_INTERPRETATION_MISSING",["uncertainty interpretation required"])
    rule=r.get("decision_rule")
    if not isinstance(rule,Mapping):return opened("OPEN_DECISION_RULE_MISSING",["decision rule required"])
    op=rule.get("operator")
    if op=="UPPER_LIMIT":
        h=_finite(rule.get("upper_limit"),"upper_limit");passed=x+u<=h;failed=x-u>h
    elif op=="LOWER_LIMIT":
        l=_finite(rule.get("lower_limit"),"lower_limit");passed=x-u>=l;failed=x+u<l
    elif op=="WITHIN_INTERVAL":
        l,h=_finite(rule.get("lower_limit"),"lower_limit"),_finite(rule.get("upper_limit"),"upper_limit")
        if l>h:raise ValueError("decision lower limit must not exceed upper limit")
        passed=x-u>=l and x+u<=h;failed=x+u<l or x-u>h
    else:raise ValueError("decision operator must be UPPER_LIMIT, LOWER_LIMIT or WITHIN_INTERVAL")
    out="PASS_WITH_GUARD_BAND" if passed else "FAIL_OUTSIDE_LIMIT" if failed else "INDETERMINATE_UNCERTAINTY_OVERLAP"
    return {"schema_version":VERSION,"decision_id":did,"requirement_id":rid,"test_id":tid,"decision_outcome":out,"measurement_interval":{"lower":x-u,"upper":x+u,"unit":r["unit"],"interpretation":interp},"applied_rule":dict(rule),"source_commit":commit,"configuration_sha256":cfg.lower(),"artifact_ids":list(ids),"primary_artifact_id":primary,"instrument_ref":r["instrument_ref"],"calibration_ref":r["calibration_ref"],"uncertainty_budget_ref":r["uncertainty_budget_ref"],"decision_rule_ref":r["decision_rule_ref"],"review_ref":r["review_ref"],"issues":[] if passed or failed else ["uncertainty interval overlaps limit"],"matrix_closure_effect":"NONE","production_or_safety_release_authorized":False,"independent_review_required":True,"note":"Guard-banded calculation only; evidence validity and matrix closure require separate review."}
