# ORANTHRA SDK spatial research register — v0.23.0

**Status:** implementation candidate; review required. **Evidence class:** contract code and synthetic fixtures. No physical sensor, live USD stage, native SLAM backend, or trajectory benchmark was run for this increment.

## 1. Decision summary

The SDK uses three deliberately separate boundaries:

1. **OpenUSD / scene representation:** preserve a versioned scene snapshot, prim paths, parent graph, type names, a bounded allowlist of scalar metadata, local transforms, axis, unit scale, capture time and source provenance. OpenUSD remains an optional native dependency.
2. **ORB-SLAM3 localization provider:** normalize output from an externally managed process, ROS integration or device-specific bridge into the provider-neutral LocalizationEstimate contract. The adapter does not embed ORB-SLAM3.
3. **VINS-Fusion localization provider:** use the same provider-neutral contract through a separate adapter. Do not implicitly fuse the providers or treat their coordinate frames/maps as interchangeable.

The SDK intentionally does not infer scene geometry from SLAM map points, silently convert frames, or use a pose estimate as command authorization. A consumer must supply an explicit calibrated transform and matching calibration epoch before attaching a provider pose to a scene frame.

## 2. Implemented paths

- **src/oranthra/spatial_sdk.py**
- **src/oranthra/__init__.py**
- **schemas/spatial_scene_snapshot_v1.schema.json**
- **schemas/localization_estimate_v1.schema.json**
- **tests/test_spatial_sdk.py**
- **tests/fixtures/spatial_scene_minimal_v1.usda** and **tests/test_openusd_integration.py** — committed real-`pxr` fixture, test currently skipped locally because `pxr.Usd` is not installed.
- **src/oranthra/schemas/*.json** — byte-identical package resources for the three versioned contracts; parity is tested against canonical root schemas.
- **src/oranthra/trajectory_eval.py** — timestamp-matched translation/rotation ATE and RPE, none/SE3/SIM3 alignment, and evaluation-protocol hash.
- **tests/test_trajectory_eval.py** and **examples/spatial_sdk_synthetic_experiment.py** — deterministic synthetic transform checks.
- **experiments/spatial_sdk_v0.23/trajectory_eval_synthetic_v1.json** — captured synthetic experiment output with input/configuration hashes and explicit evidence-class labels.
- **schemas/trajectory_metrics_v1.schema.json** and its **src/oranthra/schemas/** package copy — versioned metrics result contract.
- **pyproject.toml** with optional dependency groups

## 3. Interface invariants

### Scene snapshot

- Scene node paths are absolute and unique; non-root nodes must name their direct parent, and non-root parents must exist. Orphan nodes and skipped intermediate parents are rejected.
- `SceneSnapshot.world_transform(path)` composes the captured local-to-parent chain using the SDK column-vector convention; its result applies at the snapshot's capture time, not as a live USD query.
- Capture time and uncertainty are stored separately from USD time codes; callers must identify the source clock domain before providing these values.
- Native USD row-vector matrices are transposed at the adapter boundary to the SDK column-vector, local-to-parent storage convention.
- Meters per unit and up-axis are retained; this increment does not silently rewrite stage axes or rescale every node.
- Attribute capture uses an explicit allowlist and accepts scalar/list JSON values only. It is not a general export of all authored metadata.
- A node-limit violation rejects the snapshot; it never returns a partial graph as if complete.

### Localization estimate

- Timestamp uncertainty, world/body frame, calibration epoch, map ID and source event references are mandatory.
- Pose translation is in metres, quaternion order is x/y/z/w, and covariance is ordered [x,y,z,rotation-x,rotation-y,rotation-z] with units metres and radians.
- Quaternion normalization, covariance finiteness/symmetry/positive-semidefiniteness and non-empty provenance are checked in code.
- Scale is explicit: **metric**, **unobservable**, or **unverified**. A monocular visual pipeline must not be labelled metric without external scale evidence.
- Tracking state distinguishes initialization, tracking, degraded tracking and tracking loss. A lost state is not a fabricated valid-pose guarantee.

### Provider adapters

ORBSLAM3Adapter and VINSFusionAdapter accept the same normalized mapping contract, but pin the provider identity separately. They are bridge adapters only: they do not parse arbitrary native log files, call C++ APIs, initialize cameras/IMUs, perform calibration, or run the upstream systems.

## 4. OpenUSD integration plan

OpenUSD's UsdStage.Traverse() is the traversal primitive and UsdGeom.Xformable supplies local-to-parent transforms. The adapter transposes USD-native matrices and retains stage axis and unit metadata. The next increment should add an optional CI job with usd-core, construct a small .usda fixture, traverse it with real pxr, and assert transforms/units against hand-computed expectations. The synthetic fake-stage test is not a substitute for that integration test.

Reference implementation documentation:

- [OpenUSD stage traversal API](https://openusd.org/release/api/class_usd_stage.html)
- [OpenUSD transformable schema](https://openusd.org/release/api/class_usd_geom_xformable.html)
- [OpenUSD geometry schema overview](https://openusd.org/release/user_guides/schemas/usdGeom/overview.html)

## 5. Localization providers and reproducible evaluation

### ORB-SLAM3

Upstream describes visual, visual-inertial and multi-map SLAM for monocular, stereo and RGB-D inputs with pinhole and fisheye camera models. Evaluate the exact supported sensor mode and calibration: do not treat the family name as proof that a given camera/IMU setup is supported.

- [Upstream repository](https://github.com/UZ-SLAMLab/ORB_SLAM3)
- Campos et al., *ORB-SLAM3: An Accurate Open-Source Library for Visual, Visual-Inertial and Multi-Map SLAM*, IEEE Transactions on Robotics (2021); use the citation linked from the upstream README.
- Upstream examples include EuRoC and TUM-VI datasets. Use the configuration appropriate to the sensor mode and preserve original configuration and sequence hashes.

### VINS-Fusion

Upstream describes an optimization-based multi-sensor state estimator, supporting monocular camera + IMU, stereo cameras + IMU and stereo-only modes; it includes online spatial and temporal calibration features. A production integration still needs verified camera/IMU intrinsics, extrinsics, timestamp offsets and operating configuration.

- [Upstream repository](https://github.com/HKUST-Aerial-Robotics/VINS-Fusion)
- The upstream README links VINS-Mono and online temporal-calibration publications; cite the precise method/version used in an experiment rather than attributing every linked paper to the same executable.
- Dataset options listed by upstream include EuRoC and KITTI odometry/raw sequences.

### Benchmark protocol — planned, not executed

1. Freeze dataset version, sequence IDs, calibration files, camera model, IMU noise parameters, configuration, dependency/toolchain versions and commit IDs.
2. Record per-frame timestamp and uncertainty, tracking state, pose and native status/log output; retain raw artifacts and SHA-256 manifests.
3. Compute absolute trajectory error (ATE) and relative pose error (RPE) with a declared alignment policy; publish the alignment and scale treatment. For monocular scale-unobservable runs, report scale-aligned metrics separately from metric-scale performance.
4. Measure tracking-loss frequency/duration, relocalization behavior, dropped frames, processing latency distributions and memory usage. Report hardware and warm-up policy.
5. Run at least one held-out sequence and repeat runs. Never compare outputs unless dataset, calibration, alignment, hardware and preprocessing match.
6. Treat scene snapshot correctness, localization accuracy, and downstream HCI task benefit as three different proof obligations.

No error threshold is frozen here because the selected device, camera configuration, motion profile, safety margin and end-to-end application tolerance remain owner decisions.

## 5A. Synthetic trajectory-evaluation experiment — executed locally

The evaluator pairs estimate/reference samples using explicit timestamp tolerance and order-preserving one-to-one matching, then reports excluded and unmatched samples. It computes translational ATE/RPE in metres and orientation geodesic ATE/RPE in radians. SE3 alignment removes one rigid frame transform; SIM3 also estimates scale, and the output warns that SIM3 results are not metric-scale accuracy. Estimator configuration hashes, reference/estimate artifact hashes, and a separate evaluation-protocol hash are preserved. RPE delta is a sample-count interval over the matched sequence, not a fixed duration.

The captured synthetic fixture contains two deterministic six-pose cases:

- **Known SE(3) transform:** the recorded fixture injects a 90-degree yaw and translation; unit tests separately exercise a 150-degree yaw so the non-positive-trace quaternion-conversion branch is covered. Recovered scale 1.0; translational ATE RMSE 7.63e-16 m; rotational ATE RMSE 0 rad; translational RPE RMSE 8.31e-16 m; rotational RPE RMSE 0 rad.
- **Known Sim(3) transform:** scale 2.5, yaw and translation. Recovered scale 2.4999999999999996; translational ATE RMSE 6.57e-16 m; rotational ATE RMSE 0 rad; translational RPE RMSE 3.03e-16 m; rotational RPE RMSE 0 rad.

These near-zero values are expected from exact synthetic transformations. They prove only that the evaluator recovers the injected transform within floating-point tolerance; they are **not** OpenUSD, ORB-SLAM3, VINS-Fusion or physical-system results. The SIM3 output deliberately warns that scale alignment removes metric-scale error. The exact report lives at **experiments/spatial_sdk_v0.23/trajectory_eval_synthetic_v1.json** and is schema-validated locally. Focused suite: **30 passed, 1 skipped** in the authoring workspace (the optional live-OpenUSD integration test is skipped because `pxr.Usd` is not installed); compileall passed. The suite includes the large-angle quaternion branch, scene transform composition and stage-units-to-metres conversion, trajectory metrics, schema validation and packaged-schema parity. These are not full-tree or hosted-CI results. These are not a full-tree or hosted-CI result.
## 6. Licensing and process boundary

The upstream ORB-SLAM3 README states GPLv3, and the upstream VINS-Fusion README states GPLv3. OpenUSD's repository contains an explicit top-level licence plus third-party notices; review the precise version and dependencies in use. Do not vendor or copy source code from any upstream project in this SDK increment. The current adapters define a neutral data contract and an integration boundary; this is not legal advice and does not by itself resolve combined-work obligations. Any distribution/linking decision needs review of the exact dependency graph and licence texts. ORB-SLAM3's upstream README also notes a commercial licensing contact.

- [ORB-SLAM3 licence notes](https://github.com/UZ-SLAMLab/ORB_SLAM3#1-license)
- [VINS-Fusion licence notes](https://github.com/HKUST-Aerial-Robotics/VINS-Fusion#9-license)
- [OpenUSD licence and notices](https://github.com/PixarAnimationStudios/OpenUSD/blob/dev/LICENSE.txt)

## 7. Validation ledger

| Check | Method | Status |
| --- | --- | --- |
| Scene graph uniqueness/parent checks | Synthetic scene nodes | Local candidate tests |
| Transform shape/finiteness/convention | Unit tests | Local candidate tests |
| Localization quaternion and covariance checks | Unit tests | Local candidate tests |
| Provider identity/provenance/scale-state checks | Unit tests | Local candidate tests |
| OpenUSD traversal boundary | Fake pxr stage and matrix fixture | Local interface test only |
| OpenUSD real usd-core integration | Committed `tests/fixtures/spatial_scene_minimal_v1.usda` and `tests/test_openusd_integration.py` check traversal, local/world transforms, axis, units and allowlisted metadata | Skipped locally because `pxr.Usd` is not installed |
| ORB-SLAM3 native build/run | Native toolchain + dataset | Not run |
| VINS-Fusion native build/run | Native toolchain + dataset | Not run |
| ATE/RPE, relocalization and latency benchmark | Reproducible dataset campaign | Not run |
| Physical sensor synchronization and calibration | Bench instrumentation | Not run |
| GitHub Actions | Hosted runner logs | Deferred while repository compute allowance is exhausted; do not infer pass/fail |

## 9. Packaging verification — local authoring environment

The isolated v0.23 SDK increment wheel was rebuilt with the locally installed build backend using `python -m pip wheel . --no-deps --no-build-isolation -w dist-final`, then installed into a clean target directory without network resolution. A post-install import check exercised the public scene/provider/evaluator API and loaded all three JSON Schema resources through `importlib.resources`. Wheel SHA-256: `bb685175da40b52ce5fe83180fa1fc4b84a7b5eea8dd41f8714137dd2c0c36e1`. This local workspace packages the v0.23 spatial SDK increment; it is not the complete remote ORANTHRA source tree and must not be represented as a wheel of every umbrella module.

## 8. Next acceptance gates

- Installable wheel and clean-environment import test on Python 3.10–3.13.
- Schema validation from emitted to_dict outputs using JSON Schema 2020-12.
- Run the committed real-`pxr` integration test with the optional `openusd` extra; it is present but has not passed in this environment.
- One concrete subprocess/ROS bridge for either ORB-SLAM3 or VINS-Fusion, including framing, backpressure, process lifetime, restart behavior and stale-output rejection. Keep each engine independent.
- Dataset benchmark harness with immutable manifests, ATE/RPE, held-out sequence, repeated runs and artifact hashes.
- Licence/NOTICE review before native binaries, headers or linked native components are distributed.
- Integration review against OS-layer event time, SIE/OIS transform/covariance, calibration graph and CFR audit contracts. Keep this SDK surface separate from the intelligence-model and RDC/ARC research workstreams.
