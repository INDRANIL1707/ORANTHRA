# ORANTHRA spatial validation and native toolchain — v0.24

Status on authoring branch: execution harness and handoff assets added; cloud/native execution not yet run from this chat environment. This is a status ledger, not a claim that all experiments passed.

## Objective and boundary
Close the v0.23 spatial SDK acceptance gaps using reproducible, artifact-producing tooling. This increments the SDK workstream only; the OS/intelligence architecture is adjacent but not reimplemented here. RDC/ARC/INT remains a separate computational research programme, and Cosmos is outside scope.

## New files in this increment
- toolchains/spatial_validation_manifest.v1.json — exact source pins, environment contract, dataset layout and trajectory association policy.
- toolchains/native/Dockerfile — isolated ROS Noetic native build container.
- toolchains/native/orb_slam3_headless.patch — minimal headless and timestamped-TUM-export change for ORB-SLAM3's stereo KITTI example.
- scripts/spatial_validation/preflight.py — non-secret environment inventory.
- scripts/spatial_validation/verify_openusd.py — real-pxr strict OpenUSD test; missing pxr is failure, not skip.
- scripts/spatial_validation/verify_kitti_dataset.py — KITTI input shape/count/finite-values/hash validator.
- scripts/spatial_validation/build_native_engines.sh — pinned Pangolin, ORB-SLAM3 and VINS-Fusion checkout/build and native build manifest.
- scripts/spatial_validation/run_native_kitti.py and run_native_kitti.sh — shared stereo KITTI execution path, raw logs, output checks, settings hashes and artifact capture.
- scripts/spatial_validation/evaluate_native_kitti.py — parses ORB TUM pose exports and VINS 3x4 frame-indexed exports into SDK trajectories, then calculates ATE/RPE.
- scripts/spatial_validation/run_sdk_validation.sh and verify_installed_wheel.py — full SDK source, live OpenUSD and wheel acceptance runner.
- tests/test_spatial_validation_scripts.py — regression checks for dataset guardrails, pose conversion, pins and shell syntax.
- notebooks/ORANTHRA_SDK_OpenUSD_Validation_v0.24.ipynb — Python >=3.10 notebook for full source/OpenUSD/wheel acceptance.
- notebooks/ORANTHRA_Native_SLAM_KITTI_Benchmark_v0.24.ipynb — Docker-capable Linux VM notebook for native C++ builds and KITTI sequence 00.
- prompts/SUPERMASTER_ORANTHRA_SPATIAL_VALIDATION_v0.24.md — cross-system overall execution prompt.
- prompts/CLOUD_NATIVE_SLAM_AGENT_v0.24.md and prompts/NOTEBOOK_VALIDATION_AGENT_v0.24.md — scoped worker prompts for native and notebook agents.
- .github/workflows/spatial-validation-self-hosted.yml — manual workflow for an owner-controlled runner, avoiding GitHub-hosted compute minutes.

## Locked upstream dependencies
- ORB-SLAM3: repository UZ-SLAMLab/ORB_SLAM3, commit 4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4, GPL-3.0-or-later.
- VINS-Fusion: repository HKUST-Aerial-Robotics/VINS-Fusion, commit be55a937a57436548ddfb1bd324bc1e9a9e828e0, GPL-3.0.
- Pangolin: repository stevenlovegrove/Pangolin, commit dd801d244db3a8e27b7fe8020cd751404aa818fd, v0.6 tag target.
- OpenUSD Python binding: usd-core installed only in Python >=3.10 notebook/host environment. The ROS Noetic native image uses system Python 3.8 and should not be used as the SDK/OpenUSD environment.

These old upstream commits are pinned for repeatability, not asserted to be the latest upstream code. Verify exact licence notices on selected sources before distributing native binaries or linked distributions.

## Native KITTI profile
The first shared native profile is stereo-only KITTI Odometry sequence 00, optionally repeat on sequence 02. The dataset is user-provided; do not add it to Git. The dataset validator requires:
- sequences/00/image_0 PNG frame set
- sequences/00/image_1 PNG frame set
- sequences/00/times.txt
- poses/00.txt

The ORB-SLAM3 patch disables its viewer for headless execution and switches to SaveTrajectoryTUM so each pose preserves a timestamp. This matters because ORB-SLAM3 may omit frames where tracking failed. Every emitted timestamp must map to an input KITTI timestamp within 5 ms. VINS-Fusion KITTIOdomTest emits one row-major 3x4 pose matrix for every input frame; exact row-count equality is required before associating poses with times.txt. A mismatch is failure, never silently fixed by padding or guessed timestamp alignment.

Metrics report translational ATE/RPE in metres and rotational ATE/RPE in radians. Use SE3 alignment only for this stereo metric-scale evaluation. SIM3 removes scale error and cannot demonstrate metric-scale accuracy. Sequence 00 stereo results are not a visual-inertial profile and are not product-safety validation.

## Execution commands

### Python SDK, real OpenUSD, full test suite and wheel
From the repository root, in Python >=3.10:
    
    bash scripts/spatial_validation/run_sdk_validation.sh

The strict real OpenUSD verifier may run standalone:
    
    python scripts/spatial_validation/verify_openusd.py --fixture tests/fixtures/spatial_scene_minimal_v1.usda --output artifacts/spatial_validation/openusd_result.json

### Native C++ build and KITTI execution
On Docker-capable x86_64 Linux with sufficient disk/RAM:
    
    KITTI_ROOT=/absolute/path/to/kitti ORANTHRA_ARTIFACT_DIR=/absolute/path/to/artifacts/spatial_validation BUILD_JOBS=4 KITTI_SEQUENCE=00 bash scripts/spatial_validation/run_native_kitti.sh

The wrapper builds the exact commits when needed, runs the native binaries, verifies trajectory outputs, and computes metrics only if the native manifest is PASS. Use a separate artifact directory for sequence 02. The build may fail due to ROS Noetic/Ubuntu Focal age, remote dependency availability, source/compiler incompatibilities, or resource constraints; failures must retain exact logs, not be rewritten as PASS.

## Evidence classes and status matrix
- Static contracts/schemas: source review and JSON Schema tests.
- Synthetic math: deterministic SE3/Sim3 checks; not SLAM performance.
- Live OpenUSD: NOT VERIFIED until verify_openusd.py runs against real pxr and outputs PASS.
- Native build: NOT VERIFIED until native_build_manifest.json records built executables and toolchain/source hashes.
- Native execution: NOT VERIFIED until both engine logs exit zero and raw trajectory format/count/timestamp checks pass.
- Dataset integrity: NOT VERIFIED until the actual supplied KITTI root passes verify_kitti_dataset.py.
- Quantitative metrics: NOT VERIFIED until kitti_metrics_v1.json validates against the v1 schema and contains actual non-synthetic run hashes.
- Full remote repository suite / Python compatibility matrix: NOT VERIFIED until the complete branch checkout runs tests successfully on the runner matrix.

## Artifact contract
Every cloud run should preserve source archive/commit, Python/compiler/OS/container image identity, CPU/RAM/disk, source SHAs, local patch SHA, dataset sequence and hashes, settings/configuration hashes, raw trajectory hashes, exact commands, complete logs, exit codes, metrics JSON, warnings and artifact bundle SHA-256. Never commit large datasets, build directories, binaries, ORB vocabulary expansions or raw full trajectories into Git.

## Next acceptance gates
1. Execute the SDK/OpenUSD notebook on a Python 3.10+ notebook.
2. Execute the native notebook on a Docker-capable Linux VM with user-provided KITTI Odometry data.
3. Resolve build or integration defects found in logs and rerun affected tests after each patch.
4. Repeat native run on held-out KITTI sequence 02 and at least once for repeatability.
5. Build a separate EuRoC stereo-inertial test path for ORB-SLAM3 and VINS-Fusion. It requires calibrated camera/IMU settings, dataset/bag playback and its own time/pose association. Do not mix it with KITTI stereo metrics.
6. Attach outputs to the v0.24 draft PR and update Notion. Do not merge main before review.

## Current status from this environment
The repository scripts/notebooks/prompt files have been authored remotely via GitHub. This chat has no connected notebook/cloud-compute tool and no local Docker daemon, so live OpenUSD, native compilation/execution, real dataset benchmarking and full remote-tree acceptance have not been claimed as run here. The user or an authorized cloud agent must execute the exact commands above; this branch is designed to gather required evidence rather than infer it.

## Reference documentation and upstream toolchains
- OpenUSD stage traversal API: https://openusd.org/release/api/class_usd_stage.html
- OpenUSD transform API: https://openusd.org/release/api/class_usd_geom_xformable.html
- ORB-SLAM3 upstream docs and dependencies: https://github.com/UZ-SLAMLab/ORB_SLAM3
- VINS-Fusion upstream build and datasets: https://github.com/HKUST-Aerial-Robotics/VINS-Fusion
- Pangolin build system: https://github.com/stevenlovegrove/Pangolin
- KITTI Odometry access and terms: https://www.cvlibs.net/datasets/kitti/eval_odometry.php
