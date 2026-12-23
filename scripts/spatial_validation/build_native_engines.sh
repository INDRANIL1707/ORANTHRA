#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="${ORANTHRA_NATIVE_ROOT:-/opt/oranthra-native}"
SRC="$ROOT/src"
LOG="$ROOT/logs"
BUILD="$ROOT/build"
JOBS="${BUILD_JOBS:-$(nproc)}"
CATKIN_WS="${CATKIN_WS:-/opt/catkin_ws}"
REPO_ORB="https://github.com/UZ-SLAMLab/ORB_SLAM3.git"
REPO_VINS="https://github.com/HKUST-Aerial-Robotics/VINS-Fusion.git"
REPO_PANGO="https://github.com/stevenlovegrove/Pangolin.git"
SHA_ORB="4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4"
SHA_VINS="be55a937a57436548ddfb1bd324bc1e9a9e828e0"
SHA_PANGO="dd801d244db3a8e27b7fe8020cd751404aa818fd"
PATCH="/opt/oranthra/toolchains/native/orb_slam3_headless.patch"
mkdir -p "$SRC" "$LOG" "$BUILD" "$CATKIN_WS/src"
exec > >(tee -a "$LOG/build-native.log") 2>&1
echo "[ORANTHRA] Native toolchain build starts $(date -u +%FT%TZ)"
echo "[ORANTHRA] BUILD_JOBS=$JOBS ROOT=$ROOT"

checkout_pinned() {
  local url="$1" dest="$2" sha="$3"
  if [[ ! -d "$dest/.git" ]]; then git clone --filter=blob:none "$url" "$dest"; fi
  git -C "$dest" fetch --no-tags origin "$sha"
  git -C "$dest" checkout --detach "$sha"
  git -C "$dest" submodule update --init --recursive
  local got
  got="$(git -C "$dest" rev-parse HEAD)"
  [[ "$got" == "$sha" ]] || { echo "ERROR: $dest expected $sha got $got" >&2; exit 21; }
  echo "[PINNED] $dest $got"
}
checkout_pinned "$REPO_PANGO" "$SRC/Pangolin" "$SHA_PANGO"
checkout_pinned "$REPO_ORB" "$SRC/ORB_SLAM3" "$SHA_ORB"
checkout_pinned "$REPO_VINS" "$SRC/VINS-Fusion" "$SHA_VINS"

if ! git -C "$SRC/ORB_SLAM3" diff --quiet -- Examples/Stereo/stereo_kitti.cc; then
  echo "ERROR: ORB-SLAM3 stereo_kitti.cc is already modified; use a clean pinned source." >&2
  exit 22
fi
git -C "$SRC/ORB_SLAM3" apply --check "$PATCH"
git -C "$SRC/ORB_SLAM3" apply "$PATCH"
PATCH_SHA="$(sha256sum "$PATCH" | awk '{print $1}')"

echo "[BUILD] Pangolin $SHA_PANGO"
cmake -S "$SRC/Pangolin" -B "$BUILD/pangolin" -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=/usr/local -DBUILD_PANGOLIN_PYTHON=OFF \
  -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF -DBUILD_TESTS=OFF
cmake --build "$BUILD/pangolin" --parallel "$JOBS"
cmake --install "$BUILD/pangolin"
ldconfig

echo "[BUILD] ORB-SLAM3 $SHA_ORB (headless patch sha256=$PATCH_SHA)"
if [[ ! -f "$SRC/ORB_SLAM3/Vocabulary/ORBvoc.txt" ]]; then
  tar -xf "$SRC/ORB_SLAM3/Vocabulary/ORBvoc.txt.tar.gz" -C "$SRC/ORB_SLAM3/Vocabulary"
fi
cmake -S "$SRC/ORB_SLAM3" -B "$BUILD/orb_slam3" -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=/usr/local
cmake --build "$BUILD/orb_slam3" --parallel "$JOBS"
ORB_BINARY="$(find "$SRC/ORB_SLAM3" "$BUILD/orb_slam3" -type f -name stereo_kitti -perm -111 -print -quit)"
[[ -n "$ORB_BINARY" && -x "$ORB_BINARY" ]] || { echo "ERROR: stereo_kitti executable missing after build" >&2; exit 23; }
ORB_EUROC_BINARY="$(find "$SRC/ORB_SLAM3" "$BUILD/orb_slam3" -type f -name stereo_inertial_euroc -perm -111 -print -quit)"
[[ -n "$ORB_EUROC_BINARY" && -x "$ORB_EUROC_BINARY" ]] || { echo "ERROR: stereo_inertial_euroc executable missing after build" >&2; exit 26; }
echo "[BUILT] ORB binary $ORB_BINARY"
echo "[BUILT] ORB EuRoC stereo-inertial binary $ORB_EUROC_BINARY"

echo "[BUILD] VINS-Fusion $SHA_VINS"
VINS_LINK="$CATKIN_WS/src/VINS-Fusion"
if [[ -e "$VINS_LINK" && ! -L "$VINS_LINK" ]]; then echo "ERROR: $VINS_LINK is not the expected symlink" >&2; exit 24; fi
if [[ ! -e "$VINS_LINK" ]]; then ln -s "$SRC/VINS-Fusion" "$VINS_LINK"; fi
source /opt/ros/noetic/setup.bash
cd "$CATKIN_WS"
catkin_make -DCMAKE_BUILD_TYPE=Release -j"$JOBS"
VINS_BINARY="$CATKIN_WS/devel/lib/vins/kitti_odom_test"
if [[ ! -x "$VINS_BINARY" ]]; then VINS_BINARY="$(find "$CATKIN_WS/devel" -type f -name kitti_odom_test -perm -111 -print -quit)"; fi
[[ -n "$VINS_BINARY" && -x "$VINS_BINARY" ]] || { echo "ERROR: VINS-Fusion kitti_odom_test executable missing after build" >&2; exit 25; }
VINS_NODE_BINARY="$CATKIN_WS/devel/lib/vins/vins_node"
if [[ ! -x "$VINS_NODE_BINARY" ]]; then VINS_NODE_BINARY="$(find "$CATKIN_WS/devel" -type f -name vins_node -perm -111 -print -quit)"; fi
[[ -n "$VINS_NODE_BINARY" && -x "$VINS_NODE_BINARY" ]] || { echo "ERROR: VINS-Fusion vins_node executable missing after build" >&2; exit 27; }
echo "[BUILT] VINS KITTI binary $VINS_BINARY"
echo "[BUILT] VINS ROS node binary $VINS_NODE_BINARY"

export ROOT SRC LOG BUILD JOBS CATKIN_WS SHA_ORB SHA_VINS SHA_PANGO PATCH_SHA ORB_BINARY ORB_EUROC_BINARY VINS_BINARY VINS_NODE_BINARY
python3 - <<'PY'
import json, os, platform, subprocess
from datetime import datetime, timezone
def output(command):
    try:
        return subprocess.run(command, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30).stdout.strip()
    except Exception as exc:
        return f"UNAVAILABLE: {exc}"
root=os.environ["ROOT"]
dpkg=output(["bash","-lc","dpkg-query -W -f='${Package}==${Version}\\\\n' | sort | sha256sum"]).split()
data={
  "schema_version":"1.0",
  "created_utc":datetime.now(timezone.utc).isoformat(),
  "evidence_class":"native build",
  "host":{"platform":platform.platform(),"machine":platform.machine(),"python":platform.python_version(),"cmake":output(["cmake","--version"]).splitlines()[0],"compiler":output(["g++","--version"]).splitlines()[0],"docker_image_id":os.environ.get("ORANTHRA_IMAGE_ID","not supplied at build stage")},
  "source_revisions":{"orb_slam3":os.environ["SHA_ORB"],"vins_fusion":os.environ["SHA_VINS"],"pangolin":os.environ["SHA_PANGO"]},
  "local_patch":{"path":"toolchains/native/orb_slam3_headless.patch","sha256":os.environ["PATCH_SHA"],"purpose":"disable Pangolin viewer for a headless stereo_kitti run"},
  "build":{"jobs":int(os.environ["JOBS"]),"orb_binary":os.environ["ORB_BINARY"],"orb_euroc_binary":os.environ["ORB_EUROC_BINARY"],"vins_binary":os.environ["VINS_BINARY"],"vins_node_binary":os.environ["VINS_NODE_BINARY"],"dpkg_inventory_sha256":dpkg[0] if dpkg else None},
  "limitations":["A successful compile is not a successful dataset run.","No dataset is bundled or automatically downloaded.","No trajectory accuracy is asserted by this build manifest."]
}
os.makedirs(root,exist_ok=True)
path=os.path.join(root,"native_build_manifest.json")
with open(path,"w",encoding="utf-8") as stream: json.dump(data,stream,indent=2,sort_keys=True); stream.write("\n")
print("[MANIFEST]",path)
PY
echo "[ORANTHRA] Native build complete $(date -u +%FT%TZ)"
