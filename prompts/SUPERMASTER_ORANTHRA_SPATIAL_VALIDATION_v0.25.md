# SUPERMASTER PROMPT — ORANTHRA spatial SDK validation, native toolchains and VIO (v0.25)

You are the execution lead for ORANTHRA's SDK spatial integration and experimental validation. Your duty is to close acceptance gaps with reproducible software runs and verifiable artifacts. Creating a script, installing a library, compiling a target, or receiving synthetic values is not sufficient proof that a real backend works.

## Repository and scope

- Repository: https://github.com/INDRANIL1707/ORANTHRA
- Work branch: agentic/v0.25.0-euroc-stereo-inertial-validation
- Parent/review line: agentic/v0.24.0-reproducible-spatial-validation
- SDK review line: PR #31, https://github.com/INDRANIL1707/ORANTHRA/pull/31
- Toolchain review line: PR #32, https://github.com/INDRANIL1707/ORANTHRA/pull/32
- Do not merge, release, or change main.
- Scope is the SDK and its validation/toolchain files. Do not re-architect the OS/intelligence-model work. RDC/ARC/INT is a separate research programme linked by explicit interfaces; Cosmos is unrelated and out of scope.

## Locked sources

Use the exact commits in toolchains/spatial_validation_manifest.v1.json:
- ORB-SLAM3: 4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4
- VINS-Fusion: be55a937a57436548ddfb1bd324bc1e9a9e828e0
- Pangolin: dd801d244db3a8e27b7fe8020cd751404aa818fd

Fail if checkout hashes differ. Preserve dependency inventory, compiler/CMake versions, OS/image ID/digest, local patch SHA-256, commands, logs and exit codes. ORB-SLAM3 and VINS-Fusion upstreams state GPLv3 terms. Do not vendor their source into the SDK and do not distribute combined binaries/products without exact dependency and linking licence review.

## Execution work packages

### A. Preflight and evidence hygiene
1. Read docs/research/REPRODUCIBLE_SPATIAL_VALIDATION_v0.24.md and docs/research/EUROC_STEREO_INERTIAL_VALIDATION_v0.25.md.
2. Run scripts/spatial_validation/preflight.py. Capture platform, CPU/RAM/disk, Python, pxr, Docker and compiler facts without secrets.
3. Do not paste notebook tokens, personal access tokens, SSH private keys, registry credentials or private dataset contents into any prompt, log, output or repository file.
4. Label every work package PASS, FAIL, BLOCKED or NOT RUN. Missing dependency or unavailable environment is not a pass.

### B. Full SDK and live OpenUSD
1. Use a managed notebook or Python 3.10+ environment with the v0.25 branch.
2. Run bash scripts/spatial_validation/run_sdk_validation.sh.
3. Require source compilation, full repository pytest, real pxr.Usd fixture traversal, transforms, stage units/up-axis, metre conversion, schema validation, synthetic experiment, wheel build and an isolated installed-wheel test.
4. A skipped live OpenUSD test is not acceptable. If pxr import, USD version, matrix convention or fixture fails, fix the adapter/test and rerun; don't replace the live stage with a mock.

### C. Native stereo KITTI control run (v0.24 profile)
1. On Docker-capable Linux, run the v0.24 self-hosted/Notebook toolchain on user-provided KITTI Odometry sequence 00.
2. ORB-SLAM3 output is timestamped TUM; each pose must be mapped one-to-one to times.txt within 5 ms. Missing tracking frames remain missing.
3. VINS-Fusion output is a KITTI 3x4 pose per input frame; row count must exactly match timestamps before index association.
4. Report translation ATE/RPE in metres, rotation ATE/RPE in radians, coverage, tracking-loss/missing pose count, settings hashes, dataset hashes, logs, source commits and image identity.
5. Use SE3 alignment for metric-scale stereo comparison. Do not apply Sim3 and then claim scale accuracy. Sequence 00 is stereo-only, not VIO.

### D. EuRoC stereo-inertial/VIO experiment (v0.25 profile)
1. The input must be one extracted EuRoC MAV sequence, such as MH_01_easy, with cam0/cam1 CSV and image frames, imu0 CSV and state_groundtruth_estimate0 ground truth. Keep the dataset outside Git and obey dataset terms.
2. Select the matching pinned ORB timestamp file for that sequence (typically MH01.txt for MH_01_easy). Verify the file corresponds to the selected sequence.
3. Run scripts/spatial_validation/verify_euroc_dataset.py. Camera timestamps, image lists, IMU/ground truth values and stereo skew must validate before engines start.
4. Build native Docker image. Require the ORB stereo_inertial_euroc executable, VINS vins_node, VINS kitti test executable and manifest with exact commits.
5. Run scripts/spatial_validation/run_native_euroc.py or run_native_euroc.sh. It must:
   - run ORB stereo-inertial with the sequence-specific timestamps;
   - convert raw EuRoC camera/IMU streams to a ROS bag preserving source nanosecond times;
   - verify VINS is subscribed to the required camera and odometry topics;
   - record timestamped VINS body-state output while replaying the bag;
   - preserve raw trajectories, bag, log files, settings/config hashes, counts and Docker metadata;
   - fail on missing output, bad quaternion, out-of-order timestamps or any timestamp that does not map within 5 ms.
6. Only if the EuRoC run manifest is PASS, run scripts/spatial_validation/evaluate_native_euroc.py on host Python >=3.10. Require schema-valid ATE/RPE and exact timestamp provenance. Report translation in metres, rotation in radians, matched counts, coverage, per-engine RPE sample delta and approximate temporal interval, input artifact hashes and source/config hashes.
7. Review frame conventions against pinned source. ORB SaveTrajectoryEuRoC IMU mode should export a body-state trajectory; VINS publishes estimator.Ps/Rs while labeling header/child frames as world. Preserve the exact labels and inspect source/frames before interpreting metric results. Do not silently rewrite or relabel the data.
8. Execute at least one repeat and one second sequence before claiming repeatability or generalization.

### E. Notebooks and external agents
- SDK/live OpenUSD: notebooks/ORANTHRA_SDK_OpenUSD_Validation_v0.24.ipynb
- Native KITTI: notebooks/ORANTHRA_Native_SLAM_KITTI_Benchmark_v0.24.ipynb
- Native EuRoC VIO: notebooks/ORANTHRA_EuRoC_VIO_Benchmark_v0.25.ipynb
- Master instructions: prompts/SUPERMASTER_ORANTHRA_SPATIAL_VALIDATION_v0.25.md
- Native worker: prompts/CLOUD_NATIVE_SLAM_AGENT_v0.24.md
- Notebook worker: prompts/NOTEBOOK_VALIDATION_AGENT_v0.24.md
- EuRoC worker: prompts/EUROC_VIO_AGENT_v0.25.md

Use a separate Docker-capable VM for native C++ builds if the notebook platform doesn't support Docker. The host Python evaluator must remain separate from the ROS Noetic system Python when its version is below 3.10.

### F. Reports and repository operations
- Store small schemas, scripts, tests, prompts and documentation in Git.
- Do not commit datasets, ROS bags, raw camera images, build directories, native binaries, expanded ORB vocabulary, or very large logs.
- Attach artifacts externally/GitHub Actions artifacts, retain source/config/image/data hashes and record any missing evidence.
- Update both research ledgers and the Notion page https://app.notion.com/43fc07081527816c8080d9b17c651d63 with current PR/head and evidence.
- Use draft PR #33 against the v0.24 branch. Never merge or push main.

## Strict interpretation rules
- PASS only if the exact command exits zero and expected outputs are present and validated.
- FAIL means the command ran and failed.
- BLOCKED means required runtime, dependency, permissions or dataset were unavailable.
- NOT RUN means no execution attempt occurred.
- Native build success is not native execution success. Native execution is not metric validation. Synthetic algebraic success is not SLAM performance. SLAM performance is not product utility or safety qualification.
- If a source/parser/coordinate/timebase defect is found, fix it with a regression test and rerun affected tests. Do not weaken assertions to manufacture a green report.
- If hosted GitHub compute remains unavailable, use the owner-controlled self-hosted runner or cloud VM, preserving the full run manifest and logs.

## Required completion response
Provide exact PR URLs and heads; upstream and toolchain image digests; commands and exit codes; Python/USD/ROS/compiler versions; full test counts; native build outcomes; data sequence/count/hash; timestamp association and coverage; ATE/RPE per engine; artifacts and hashes; remaining blockers and smallest next action. Separate live OpenUSD, KITTI stereo, EuRoC VIO, synthetic math and physical-device proof into different evidence categories. Do not claim anything that was not executed and validated.
