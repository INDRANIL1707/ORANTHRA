#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="${ORANTHRA_REPO_ROOT:-$(cd "$(dirname "$BASH_SOURCE")/../.." && pwd)}"
ARTIFACTS="${ORANTHRA_ARTIFACT_DIR:-$ROOT/artifacts/euroc_vio}"
EUROC_SEQUENCE_ROOT="${EUROC_SEQUENCE_ROOT:-}"
ORB_TIMESTAMP_FILE="${ORB_EUROC_TIMESTAMP_FILE:-MH01.txt}"
BUILD_JOBS="${BUILD_JOBS:-4}"
IMAGE="${ORANTHRA_EUROC_IMAGE:-oranthra/spatial-validation-euroc:v0.25-pinned}"
FORCE_REBUILD="${FORCE_REBUILD_NATIVE_IMAGE:-0}"
LOG_DIR="$ARTIFACTS/logs"
NATIVE_OUT="$ARTIFACTS/native_euroc"

mkdir -p "$LOG_DIR" "$NATIVE_OUT"
cd "$ROOT"

[[ -n "$EUROC_SEQUENCE_ROOT" && -d "$EUROC_SEQUENCE_ROOT/mav0" ]] || { echo "Set EUROC_SEQUENCE_ROOT to an extracted EuRoC sequence root."; exit 41; }
[[ "$ORB_TIMESTAMP_FILE" == "$(basename "$ORB_TIMESTAMP_FILE")" && -n "$ORB_TIMESTAMP_FILE" ]] || { echo "ORB_EUROC_TIMESTAMP_FILE must be a filename, e.g. MH01.txt."; exit 42; }
command -v docker >/dev/null || { echo "Docker CLI is required."; exit 43; }

python3 "$ROOT/scripts/spatial_validation/verify_euroc_dataset.py" \
  --sequence-root "$EUROC_SEQUENCE_ROOT" \
  --output "$ARTIFACTS/euroc_integrity.json" \
  > "$LOG_DIR/euroc-integrity.log"

if [[ "$FORCE_REBUILD" == "1" ]] || ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  docker build --pull --build-arg BUILD_JOBS="$BUILD_JOBS" \
    -f "$ROOT/toolchains/native/Dockerfile" -t "$IMAGE" "$ROOT" \
    2>&1 | tee "$LOG_DIR/native-docker-build.log"
fi
docker image inspect "$IMAGE" > "$ARTIFACTS/native_docker_image.json"
docker image inspect ros:noetic-ros-base-focal > "$ARTIFACTS/native_docker_base_image.json"
docker run --rm "$IMAGE" test -f "/opt/oranthra-native/src/ORB_SLAM3/Examples/Stereo-Inertial/EuRoC_TimeStamps/$ORB_TIMESTAMP_FILE" || { echo "Sequence-specific ORB timestamp file not found inside pinned image: $ORB_TIMESTAMP_FILE"; exit 47; }

docker run --rm \
  -v "$EUROC_SEQUENCE_ROOT:/data/euroc_sequence:ro" \
  -v "$NATIVE_OUT:/results/native_euroc" \
  "$IMAGE" \\
  bash -lc "source /opt/ros/noetic/setup.bash && python3 /opt/oranthra/scripts/run_native_euroc.py --sequence-root /data/euroc_sequence --orb-timestamps /opt/oranthra-native/src/ORB_SLAM3/Examples/Stereo-Inertial/EuRoC_TimeStamps/$ORB_TIMESTAMP_FILE --output /results/native_euroc --engines both" \
  2>&1 | tee "$LOG_DIR/native-euroc-run.log"

test -s "$NATIVE_OUT/euroc_run_manifest.json" || { echo "No euroc_run_manifest.json created."; exit 44; }
python3 - "$NATIVE_OUT/euroc_run_manifest.json" "$ARTIFACTS/native_docker_image.json" "$ARTIFACTS/native_docker_base_image.json" <<'PY'
import json,sys
run_path,image_path,base_path=sys.argv[1:]
data=json.load(open(run_path,encoding="utf-8"))
data["container_image_provenance"]=json.load(open(image_path,encoding="utf-8"))
data["container_base_image_provenance"]=json.load(open(base_path,encoding="utf-8"))
with open(run_path,"w",encoding="utf-8") as stream:
    json.dump(data,stream,indent=2,sort_keys=True,allow_nan=False);stream.write("\n")
PY
status="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["status"])' "$NATIVE_OUT/euroc_run_manifest.json")"
if [[ "$status" != "PASS" ]]; then echo "Native VIO status=$status; do not calculate metrics."; exit 45; fi

EVAL_PY="${VALIDATION_PYTHON:-}"
if [[ -z "$EVAL_PY" ]]; then
  VENV="$ARTIFACTS/eval-venv"
  python3 -m venv "$VENV"
  EVAL_PY="$VENV/bin/python"
  "$EVAL_PY" -m pip install --upgrade pip
  "$EVAL_PY" -m pip install -e "$ROOT[test]"
fi
"$EVAL_PY" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3,10) else "ORANTHRA host evaluator requires Python >=3.10")'
"$EVAL_PY" "$ROOT/scripts/spatial_validation/evaluate_native_euroc.py" \
  --native-output "$NATIVE_OUT" \
  --schema "$ROOT/schemas/trajectory_metrics_v1.schema.json" \
  --output "$NATIVE_OUT/euroc_metrics_v1.json" \
  2>&1 | tee "$LOG_DIR/euroc-metrics.log"

test -s "$NATIVE_OUT/euroc_metrics_v1.json"
echo "EuRoC native run and metrics saved under $NATIVE_OUT"
