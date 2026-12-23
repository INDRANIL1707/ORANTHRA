#!/usr/bin/env python3
"""Synthetic test of the P0 evidence-linking adapter; not a measurement."""
from __future__ import annotations
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from hardware.models.verification_evidence_importer import import_p0_evidence_links
from hardware.models.verification_gate import evaluate_verification_matrix
MATRIX_PATH=ROOT/"experiments/v0.6/verification_matrix_baseline.v0.6.3.json"
MANIFEST_PATH=ROOT/"experiments/v0.6/verification_import_fixture.p0.v0.6.3.json"
MATRIX_SCHEMA_PATH=ROOT/"hardware/schemas/product_verification_matrix.v0.6.3.schema.json"
P0_SCHEMA_PATH=ROOT/"hardware/schemas/p0_bench_trace_manifest.v0.6.2.schema.json"
OUT=ROOT/"artifacts/v0.6/verification_evidence_importer_fixture.v0.6.3.json"

def main()->int:
    matrix=json.loads(MATRIX_PATH.read_text(encoding="utf-8")); manifest=json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    matrix_schema=json.loads(MATRIX_SCHEMA_PATH.read_text(encoding="utf-8"))
    try: import jsonschema
    except ImportError as exc: raise SystemExit("jsonschema is required; install requirements-hardware.txt") from exc
    errors=sorted(jsonschema.Draft202012Validator(matrix_schema).iter_errors(matrix),key=lambda e:list(e.path))
    if errors: raise SystemExit("verification matrix fails schema: "+"; ".join(e.message for e in errors))
    if P0_SCHEMA_PATH.exists():
        schema=json.loads(P0_SCHEMA_PATH.read_text(encoding="utf-8"))
        errors=sorted(jsonschema.Draft202012Validator(schema).iter_errors(manifest),key=lambda e:list(e.path))
        if errors: raise SystemExit("P0 fixture fails upstream schema: "+"; ".join(e.message for e in errors))
        schema_status="VALIDATED_AGAINST_UPSTREAM_V0_6_2_SCHEMA"
    else:
        required={"schema_version","run_id","run_status","evidence_class","profile_id","task","configuration","environment","instruments","timebase","measurement_procedures","artifacts","review_state"}
        missing=sorted(required-set(manifest))
        if missing: raise SystemExit("P0 fixture missing fields: "+", ".join(missing))
        schema_status="UPSTREAM_SCHEMA_NOT_PRESENT_IN_LOCAL_ARCHIVE; CORE_STRUCTURE_ONLY"
    original=copy.deepcopy(matrix)
    rate_fixture={"screen_status":"CONDITIONAL_RATE_FEASIBLE_ASSUMPTIONS","evidence_complete":False,"unmodeled_resources":["THERMAL_ZONE"],"claims":["synthetic fixture only; no product rate or deadline conclusion"]}
    imported=import_p0_evidence_links(matrix,manifest,source_commit=matrix["baseline_commit"],admission_report=rate_fixture)
    gate=evaluate_verification_matrix(imported["result_matrix"])
    before={t["test_id"]:(t["test_status"],t["evidence_class"]) for t in original["tests"]}
    after={t["test_id"]:(t["test_status"],t["evidence_class"]) for t in imported["result_matrix"]["tests"]}
    unchanged=before==after and imported["all_tests_preserved"]
    summary={"status":"PASS" if unchanged and gate["overall_status"]=="OPEN" else "FAIL","experiment_id":"EXP-V063-EVIDENCE-IMPORTER-001","evidence_class":"SYNTHETIC_SOFTWARE_FIXTURE","physical_measurements_performed":False,"p0_manifest_schema_status":schema_status,"tests_and_evidence_classes_preserved":unchanged,"resulting_gate_status":gate["overall_status"],"requirements_active":gate["requirements_active"],"requirements_closed_for_review":gate["requirements_closed_for_review"],"production_or_safety_release_authorized":gate["production_or_safety_release_authorized"],"importer":imported,"gate_summary":{"overall_status":gate["overall_status"],"issues_count":len(gate["issues"]),"requirements_closed_for_review":gate["requirements_closed_for_review"],"production_or_safety_release_authorized":gate["production_or_safety_release_authorized"]},"interpretation":"PASS means only that the synthetic provenance linker preserved test status/evidence class and left the gate OPEN. It does not validate instruments, test execution, measurement truth, product performance, deadlines or safety."}
    OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({k:summary[k] for k in ("status","experiment_id","evidence_class","p0_manifest_schema_status","tests_and_evidence_classes_preserved","resulting_gate_status","requirements_active","requirements_closed_for_review","production_or_safety_release_authorized")},indent=2))
    return 0 if summary["status"]=="PASS" else 1
if __name__=="__main__": raise SystemExit(main())
