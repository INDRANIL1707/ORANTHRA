# ORANTHRA EuRoC stereo-inertial validation — v0.25

Status: execution node authored; native builds and EuRoC dataset experiments remain NOT RUN from this chat environment. The purpose of this file is to define the proof obligations, not imply results.

## 1. Scope
This follow-on is an actual stereo+IMU experiment path for the spatial SDK and is kept distinct from the v0.24 KITTI stereo-only path. It uses the same timestamped trajectory contract and ATE/RPE evaluator, but EuRoC has its own camera/IMU calibration, time synchronization, ground-truth format and pose-frame convention.

## 2. Pinned toolchain
- ORB-SLAM3 commit 4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4.
- VINS-Fusion commit be55a937a57436548ddfb1bd324bc1e9a9e828e0.
- Pangolin commit dd801d244db3a8e27b7fe8020cd751404aa818fd.
- Native runtime: pinned ROS Noetic container (system Python 3.8).
- Host evaluator: Python >=3.10, ORANTHRA source SDK and JSON Schema 2020-12 validation.

## 3. Data and source files
- scripts/spatial_validation/verify_euroc_dataset.py — input count/timestamp/image validation, stereo skew, finite-value checks and CSV/image-list hashes.
- scripts/spatial_validation/euroc_to_rosbag.py — conversion of raw camera image/IMU CSV records to a ROS bag with original nanosecond message stamps and bag timestamps.
- scripts/spatial_validation/run_native_euroc.py — runs ORB-SLAM3's pinned stereo_inertial_euroc example and VINS-Fusion's vins_node, retains raw logs/settings hashes and timestamp association results.
- scripts/spatial_validation/run_native_euroc.sh — end-to-end host wrapper for dataset validation, Docker build/run, image provenance and host metrics.
- .github/workflows/euroc-vio-self-hosted.yml — manual owner-controlled workflow with explicit host Python >=3.10 and dataset path inputs.
- notebooks/ORANTHRA_EuRoC_VIO_Benchmark_v0.25.ipynb — cloud notebook that runs data validation, live OpenUSD, pinned native engines, metrics and artifact bundling.
- prompts/EUROC_VIO_AGENT_v0.25.md and prompts/SUPERMASTER_ORANTHRA_SPATIAL_VALIDATION_v0.25.md — execution prompts for a connected cloud coding/notebook system.
- scripts/spatial_validation/record_vins_odometry.py — captures odometry as timestamped TUM-like rows while recording frame labels, timestamp order, pose validity and output hash.
- scripts/spatial_validation/evaluate_native_euroc.py — converts ground-truth and estimate trajectories to the SDK contract and produces JSON Schema validated ATE/RPE with SE3 alignment.

## 4. Expected EuRoC layout
The sequence root, for example MH_01_easy, must contain:
- mav0/cam0/data.csv and matching image files
- mav0/cam1/data.csv and matching image files
- mav0/imu0/data.csv
- mav0/state_groundtruth_estimate0/data.csv

Datasets are user-provided; do not commit them to the repo. The validator also checks camera timestamp skew within 3 ms; the VINS image synchronizer in the pinned source drops frames when stereo skew exceeds 3 ms.

## 5. Sensor and pose handling
- Raw EuRoC CSV timestamps are integer nanoseconds. ORB-SLAM3's native EuRoC pose export uses seconds; `run_native_euroc.py` converts it to nanoseconds with Decimal. The VINS recorder stores integer nanoseconds directly.
- Converter preserves those timestamps on ROS Image and Imu headers and as rosbag record times.
- VINS publishes odometry only after its estimator is in nonlinear/initialized state. The recorder therefore may start late; the final output has fewer poses than camera frames. This is reported as coverage and is evaluated by timestamps, not by row index.
- The pinned ORB-SLAM3 stereo-inertial example receives timestamps in seconds (the EuRoC input loader converts CSV nanoseconds by 1e9) and its export is parsed as timestamp seconds, then converted to integer nanoseconds using Decimal arithmetic. The VINS recorder writes exact integer `timestamp_ns` fields. The two timestamp units must not share a parser default.
- VINS-Fusion's pinned pubOdometry uses estimator.Ps and estimator.Rs but writes header.frame_id and child_frame_id as world. This is a known provenance/frame-label concern. Preserve those exact source labels, inspect the pinned estimator and VINS paper/data conventions, and document any explicit transform or frame normalization before interpreting the metrics.
- Do not change timestamp or pose rows to force match; mismatches must fail.
- Use SE3 alignment only for metric-scale EuRoC comparisons. Do not use Sim3 to hide scale or calibration error.

## 6. Metrics protocol
For each engine:
- Use ground-truth CSV nanosecond timestamp, position and q_w/q_x/q_y/q_z columns as the reference trajectory.
- Parse estimator timestamp, xyz and q_x/q_y/q_z/q_w without reducing timestamp precision.
- Require a one-to-one order-preserving match within 5 ms.
- Report translation ATE/RPE in metres and rotation ATE/RPE in radians; record matched/total counts, coverage, configuration hashes, source artifact hashes and the evaluation protocol hash.
- The evaluator chooses per-engine RPE sample delta to approximate a common 100 ms temporal interval, and reports actual median sample interval, chosen index delta and resulting approximate interval. Because tracking losses change sample spacing, this is approximate; results must be interpreted with that limitation.
- Preserve raw trajectories and logs, not just summary metrics.

## 7. Evidence status matrix
- Static code/contracts: authored; branch review pending.
- Synthetic evaluator: already tested in v0.23 using deterministic transforms, not EuRoC evidence.
- EuRoC dataset integrity: NOT RUN on a real sequence.
- ROS bag conversion: NOT RUN on a real sequence.
- Native ORB-SLAM3 stereo-inertial build/run: NOT RUN.
- Native VINS-Fusion ROS stereo+IMU build/run: NOT RUN.
- Frame convention verification: PARTIAL source inspection; VINS frame labels need explicit review before interpreting comparative results.
- ATE/RPE metrics: NOT RUN on real EuRoC data.
- Repeated-run and second-sequence evaluation: NOT RUN.
- Physical hardware synchronization/user-task/product safety: out of scope for this dataset node.

## 8. Execution
Use notebooks/ORANTHRA_EuRoC_VIO_Benchmark_v0.25.ipynb or scripts/spatial_validation/run_native_euroc.sh on a Docker-capable Linux VM. The dedicated workflow .github/workflows/euroc-vio-self-hosted.yml is an alternative when an owner-controlled runner with label orantha-spatial-validation is available. They download/use the exact source branch, validate the dataset, build the native image, run both engines, invoke the host evaluator and preserve an evidence bundle. Keep the dataset outside Git and upload only logs/reports/artifact hashes to the PR and Notion.

## 9. Acceptance criteria
A valid two-engine run requires successful dataset validation, correct sequence-specific ORB timestamp file, build manifest with both native binaries, successful actual process runs, raw trajectory files, all pose timestamps matching one-to-one within 5 ms, valid metric schema and complete environment/configuration/source hashes. A build success alone is not PASS.

Open questions to resolve against the first run: whether a specific Ubuntu Focal/ROS Noetic dependency still builds cleanly from pinned upstreams; how the VINS frame_id/child_frame_id relates to EuRoC body ground truth; whether the default camera/IMU extrinsics/timing are consistent with the selected sequence; and how stable coverage/errors are across repeated runs.