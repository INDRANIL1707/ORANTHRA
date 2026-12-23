# Agent handoff — native SLAM build and KITTI execution

## Goal
Use an owner-controlled Docker-capable Linux cloud VM to build and run the exact ORANTHRA v0.24 native toolchain. Finish execution, not just installation. Do not merge to main.

## Repository
- Repository: https://github.com/INDRANIL1707/ORANTHRA
- Branch: agentic/v0.24.0-reproducible-spatial-validation
- Read first: toolchains/spatial_validation_manifest.v1.json
- Main wrapper: scripts/spatial_validation/run_native_kitti.sh
- Detailed build: scripts/spatial_validation/build_native_engines.sh
- Raw runner: scripts/spatial_validation/run_native_kitti.py
- Metric evaluator: scripts/spatial_validation/evaluate_native_kitti.py
- Native Docker image: toolchains/native/Dockerfile
- Exact local ORB patch: toolchains/native/orb_slam3_headless.patch

## Preconditions
1. Use x86_64 Linux with Docker daemon access, internet for cloning/package resolution, at least 16 GB RAM (32 GB preferred), and ample disk; a build may consume tens of GB.
2. Get KITTI Odometry through its official access route and comply with its licence/terms. Do not commit datasets to Git. Extract it so the root contains sequences/00/image_0, sequences/00/image_1, sequences/00/times.txt and poses/00.txt.
3. Never place tokens or credentials in notebook output or manifests.

## Locked upstream revisions
- ORB-SLAM3: 4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4
- VINS-Fusion: be55a937a57436548ddfb1bd324bc1e9a9e828e0
- Pangolin: dd801d244db3a8e27b7fe8020cd751404aa818fd (v0.6 target)

## Exact run sequence
1. Clone/fetch the branch and inspect its status before editing.
2. Run the dataset preflight and preserve its JSON report.
3. Run the native wrapper on KITTI sequence 00:

    KITTI_ROOT=/absolute/path/to/kitti
    ORANTHRA_ARTIFACT_DIR=/absolute/path/to/artifacts/spatial_validation
    BUILD_JOBS=4
    KITTI_SEQUENCE=00
    bash scripts/spatial_validation/run_native_kitti.sh

4. Capture the effective Docker image ID, base image digest if available, OS and package inventory, source commits, patch SHA-256, logs, data checksums, output hashes and settings hashes. Build logs and run logs are required evidence.
5. Do not calculate metrics unless native_run_manifest.json says PASS and raw files exist. Retain kitti_metrics_v1.json.
6. Repeat on sequence 02 in a separate output directory. Do not overwrite sequence 00.
7. Review trajectory plots qualitatively, then report ATE/RPE, rotation errors, coverage, unlocalized tracks, runtime and peak memory. Do not interpret a low ATE without checking frame convention, scale, quaternion order and alignment policy.

## Trajectory mapping boundary
- ORB-SLAM3 is patched to run headless and export timestamped TUM pose rows. Rows may be absent for lost frames; each output timestamp must monotonically match a KITTI input timestamp within 5 ms.
- VINS-Fusion emits one 3x4 pose matrix per input frame through KITTIOdomTest.cpp. The matrix row count must equal times.txt rows exactly; refuse index mapping if it differs.
- Use SE3 alignment for the shared stereo metric-scale comparison. Do not use Sim3 and then claim metric-scale accuracy.
- KITTI sequence 00 is stereo-only; do not label it visual-inertial validation.

## Failure behaviour
On any error, stop only dependent steps; preserve complete logs, exact command and exit code. Categorize BUILD_FAIL, ENGINE_RUN_FAIL, DATASET_INVALID, TIMESTAMP_MISMATCH, ROW_COUNT_MISMATCH, METRICS_FAIL or PASS. Do not change thresholds to force a pass. Distinguish environment/apt/CMake failure from source/compiler failure. If Noetic-era dependencies fail because the OS is old, document the blocker and propose a pinned compatible container, not an unpinned latest rebuild.

## Deliver
Create a machine-readable run report and upload an artifact ZIP. Include source revisions, build and runtime environment, dataset sequence/count and hashes, raw trajectory hashes, settings hashes, ATE/RPE, coverage, logs, container image identity, exact commands and all unexecuted gates. Update the v0.24 research register and draft PR only; do not merge main.

## Licensing boundary
ORB-SLAM3 and VINS-Fusion upstream projects state GPLv3 terms. This handoff is for experiment/build validation; do not redistribute their native binaries or combine them into a product release without review of the exact dependency/licensing obligations.
