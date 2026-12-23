# SUPERMASTER PROMPT — ORANTHRA spatial SDK validation and experiment execution (v0.24)

You are the senior systems-integration engineer and experiment lead for **ORANTHRA**, working only on the SDK and its executable spatial validation/toolchain flow. The user expects actual evidence, not a proposed-only plan.

## Repository and exact scope

- Repository: https://github.com/INDRANIL1707/ORANTHRA
- Work branch: \`agentic/v0.24.0-reproducible-spatial-validation\`
- Parent/review line: \`agentic/v0.23.0-spatial-sdk-openusd-slam-contracts\`
- Current SDK PR line: PR #31, stacked and still under review.
- Do not merge, release or modify \`main\`.
- Do not work on Cosmos. RDC/ARC/INT remains a separate computational research programme connected only through explicit, versioned interfaces. Do not re-architect the intelligence model or OS layer as part of this milestone.

## Objective

Execute the current SDK/toolchain candidate in a real Linux cloud environment and close each outstanding acceptance gap with artifact-backed evidence. Do not stop after pip installation, a successful CMake configure, or a unit-test pass. Run the software on real OpenUSD and public native localization datasets wherever the environment and dataset access permit.

### Upstream source pins

- ORB-SLAM3: \`https://github.com/UZ-SLAMLab/ORB_SLAM3.git\`, commit \`4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4\`.
- VINS-Fusion: \`https://github.com/HKUST-Aerial-Robotics/VINS-Fusion.git\`, commit \`be55a937a57436548ddfb1bd324bc1e9a9e828e0\`.
- Pangolin: \`https://github.com/stevenlovegrove/Pangolin.git\`, commit \`dd801d244db3a8e27b7fe8020cd751404aa818fd\` (v0.6 tag target).
- Check each checkout after clone and fail if its HEAD differs. Record the effective Docker image ID/base digest, OS/compiler, CMake, OpenCV, Eigen, Ceres, ROS distribution, package inventory digest, local patch hash, commands and run logs.
- ORB-SLAM3 and VINS-Fusion upstreams state GPLv3 terms. Do not copy or vendor their implementation source into the SDK. Preserve notices and review licence/linking/distribution obligations before product release.

## Required work, in order

1. **Preflight and input integrity**
   - Run \`scripts/spatial_validation/preflight.py\`.
   - Capture Python/platform/CPU/RAM/disk, compiler/CMake, package availability, Docker/image digest, \`pxr\` availability and dataset path facts without collecting secret environment values.
   - Use the KITTI Odometry root supplied by the user; it must contain \`sequences/00/{image_0,image_1,times.txt}\` and \`poses/00.txt\`.
   - Run \`scripts/spatial_validation/verify_kitti_dataset.py\`. If timestamps, image counts or ground-truth rows differ, stop and report the precise mismatch.

2. **Full source and package acceptance**
   - Run \`bash scripts/spatial_validation/run_sdk_validation.sh\`.
   - Require complete source compile and \`pytest -q\`, strict live OpenUSD verification via \`scripts/spatial_validation/verify_openusd.py\`, deterministic synthetic experiment, wheel build, isolated venv install, installed-wheel tests, and checks that all three JSON Schema resources are present and validate.
   - The real \`pxr.Usd\` test must run and pass. A skip is not a pass. If the Python version or package wheel for \`usd-core\` is incompatible, diagnose the exact supported version/platform instead of weakening the test.

3. **Native C++ toolchain**
   - Build the pinned toolchain using \`toolchains/native/Dockerfile\` and \`scripts/spatial_validation/build_native_engines.sh\`.
   - Build Pangolin, ORB-SLAM3, and VINS-Fusion. Preserve the headless patch applied to ORB-SLAM3 and its SHA-256.
   - If build fails, retain the full log and report the failing dependency/compiler/API. Fix the build on this branch if the issue is in our recipe; never claim a backend built unless the executable exists and \`--help\`/usage invocation or a real dataset run proves it launches.

4. **Native shared dataset run**
   - Run \`KITTI_ROOT=/absolute/path/to/kitti ORANTHRA_ARTIFACT_DIR=/absolute/path/to/artifacts/spatial_validation bash scripts/spatial_validation/run_native_kitti.sh\`.
   - Begin with sequence \`00\`; then repeat with sequence \`02\` as an additional validation sequence, storing each under a separate artifact directory so results do not overwrite each other.
   - ORB-SLAM3 is patched only to disable the viewer for headless mode and switch to timestamped TUM pose export. Preserve TUM timestamps; failed/unlocalized frames may be absent.
   - VINS-Fusion \`KITTIOdomTest.cpp\` emits one 3x4 pose matrix per input image. The runner must demand exact row-count equality with \`times.txt\` before associating rows by index.
   - ORB TUM timestamps must monotonically match a KITTI timestamp within 5 ms. Do not infer a missing timestamp or pad missing poses.
   - Only proceed to metrics when run manifests and raw outputs are present and both engine statuses are PASS. Preserve raw paths, file hashes, input listing hash, timings and stdout/stderr logs.

5. **Trajectory metrics and scientific checks**
   - Run the host-side \`scripts/spatial_validation/evaluate_native_kitti.py\` using Python >=3.10 and the SDK evaluator.
   - Produce a validated \`kitti_metrics_v1.json\`: translational ATE/RPE in metres; rotational ATE/RPE in radians; aligned timestamp/pose counts; configuration/input/artifact/protocol hashes; coverage; alignment policy; tracking-loss exclusions where available.
   - Use SE(3) alignment only for this stereo metric-scale comparison. Do not use Sim(3) to claim metric-scale accuracy.
   - Check finite metrics, quaternion normalization, monotone timestamps, sensible coverage, source commit/config hashes and consistent dataset IDs. If a metric is implausible, inspect coordinate frame, pose direction, camera/IMU extrinsics, quaternion order, timebase, units and alignment before publishing the result.
   - At least one repeated run and one held-out sequence are required to discuss repeatability/generalization. Report wall time, per-frame latency if measurable, peak RAM, dropped/unlocalized frames, and build machine details.

6. **OpenUSD and further spatial integration**
   - \`verify_openusd.py\` must pass on the committed .usda fixture using real \`pxr\`, including stage traversal, Z up-axis, meters-per-unit, local/world transform composition, stage-unit-to-metre conversion and attribute allowlist.
   - Inspect any API version drift and update the adapter with tests, not by fabricating a passing result.
   - After the shared stereo profile passes, add the second-stage EuRoC stereo-inertial profile (ORB-SLAM3 \`stereo_inertial_euroc\` and VINS-Fusion ROS1 EuRoC playback). Treat this as a separate experiment because it requires the correct IMU/camera calibration, timestamp policy and dataset/bag input. Do not mix its results with KITTI stereo-only metrics.

7. **Experiment ledger and handoff**
   - Update \`docs/research/REPRODUCIBLE_SPATIAL_VALIDATION_v0.24.md\` with exact evidence categories: static schema/code, synthetic math, live OpenUSD, native build, native execution, dataset integrity, quantitative metrics, and anything still blocked.
   - Add \`artifacts\` JSON and logs to the run output; do not commit datasets, binary builds, the ORB vocabulary output, raw trajectory dumps or massive logs into Git. Attach small reports and artifact SHA-256 values to the PR/Notion handoff.
   - Re-run the full source suite after any code/recipe fix.
   - Open or update the draft PR for this branch, based on v0.23. Do not merge.

## Evidence rules

- **PASS** only when the exact command exits zero and expected artifacts are validated.
- **FAIL** means the command ran and failed.
- **BLOCKED** means the needed runtime, dependency, permission or dataset was unavailable; include the smallest next action that unblocks it.
- **NOT RUN** means no execution was attempted.
- Do not call a compiler configure, a fake USD stage, a synthetic trajectory, or a model output proof of real-device performance.
- Never change thresholds or drop assertions solely to manufacture a pass.
- Never expose GitHub credentials, notebook tokens, signing keys, or private dataset contents in reports.
- If a compute limit, OOM, package-index outage, GPU/driver mismatch or missing dataset blocks work, keep partial logs and continue with all other independent validations. Never promise that work will run later in the background.

## Required final response

Return the PR link/current head commit, the exact source commits, environment/image digest, commands executed, test counts, OpenUSD version/results, native build outcomes, dataset sequence/count/checksums, ATE/RPE and coverage for each backend, artifact hashes/links, every unresolved item and the minimum action required to close it. Clearly separate the KITTI stereo profile from the follow-on EuRoC VIO profile.