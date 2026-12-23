#!/usr/bin/env python3
"""Validate and evaluate the proposed P0 product verification matrix."""
from __future__ import annotations
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hardware.models.verification_gate import evaluate_verification_matrix
MATRIX=ROOT/"experiments/v0.6/verification_matrix_baseline.v0.6.3.json"
SCHEMA=ROOT/"hardware/schemas/product_verification_matrix.v0.6.3.schema.json"
OUT=ROOT/"artifacts/v0.6/verification_gate_baseline.v0.6.3.json"
def main() -> int:
    matrix=json.loads(MATRIX.read_text(encoding="utf-8")); schema=json.loads(SCHEMA.read_text(encoding="utf-8"))
    try: import jsonschema
    except ImportError as exc: raise SystemExit("jsonschema is required; install requirements-hardware.txt") from exc
    errors=sorted(jsonschema.Draft202012Validator(schema).iter_errors(matrix),key=lambda e:list(e.path))
    if errors:
        report={"input_status":"INVALID","schema_errors":[{"path":"/".join(str(p) for p in e.path),"message":e.message} for e in errors]}
        OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(report,indent=2)); return 1
    result=evaluate_verification_matrix(matrix); result["input_status"]="VALID"
    result["gate_open_is_expected"]=result["overall_status"]=="OPEN"
    result["interpretation"]="The baseline is intentionally open: all requirements are proposed and all physical tests are planned. Successful script execution validates the gate evaluator and input schema, not product readiness."
    OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"input_status":result["input_status"],"overall_status":result["overall_status"],"requirements_active":result["requirements_active"],"requirements_closed_for_review":result["requirements_closed_for_review"],"issue_count":len(result["issues"]),"physical_release_authorized":result["production_or_safety_release_authorized"],"output":str(OUT.relative_to(ROOT))},indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
