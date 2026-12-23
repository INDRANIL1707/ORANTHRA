#!/usr/bin/env python3
"""Synthetic byte-integrity and open decision-template check; no measurements."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hardware.models.content_addressed_artifacts import verify_artifact_manifest
from hardware.models.acceptance_decision import evaluate_acceptance_decision
def main():
 manifest=json.loads((ROOT/"experiments/v0.6/artifact_manifest_fixture.v0.6.4.json").read_text())
 ms=json.loads((ROOT/"hardware/schemas/evidence_artifact_manifest.v0.6.4.schema.json").read_text())
 decision=json.loads((ROOT/"experiments/v0.6/acceptance_decision_template.v0.6.4.json").read_text())
 ds=json.loads((ROOT/"hardware/schemas/acceptance_decision.v0.6.4.schema.json").read_text())
 import jsonschema
 for data,schema in ((manifest,ms),(decision,ds)):
  errs=list(jsonschema.Draft202012Validator(schema).iter_errors(data))
  if errs:raise SystemExit("schema validation failed: "+"; ".join(e.message for e in errs))
 integrity=verify_artifact_manifest(ROOT,manifest);outcome=evaluate_acceptance_decision(decision,integrity)
 ok=integrity["status"]=="ALL_VERIFIED" and outcome["decision_outcome"]=="OPEN_UNAPPROVED_REQUIREMENT"
 report={"status":"PASS" if ok else "FAIL","experiment_id":"EXP-V064-ARTIFACT-INTEGRITY-001","evidence_class":"SYNTHETIC_SOFTWARE_FIXTURE","physical_measurements_performed":False,"artifact_integrity":integrity,"acceptance_decision_result":outcome,"decision_effect_on_matrix":"NONE","production_or_safety_release_authorized":False,"interpretation":"PASS validates the synthetic file hash and open-gate behavior only; no product/safety conclusion is implied."}
 out=ROOT/"artifacts/v0.6/evidence_integrity_fixture.v0.6.4.json";out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
 print(json.dumps({"status":report["status"],"artifact_integrity":integrity["status"],"decision_outcome":outcome["decision_outcome"],"matrix_closure_effect":"NONE","production_or_safety_release_authorized":False},indent=2))
 return 0 if ok else 1
if __name__=="__main__":raise SystemExit(main())
