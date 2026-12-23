#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="${ORANTHRA_REPO_ROOT:-$(cd "$(dirname "$BASH_SOURCE")/../.." && pwd)}"
ARTIFACTS="${ORANTHRA_ARTIFACT_DIR:-$ROOT/artifacts/spatial_validation}"
KITTI_ROOT="${KITTI_ROOT:-}"
BUILD_JOBS="${BUILD_JOBS:-4}"
SEQUENCE="${KITTI_SEQUENCE:-00}"
IMAGE="${ORANTHRA_SPATIAL_IMAGE:-oranthra/spatial-validation:v0.24-pinned}"
FORCE_REBUILD="${FORCE_REBUILD_NATIVE_IMAGE:-0}"
LOG_DIR="$ARTIFACTS/logs"
NATIVE_OUT="$ARTIFACTS/native_kitti"
mkdir -p "$LOG_DIR" "$NATIVE_OUT"
cd "$ROOT"

[[ -n "$KITTI_ROOT" && -d "$KITTI_ROOT" ]] || { echo "Set KITTI_ROOT to KITTI Odometry dataset root."; exit 31; }
[[ -x "$(command -v docker)" ]] || { echo "Docker CLI is required."; exit 32; }
python3 "$ROOT/scripts/spatial_validation/verify_kitti_dataset.py" --kitti-root "$KITTI_ROOT" --sequence "$SEQUENCE" --output "$ARTIFACTS/dataset_integrity.json" > "$LOG_DIR/dataset_integrity_host.log"

if [[ "$FORCE_REBUILD" == "1" ]] || ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  docker build --pull --build-arg BUILD_JOBS="$BUILD_JOBS" -f "$ROOT/toolchains/native/Dockerfile" -t "$IMAGE" "$ROOT" 2>&1 | tee "$LOG_DIR/native-docker-build.log"
else
  echo "Using existing image $IMAGE; set FORCE_REBUILD_NATIVE_IMAGE=1 to rebuild."
fi

docker image inspect "$IMAGE" > "$ARTIFACTS/native_docker_image.json"
docker image inspect ros:noetic-ros-base-focal > "$ARTIFACTS/native_docker_base_image.json"
IMAGE_ID="$(docker image inspect --format='{{.Id}}' "$IMAGE")"
BASE_DIGESTS="$(docker image inspect --format='{{json .RepoDigests}}' ros:noetic-ros-base-focal)"
cat > "$ARTIFACTS/native_image_provenance.json" <<JSON
{
  "schema_version": "1.0",
  "image_tag": "$IMAGE",
  "image_id": "$IMAGE_ID",
  "base_image_tag": "ros:noetic-ros-base-focal",
  "base_image_repo_digests_json": $BASE_DIGESTS,
  "build_jobs": $BUILD_JOBS
}
JSON

docker run --rm \
  -v "$KITTI_ROOT:/data/kitti:ro" \
  -v "$NATIVE_OUT:/results/native_kitti" \
  "$IMAGE" \\
  bash -lc "source /opt/ros/noetic/setup.bash && python3 /opt/oranthra/scripts/run_native_kitti.py --kitti-root /data/kitti --sequence $SEQUENCE --output /results/native_kitti" \
  2>&1 | tee "$LOG_DIR/native-kitti-run.log"

test -s "$NATIVE_OUT/native_run_manifest.json" || { echo "Native run manifest missing; see logs."; exit 33; }
python3 - "$NATIVE_OUT/native_run_manifest.json" "$ARTIFACTS/native_image_provenance.json" <<'PY'
import json,sys
run_path,image_path=sys.argv[1:]
run=json.load(open(run_path,encoding="utf-8"))
image=json.load(open(image_path,encoding="utf-8"))
run["container_image_provenance"]=image
with open(run_path,"w",encoding="utf-8") as stream:
    json.dump(run,stream,indent=2,sort_keys=True,allow_nan=False);stream.write("\n")
PY

status="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["status"])' "$NATIVE_OUT/native_run_manifest.json")"
if [[ "$status" != "PASS" ]]; then echo "Native runner status=$status; preserving raw logs/results without computing metrics."; exit 34; fi

PYTHONPATH="$ROOT/src" python3 "$ROOT/scripts/spatial_validation/evaluate_native_kitti.py" \
  --native-output "$NATIVE_OUT" --schema "$ROOT/schemas/trajectory_metrics_v1.schema.json" \
  --output "$NATIVE_OUT/kitti_metrics_v1.json" 2>&1 | tee "$LOG_DIR/native-kitti-evaluation.log"

echo "NATIVE VALIDATION COMPLETE: $NATIVE_OUT"
