# ORANTHRA

ORANTHRA is a research and engineering programme for a heterogeneous human–computer interaction and computing environment. Its long-term direction combines optical spatial interaction, multimodal HCI, neural/neuromotor sensing, an information-processing substrate and a vendor-independent device/runtime ecosystem.

## Current hardware release

**HAA-0.2 — Hardware Architecture and Experiment Baseline** is the physical hardware and hardware-interface workstream. It is separate from the software/runtime lineage and from the independent RDC/ARC computational-substrate programme.

Start here: hardware/HAA-0.2/README.md.

## HAA-0.2 architecture

- H1 Neural Acquisition Engine: EEG/EOG/sEMG electrodes, low-noise AFE, ADC, clocking, contact/quality monitoring and acquisition transport.
- BCI Engine: separate closed-loop inference and feedback system. It emits calibrated intent hypotheses with a mandatory NONE/ABSTAIN state; it does not issue direct hardware commands.
- H2 Optical Engine: microdisplay/source, collimation, in-coupler, waveguide, one-/two-dimensional pupil expansion, out-coupler, eye-box, calibration and local display timing.
- H3/H4 HCI Engines: eye tracking, environmental perception, IMU, voice/audio, gesture, touch and haptics.
- H5 IPP: proposed temporally aware stream-processing, DMA, association, bounded buffering and dispatch architecture.
- H6 Heterogeneous Compute: CPU/GPU/NPU/DSP and intelligence runtime.
- H7 OCSF: logical connectivity, time, QoS, identity, security and recovery fabric over established physical interfaces.
- H8 External Device Fabric: phones, PCs, workstations, peripherals and authorized external devices.

## Architecture invariants

1. Optical stabilization remains local and deterministic; it does not depend on a wireless round trip or neural inference.
2. Neural acquisition and BCI inference are different engineering systems.
3. A non-neural multimodal baseline is tested before attributing value to scalp EEG.
4. OCSF is a logical layer over standard buses and radios, not a proprietary physical bus.
5. IPP is a software/FPGA research hypothesis. Custom silicon is gated on measured workload advantage.
6. Model confidence is not authorization; policy and consequence-sensitive confirmation remain independent.
7. Simulation, rendering, bench measurement, human recording and product qualification are distinct evidence classes.

HAA-0.2 is an architecture and experiment package. It does not claim a fabricated waveguide, neural PCB, integrated eyewear, FPGA implementation, custom silicon, measured product power/thermal envelope or clinical BCI.


## Software/runtime integration history (v0.19–v0.21)

## Baseline and provenance

- Integration base: `development/v0.7.6-aie` at `fb3b8775780726e69d41d07853239e69bb9678cf5c1eb77507e354b034085f67`.
- Local reference baseline retained separately: v0.12.0 source ZIP SHA-256 `e674ec24bc952b8d04f28e50446f211f2c09d24aa98a6761fb721fceb536e1f9`.
- Local re-import bundle SHA-256 `7eca22537b2b8d08997199d99325c171ab3e1ee4855bf5dd6525d3ed3f4bc18c`; local snapshot commit `5ee8ff19da42d7b2d9f9bb6cc47026cf75b8fb5`.
- Node files are reused by their exact existing Git blob IDs; this integration commit does not manually rewrite their contents. `README.md`, integration notes, manifest and whole-tree CI are newly authored.

## Included nodes

- **AIE DSP** — `agentic/v0.12.0-aie-dsp-completion` at `aa9bbe605b91e6645c946efa9c717d0fc96bfe3ba6d2912d0e68f48135153672`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/5); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50660569779).
- **GIE/CIE** — `agentic/v0.13.0-gie-cie-adapters` at `91514b2ca9e66d63f1a2cd9aa9077abd14e1f382ecf646eb29f1b5ab5ddd4c7f`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/7); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50662599164).
- **SIE/OIS** — `agentic/v0.14.0-sie-ois-spatial-foundation` at `fb312bd5316f01f6adbf8aa2c1e2a48c987029c07e925a56cc764bbf08def6b8`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/8); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50662991795).
- **ODE** — `agentic/v0.15.0-ode-grating-feasibility` at `a269f659c06189e4932a4fab0f01da26b05674b11645ff0201709321157f801e`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/10); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50671700897).
- **IIPE/NIRA** — `agentic/v0.16.0-iipe-nira-evaluation` at `b3526d870c4575f3dc7b58e9e2676262d8cac2d33b93cd28d5ab12d65e665f93`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/11); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50671972295).
- **CFR/KSOI/Federation** — `agentic/v0.17.0-cfr-ksoi-federation` at `26f302ffcba31ad21f5334913a658bf34ed20112f7f2bf10df1b5a9ae66e065a`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/12); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50672257347).
- **RDC/INT** — `agentic/v0.18.0-rdc-int-conformance` at `5cb0d12d184041061d02d7019ae57adfaf8af23b2d302fff67fcffa1fe2bfc1c`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/14); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50672494226).

## Full-tree validation

The integration workflow runs `python -m compileall -q src tests` and `PYTHONPATH=src python -m pytest -q` across all included node tests in the combined tree on Python 3.10–3.13. The node-specific green CI runs are useful component evidence, but only this composite workflow tests the merged tree. It does not run physical devices, GPU workloads, an RCWA/FDTD solver, or trained model evaluation.

## Functional and safety boundaries

- AIE, GIE/CIE, SIE/OIS, ODE, IIPE/NIRA, CFR/KSOI/Federation and RDC/INT are CPU reference contracts.
- Audio VAD is an untrained energy baseline; resampling is linear interpolation.
- Optical screening is scalar; the manifest has no pinned wave-optics solver result.
- IIPE returns a hypothesis only; CFR authorization remains a separate step.
- CFR provider delivery is at-least-once; external idempotency/reconciliation remains necessary.
- Federation identity verification is an input from a host trust adapter, not cryptographic verification implemented here.
- Virtual-bus percentiles are simulated, not hardware timing.

## Release gates

1. Review combined CI before accepting this branch.
2. Resolve the existing Apache-2.0 versus proprietary/research metadata inconsistency before broad merge.
3. Keep `main` unchanged until explicit review/merge approval.
4. Preserve local v0.12.0 ZIP, Git bundle and wheel; the archive and bundle are independent recoverability copies and the bundle has imported-archive ancestry, not upstream ancestry.


## ORANTHRA v0.20 research and engineering

See docs/ORANTHRA_V020_README.md for the RHWCC system architecture, neural/somatic reconstruction, optical/spatial engine, federated OS/connectivity, product ecosystem, dataset atlas, papers, agent prompts and test instructions. This release is additive to the v0.19 joined baseline. No trained model or hardware validation is claimed.


## ORANTHRA v0.21 — calibration and RDC organisation integration

The current umbrella review branch adds a reference-only RHWCC↔RDC organisation bridge, constitution-constrained supervisor-review proposals, CAL-C0–C5 evidence separation from CMD-C0–C3 authority, and a calibration governance chain:

- `src/oranthra/calibration_graph.py`: immutable calibration records, fingerprints, explicit dependency DAG, validity intervals and selective invalidation.
- `src/oranthra/calibration_journal.py`: durable status-transition events in CFR's hash-chained journal, with identity validation and idempotent restart replay.
- `src/oranthra/calibration_use.py`: consumer-specific required CAL levels and **per-level** evidence-class policies; a valid target requires valid ancestors and approved evidence for each level.
- Schemas and regression tests are under `schemas/` and `tests/`; design/acceptance notes are docs 55–60.

A calibration assessment or accepted calibration-use decision is not a command authorization, instrument attestation or proof of physical truth. The current v0.21 code/tests are submitted but not reproduced in this session. GitHub Actions runner-startup failures are tracked in [issue #24](https://github.com/INDRANIL1707/ORANTHRA/issues/24); recent jobs have failed before exposing executable steps or logs. Review the exact state in [PR #20](https://github.com/INDRANIL1707/ORANTHRA/pull/20). Keep hardware L0/L1/L2 locks open until calibrated P0 bench evidence supports numeric requirements and component selection.


## Spatial SDK v0.23.0 — review candidate

The spatial SDK increment adds a provider-neutral scene and localization contract under src/oranthra/spatial_sdk.py, with schemas and focused tests. It is deliberately separate from the OS-layer Sensorium increment: this package defines representation and adapters, not command authority, a new intelligence model, or physical drivers.

### Included

- **Scene snapshots:** bounded scene nodes with unique paths and strict direct-parent validation, transform convention, stage up-axis, metres-per-unit, capture time, uncertainty, source reference and optional allowlisted attributes. `SceneSnapshot.world_transform(path)` composes the captured local-to-parent chain.
- **OpenUSD adapter:** optional pxr traversal via Usd.Stage.Traverse() and UsdGeom.Xformable. USD-native transforms are normalized to the SDK's documented column-vector, local-to-parent convention; native axis and unit metadata are preserved.
- **LocalizationEstimate:** pose, frame IDs, timestamp uncertainty, calibration epoch, map ID, event provenance, tracking state and explicit scale status.
- **Separate provider adapters:** ORBSLAM3Adapter and VINSFusionAdapter normalize external bridge output into the same contract. They do not build, launch, embed or benchmark either native SLAM system.
- **Versioned schemas and tests:** JSON Schema 2020-12 contracts and synthetic/fake-stage tests for provenance, transforms, covariance, scale state, provider identity and bounded traversal. Canonical repository schemas are mirrored as installed package resources under `src/oranthra/schemas/`; the suite verifies byte-for-byte parity and validates emitted payloads.
- **Research register:** [v0.23 spatial SDK research, licensing and evaluation plan](docs/research/SPATIAL_SDK_RESEARCH_REGISTER_v0.23.md).

### Local development

The repository uses a src/ package layout. From a Python 3.10+ environment:

```bash
python -m pip install -e '.[test]'
python -m compileall -q src tests
python -m pytest -q
```

OpenUSD bindings are optional:

```bash
python -m pip install -e '.[openusd]'
```

A minimal `.usda` fixture and optional live `pxr` integration test are committed. The test was skipped in the recorded local run because `pxr.Usd` is not installed; run with the `openusd` extra before marking live integration complete. The fake-stage test is not a substitute. The optional SLAM adapters expect a versioned mapping emitted by a separately managed process/device bridge.

### Reproducible trajectory evaluation

The package also includes a trajectory evaluator for timestamp-matched translation/rotation ATE and RPE, with explicit NONE/SE3/SIM3 alignment and hashes for the input configuration and evaluation protocol. The deterministic synthetic smoke experiment is runnable with:

```bash
PYTHONPATH=src python examples/spatial_sdk_synthetic_experiment.py --output experiments/spatial_sdk_v0.23/trajectory_eval_synthetic_v1.json
```

The recorded synthetic SE3 and SIM3 cases recover their injected transforms to floating-point tolerance. These are evaluator tests, not SLAM accuracy results. SIM3 removes scale error and must not be presented as metric-scale accuracy. A pinned native dataset run remains a separate acceptance gate.

### Coordinate and safety contract

Pose translation is expressed in metres. Quaternion order is x,y,z,w. Covariance order is [x,y,z,rotation_x,rotation_y,rotation_z], where rotation values are radians. Every pose states its world/body frames, timestamp uncertainty, calibration epoch, map identity, source event references, tracking state and scale status. `world_transform(path)` composes local transforms in stage units; `world_transform_meters(path)` converts world-space translation using the stage's `meters_per_unit` metadata. Consumers must use an explicit calibrated frame transform before joining a SLAM pose with a scene frame. Metric scale must not be inferred from monocular output without external scale evidence.

A localization estimate is evidence, not a command or permission. Command approval remains in the OS-layer policy boundary. This increment does not claim real-device calibration, native SLAM execution, trajectory accuracy, end-to-end latency or safety qualification.

### Licensing and review

The ORB-SLAM3 and VINS-Fusion upstreams state GPLv3 terms; these adapters define data contracts without copying upstream implementation code. Review the exact native dependency, linking/distribution strategy and notices before shipping a combined product. OpenUSD's current licence and third-party notices must also be checked for the selected release.

This branch is stacked on the ORANTHRA v0.22 Sensorium review branch. It must not be merged independently onto main until the stack and repository-wide validation are reviewed. GitHub Actions are deferred while the repository's included compute allowance is exhausted; only explicitly recorded local results should be treated as test evidence.


## Spatial SDK v0.24 — reproducible validation node

The v0.24 branch adds the execution harness for the outstanding v0.23 validation gates. This branch is a draft review candidate; native builds, live OpenUSD and real-dataset metrics are **not marked passed** until an authorized cloud runner produces the expected evidence.

- Research ledger: docs/research/REPRODUCIBLE_SPATIAL_VALIDATION_v0.24.md
- Pinned toolchain manifest: toolchains/spatial_validation_manifest.v1.json
- SDK/OpenUSD notebook (Python 3.10+): notebooks/ORANTHRA_SDK_OpenUSD_Validation_v0.24.ipynb
- Native SLAM/KITTI notebook (Docker-capable Linux VM): notebooks/ORANTHRA_Native_SLAM_KITTI_Benchmark_v0.24.ipynb
- Self-hosted runner workflow: .github/workflows/spatial-validation-self-hosted.yml
- Overall supermaster prompt: prompts/SUPERMASTER_ORANTHRA_SPATIAL_VALIDATION_v0.24.md
- Cloud native SLAM agent prompt: prompts/CLOUD_NATIVE_SLAM_AGENT_v0.24.md
- Notebook validation agent prompt: prompts/NOTEBOOK_VALIDATION_AGENT_v0.24.md

### SDK and live OpenUSD acceptance

In a Python 3.10+ environment with internet access, run:

    bash scripts/spatial_validation/run_sdk_validation.sh

This performs source compilation, full repository tests, strict real-pxr verification of the committed USD fixture, the synthetic evaluator experiment, wheel build, isolated-wheel installation and wheel tests. The live OpenUSD verifier must produce PASS; absence of pxr or a skipped pytest is not acceptance.

### Native engine and KITTI acceptance

On an owner-controlled x86_64 Linux host with Docker, sufficient RAM/disk and user-provided KITTI Odometry data, run:

    KITTI_ROOT=/absolute/path/to/kitti
    ORANTHRA_ARTIFACT_DIR=/absolute/path/to/artifacts/spatial_validation
    BUILD_JOBS=4 KITTI_SEQUENCE=00
    bash scripts/spatial_validation/run_native_kitti.sh

The runner pins ORB-SLAM3, VINS-Fusion and Pangolin commits. ORB-SLAM3 is exported with timestamped TUM poses so unlocalized frame omissions cannot silently shift pose indices; VINS-Fusion must emit exactly one pose row for every KITTI timestamp. The evaluator reports translation ATE/RPE in metres and rotation errors in radians with explicit SE3 alignment. Native compile is not a dataset run, synthetic accuracy is not a SLAM benchmark, and sequence 00 is stereo-only—not visual-inertial validation.

GitHub-hosted Actions may remain unavailable while the owner’s compute allowance is exhausted. The workflow therefore targets a dedicated owner-controlled self-hosted runner labelled orantha-spatial-validation. It is manual-only and does not require GitHub-hosted runner minutes. Never place datasets, tokens, native binaries or expanded vocabulary files in the source repository.

### Evidence vocabulary

Every acceptance gate must be classified as PASS, FAIL, BLOCKED or NOT RUN. Retain the source commit, upstream commits, container image identity, commands, exit codes, dataset/config hashes, raw trajectory hashes, logs and artifact bundle checksum. No cloud/native result is assumed by the existence of these scripts or notebooks.


## Spatial SDK v0.25 — EuRoC stereo-inertial validation node

This follow-on adds an executable stereo-camera + IMU validation path, kept separate from the v0.24 KITTI stereo-only profile.

- EuRoC research/evidence register: docs/research/EUROC_STEREO_INERTIAL_VALIDATION_v0.25.md
- Cloud notebook: notebooks/ORANTHRA_EuRoC_VIO_Benchmark_v0.25.ipynb
- Agent handoff: prompts/EUROC_VIO_AGENT_v0.25.md
- Native runner: scripts/spatial_validation/run_native_euroc.py
- Dataset validator: scripts/spatial_validation/verify_euroc_dataset.py
- Timestamp-preserving raw-data-to-ROS-bag converter: scripts/spatial_validation/euroc_to_rosbag.py
- VINS pose recorder: scripts/spatial_validation/record_vins_odometry.py
- Host-side evaluator: scripts/spatial_validation/evaluate_native_euroc.py
- End-to-end wrapper: scripts/spatial_validation/run_native_euroc.sh
- Owner-controlled workflow: .github/workflows/euroc-vio-self-hosted.yml
- Self-hosted runner/cloud setup: docs/CI_SELF_HOSTED_SPATIAL_VALIDATION_SETUP_v0.25.md

### Environment and invocation

Use a Docker-capable x86_64 Linux runner with the pinned native image and provide a locally extracted EuRoC sequence root (for example MH_01_easy). Choose the matching ORB-SLAM3 timestamp file for that sequence. Use the notebook or the native runner directly:

    python3 scripts/spatial_validation/verify_euroc_dataset.py --sequence-root /path/to/MH_01_easy --output artifacts/euroc_integrity.json

The end-to-end native wrapper is run on a Docker-capable host with a matching sequence-specific timestamp file. Example: set EUROC_SEQUENCE_ROOT, ORB_EUROC_TIMESTAMP_FILE=MH01.txt and ORANTHRA_ARTIFACT_DIR, then run bash scripts/spatial_validation/run_native_euroc.sh. The native manifest distinguishes dataset integrity, native process status, timestamp matching and coverage. Evaluate only when the native manifest says PASS:

    python3 scripts/spatial_validation/evaluate_native_euroc.py --native-output /path/to/native_euroc --schema schemas/trajectory_metrics_v1.schema.json --output /path/to/euroc_metrics_v1.json

### Evidence boundary

The scripts/notebook are an authored execution node, not a claim that the pinned engines have already run. Real EuRoC integrity, ROS-bag conversion, native ORB-SLAM3/VINS-Fusion runs, ATE/RPE and repeatability remain **NOT RUN** until an authorized cloud runner produces the expected files and hashes. The VINS odometry frame labels and the pose-to-ground-truth convention must be independently reviewed before interpreting a comparison. EuRoC results must not be mixed with KITTI stereo-only results.
