#!/usr/bin/env bash
set -uo pipefail

ROOT="${ORANTHRA_REPO_ROOT:-$(cd "$(dirname "$BASH_SOURCE")/../.." && pwd)}"
ARTIFACTS="${ORANTHRA_ARTIFACT_DIR:-$ROOT/artifacts/spatial_validation}"
LOG_DIR="$ARTIFACTS/logs"
STEPS="$ARTIFACTS/steps.tsv"
VENV="$ARTIFACTS/validation-venv"
mkdir -p "$LOG_DIR" "$ARTIFACTS/wheels"
: > "$STEPS"
cd "$ROOT"

run_step() {
  local name="$1"
  shift
  local log="$LOG_DIR/${name}.log"
  local rc
  echo "===== STEP: $name ====="
  echo "Command: $*"
  if "$@" >"$log" 2>&1; then rc=0; else rc=$?; fi
  if [[ $rc -eq 0 ]]; then echo "PASS $name"; else echo "FAIL $name exit=$rc (see $log)"; fi
  printf '%s\t%s\t%s\t%s\n' "$name" "$rc" "$([[ $rc -eq 0 ]] && echo PASS || echo FAIL)" "$log" >> "$STEPS"
  return 0
}

BASE_PYTHON="${VALIDATION_PYTHON:-python3}"
run_step create_validation_venv "$BASE_PYTHON" -m venv "$VENV"
PY="$VENV/bin/python"
if [[ ! -x "$PY" ]]; then echo "ERROR: isolated validation Python was not created at $PY"; exit 2; fi

run_step preflight "$PY" scripts/spatial_validation/preflight.py --repo-root "$ROOT" --output "$ARTIFACTS/preflight.json"
if [[ -n "${KITTI_ROOT:-}" ]]; then
  run_step preflight_with_kitti "$PY" scripts/spatial_validation/preflight.py --repo-root "$ROOT" --kitti-root "$KITTI_ROOT" --output "$ARTIFACTS/preflight.json"
fi
run_step install_validation_dependencies "$PY" -m pip install --upgrade pip setuptools wheel build
run_step install_sdk_extras "$PY" -m pip install -e '.[test,openusd]'
run_step compile_source "$PY" -m compileall -q src tests examples scripts/spatial_validation
run_step full_repository_tests env PYTHONPATH=src "$PY" -m pytest -q
run_step live_openusd_integration env PYTHONPATH=src "$PY" scripts/spatial_validation/verify_openusd.py --fixture tests/fixtures/spatial_scene_minimal_v1.usda --output "$ARTIFACTS/openusd_result.json"
run_step synthetic_se3_sim3_experiment env PYTHONPATH=src "$PY" examples/spatial_sdk_synthetic_experiment.py --output "$ARTIFACTS/trajectory_eval_synthetic_v1.json"
run_step build_wheel "$PY" -m build --wheel --no-isolation --outdir "$ARTIFACTS/wheels"

wheel="$(find "$ARTIFACTS/wheels" -maxdepth 1 -type f -name '*.whl' -print -quit)"
if [[ -n "$wheel" ]]; then
  run_step installed_wheel_validation "$PY" scripts/spatial_validation/verify_installed_wheel.py --wheel "$wheel" --repo-root "$ROOT" --output-dir "$ARTIFACTS/installed_wheel"
else
  echo "FAIL installed_wheel_validation: no wheel was produced"
  printf '%s\t%s\t%s\t%s\n' installed_wheel_validation 2 FAIL "$LOG_DIR/installed_wheel_validation.log" >> "$STEPS"
fi

"$PY" - "$STEPS" "$ARTIFACTS/run_summary.json" <<'PY'
import csv, json, sys
from datetime import datetime, timezone
steps=[]
with open(sys.argv[1],newline="",encoding="utf-8") as stream:
    for row in csv.reader(stream,delimiter="\t"):
        if len(row)==4:
            steps.append({"name":row[0],"exit_code":int(row[1]),"status":row[2],"log":row[3]})
summary={
 "schema_version":"1.0",
 "created_utc":datetime.now(timezone.utc).isoformat(),
 "status":"PASS" if steps and all(s["status"]=="PASS" for s in steps) else "FAIL",
 "evidence_class":"isolated SDK source, live OpenUSD and wheel acceptance run",
 "steps":steps,
 "hosted_ci_status":"This local/self-hosted runner result does not claim GitHub-hosted Actions ran."
}
with open(sys.argv[2],"w",encoding="utf-8") as stream:
    json.dump(summary,stream,indent=2,sort_keys=True)
    stream.write("\n")
print(json.dumps({"status":summary["status"],"step_count":len(steps),"failures":[s["name"] for s in steps if s["status"]!="PASS"],"summary":sys.argv[2]},indent=2))
sys.exit(0 if summary["status"]=="PASS" else 1)
PY
