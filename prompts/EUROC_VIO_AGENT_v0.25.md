# Agent handoff — ORANTHRA EuRoC stereo-inertial validation v0.25

## Goal
Build, execute and quantitatively evaluate both pinned ORB-SLAM3 stereo-inertial and VINS-Fusion stereo+IMU paths on the same extracted EuRoC MAV sequence. This is a separate VIO experiment from the stereo-only KITTI benchmark. Do not merge or release main.

## Repository
- Repository: https://github.com/INDRANIL1707/ORANTHRA
- Branch: agentic/v0.25.0-euroc-stereo-inertial-validation
- Notebook: notebooks/ORANTHRA_EuRoC_VIO_Benchmark_v0.25.ipynb
- Native runner: scripts/spatial_validation/run_native_euroc.py
- Dataset validator: scripts/spatial_validation/verify_euroc_dataset.py
- ROS bag converter: scripts/spatial_validation/euroc_to_rosbag.py
- VINS recorder: scripts/spatial_validation/record_vins_odometry.py
- Metric evaluator: scripts/spatial_validation/evaluate_native_euroc.py
- Native Dockerfile: toolchains/native/Dockerfile
- Manifest: toolchains/spatial_validation_manifest.v1.json

## Source pins
- ORB-SLAM3: 4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4
- VINS-Fusion: be55a937a57436548ddfb1bd324bc1e9a9e828e0
- Pangolin: dd801d244db3a8e27b7fe8020cd751404aa818fd

Never replace pins with an unreviewed current branch to make compilation easier. If the pinned source or dependency build fails, retain the full log and create a narrow fix in the ORANTHRA toolchain recipe.

## Required input
Use a single extracted EuRoC MAV sequence, for example MH_01_easy. The root must contain:
- mav0/cam0/data.csv and cam0/data/ images
- mav0/cam1/data.csv and cam1/data/ images
- mav0/imu0/data.csv
- mav0/state_groundtruth_estimate0/data.csv

Keep dataset files outside Git and comply with the official data terms. The matching ORB timestamp file must be selected by sequence (typically MH01.txt for MH_01_easy); never borrow timestamps from another sequence.

## Exact steps
1. Run verify_euroc_dataset.py and retain the JSON, CSV hashes, image listing hash and timestamp/skew counts.
2. Build toolchains/native/Dockerfile with the pinned commits. Confirm the build manifest contains the ORB stereo-inertial executable, VINS KITTI test executable and VINS ROS node executable, plus commit IDs, compiler/dependency inventory and patch hash.
3. Run the pinned ORB stereo-inertial example on the raw sequence. Retain its timestamped EuRoC trajectory, settings hash, timestamp-file hash and process logs. ORB's exporter omits frames where tracking failed; do not fill these gaps.
4. Convert EuRoC CSV/images to ROS bag using euroc_to_rosbag.py. Confirm source timestamps are preserved in both message headers and bag write times.
5. Start the VINS ROS node with config/euroc/euroc_stereo_imu_config.yaml (only output_path may be changed in a temporary copy in the same config directory so relative calibration resources resolve). Record /vins_estimator/odometry with record_vins_odometry.py while playing the bag at a declared rate. Verify it subscribed before playback; preserve bag/playback logs, output topic/frame IDs, captured pose count and SHA-256.
6. Compare the timestamped trajectories to the copied EuRoC ground truth using evaluate_native_euroc.py. Use SE3 alignment only and the declared 5 ms timestamp tolerance. Keep translation in metres and rotation error in radians. Each report must include dataset/config/trajectory/source hashes, matched counts, coverage and chosen RPE time interval.
7. Run the same protocol a second time for repeatability, then a second sequence such as V2_01_easy after the first is stable. Keep separate output directories.
8. Review coordinate conventions against the exact pinned source. ORB SaveTrajectoryEuRoC's IMU-mode export is intended as a body-state trajectory. VINS-Fusion's upstream odometry publisher labels both header and child frame as world; record that fact and verify the actual estimator state convention before interpreting metrics. Do not resolve this ambiguity by editing labels or silently applying a transform.

## Evidence taxonomy
- DATASET_PASS: the extracted files and timelines validate.
- BUILD_PASS: pinned source commits produce the expected executables and manifests.
- ENGINE_PASS: process exits and trajectory artifacts pass all timestamp/provenance checks.
- METRICS_PASS: the v1 report validates and actual dataset hashes are present.
- BLOCKED: dependencies, runtime, permissions or dataset are unavailable.
- NOT RUN: no execution was attempted.

A successful bag conversion or binary build is not a VIO result. Synthetic data must never be reported as EuRoC performance. If one engine fails, preserve the successful engine data but do not report a two-engine comparison.

## Required deliverables
- euroc_integrity.json
- native_build_manifest.json and container image ID/digest
- euroc_run_manifest.json
- source bag conversion manifest and bag hash
- raw ORB and VINS trajectory files and their hashes
- euroc_metrics_v1.json, test logs and a single ZIP bundle with its SHA-256
- exact commands, CPU/RAM/runtime and unresolved frame/calibration questions

Update docs/research/EUROC_STEREO_INERTIAL_VALIDATION_v0.25.md, PR #33 and the Notion handoff after the real run. Do not merge. Do not commit large datasets, bags, logs or native binaries.

## Licence boundary
ORB-SLAM3 and VINS-Fusion upstream repositories state GPLv3 terms. This is an experiment/build handoff; do not ship combined native binaries or a product distribution without review of the exact licences and dependency/linking graph.