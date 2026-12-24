# F06 — Evidence-Driven Qualification: Metrology, Proof Levels and Guard-Banded Acceptance for ORANTHRA

**Series:** ORANTHRA Foundational Architecture Papers  
**Version:** 1.0-draft  
**Date:** 24 December 2026  
**Status:** verification-method proposal; no P0 physical experiment or product acceptance is claimed.

## Abstract

A distributed human–world–compute architecture combines software contracts, signal inference, optical and mechanical subsystems, heterogeneous compute, external providers and human interaction. Its claims cannot be qualified by a single passing test suite or a collection of screenshots. This paper specifies a claim- and artifact-centered qualification method for ORANTHRA. It separates evidence class from verification status, requires explicit source/version/units/uncertainty for every claim, and links requirements to tests, raw artifacts, hashes, review and acceptance decisions. A guard-banded rule distinguishes pass, fail and indeterminate outcomes when measurement uncertainty overlaps a limit. The paper also specifies a staged proof programme for the first integrated visor interaction: a virtual/executable level that validates deterministic contracts and injected failures, followed by direct physical bench measurement using an artificial eye/pupil fixture and independent time/pose/optical metrology. The current repository describes this decomposition provisionally; the exact original owner-defined terminology for “two-level direct experimental proof” has not yet been recovered and must not be silently frozen. The qualification framework covers software/schema tests, native solver execution, simulation, bench measurement, human factors and product-release evidence as separate layers. The proposed method is intended to prevent a model, script, hash, render or local test from being promoted into a physical performance or safety claim.

## 1. Qualification problem

A complex system can appear complete in a diagram while still lacking a calibrated optical bench, reliable clock mapping, source-disable interlock, device-side permit enforcement or durable outcome reconciliation. Conversely, a subsystem may have excellent local test coverage but not meet system-level latency, energy or usability requirements.

Qualification must answer four separate questions:

1. **What is claimed?** A precise property with units, boundary conditions, scope and owner.
2. **What evidence supports it?** Source, derivation, software test, simulation, measurement, statistical inference or external publication.
3. **What was actually verified?** Exact command, environment, version, calibration, test record, reviewer and artifact.
4. **What decision is justified?** Pass, fail, indeterminate, deferred or not tested under an approved rule.

A status label such as “validated” is meaningless unless it identifies the claim, evidence class, configuration, requirement and boundary.

## 2. Evidence class and verification status

### 2.1 Evidence classes

The RCPA-MF research protocol provides a useful claim taxonomy. For ORANTHRA, retain the following distinctions:

| Class | Meaning | Example |
|---|---|---|
| E1 — Measurement | Instrument-level observation with raw data, calibration and uncertainty | Photodiode-recorded capture-to-photon interval |
| E2 — Statistical inference | Inference from a specified dataset and analysis | Held-out participant performance with interval estimates |
| E3 — Mathematical result | Theorem or derived consequence conditional on assumptions | Proved queue invariant or analytical bound |
| E4 — Physical mechanism | Explanatory mechanism supported by observation and successful tests | Measured thermal deformation explaining registration drift |
| E5 — Developed theoretical framework | Mathematically specified proposal with incomplete or non-unique empirical support | RHWCC or KEI architecture hypothesis |
| E6 — Foundational conjecture | Exploratory proposition not yet operationalized | A new substrate or computation mechanism proposal |

A paper may contain several classes; tag individual claims, not the whole manuscript with one label.

### 2.2 Verification status

Verification status is a separate axis:

- **PROPOSED:** contract, requirement or protocol written, not executed.
- **AUTHORED:** source code, schema, CAD or notebook created.
- **LOCALLY_TESTED:** named local test command executed on a named environment.
- **CI_TESTED:** exact hosted workflow run and job passed.
- **SIMULATED:** specified simulation engine actually executed with inputs, model/version and outputs retained.
- **MEASURED:** physical instrument data collected with calibration and uncertainty.
- **REVIEWED:** independent technical review completed and recorded.
- **ACCEPTED:** authorized owner approved the claim against a requirement and evidence rule.
- **RELEASED:** product/configuration release decision made under the relevant release process.

These statuses are not interchangeable. A local unit test does not make a claim MEASURED. A model script does not mean SIMULATED. A successful simulation does not mean MEASURED. A SHA-256 hash does not mean that the hashed content is true.

## 3. Claim-to-evidence chain

Each claim should have a stable identifier, such as CLM-OPT-001, and contain:
- exact proposition and system boundary;
- requirement ID, units and acceptance direction;
- applicable hardware/software configuration;
- operating conditions and validity range;
- source literature/datasheet/standard or internal artifact;
- method, instrument/solver and calibration/version;
- raw data, report and artifact hashes;
- analysis code, environment and tolerances;
- uncertainty model and coverage factor;
- result and evidence class;
- independent reviewer and decision authority;
- unresolved assumptions, exclusions and expiry/retest triggers.

A requirement-to-evidence chain is:

**Requirement → Claim → Test/Analysis Procedure → Execution Record → Raw Artifact → Analysis Result → Independent Review → Acceptance Decision.**

Links must be stable and content-addressed where possible. If the source changes, the associated decision is invalidated or re-reviewed according to its change-impact rule.

## 4. Source and artifact integrity

For every artifact, retain:
- exact path and repository/ref/commit;
- content hash (e.g., SHA-256);
- creation time and tool version;
- command, arguments and environment;
- input artifact IDs and their hashes;
- schema/version and units;
- raw output and derived output links;
- whether the artifact is original, transformed, synthetic or imported;
- who or what executed the procedure;
- reviewer and acceptance state.

The v0.6.4 content-addressed verifier and path-containment/measurement importer are useful integrity controls. They can prove that the file evaluated is byte-identical to the file referenced and that a required record exists. They cannot prove sensor calibration, source truth, instrument correctness, independence or scientific validity. Evidence importer success is not measurement acceptance.

## 5. Guard-banded measurement decisions

Let \(x\) be a measured quantity, \(u_c\) its combined standard uncertainty, \(k\) the selected coverage factor and \(U=k u_c\) the expanded uncertainty for the declared coverage convention.

For an upper acceptance limit \(L\):

- **PASS** only if \(x+U\leq L\).
- **FAIL** if \(x-U>L\).
- **INDETERMINATE** if the uncertainty interval overlaps the limit.

For a lower acceptance limit \(L\):

- **PASS** only if \(x-U\geq L\).
- **FAIL** if \(x+U<L\).
- **INDETERMINATE** if the interval overlaps the limit.

For a two-sided interval \([L_1,L_2]\), pass only if the entire declared uncertainty interval is inside the acceptance interval. Other decision rules are possible but must be approved in advance and recorded.

The calculation must identify:
- measurand and measurement model;
- calibration uncertainty;
- resolution, repeatability and reproducibility;
- environmental and alignment contributions;
- trigger/clock uncertainty;
- sampling and estimator uncertainty;
- covariance/correlation terms;
- coverage factor and distribution assumptions.

Do not use a generic “±5%” unless it is derived and justified for the actual measurement. Do not retrospectively widen uncertainty to turn a failure into a pass.

## 6. P0-PRF-01: world-registered interaction proof

### 6.1 Research question

Can a calibrated optical/HCI system maintain a world-registered visual reticle under controlled headform/device motion with lower target-relative angular registration error and acceptable capture-to-photon latency than a conventional head-/screen-locked presentation, while correctly inhibiting or degrading when pose, clock, calibration, optical quality or interlock state is invalid?

This is not a demo-rendering test. It requires independent truth for motion, capture time and emitted photons, with the eye-plane geometry declared.

### 6.2 Staged proof decomposition

The current P0 protocol labels two levels:

- **Level V — virtual/executable proof:** deterministic geometry, replay, runtime/dataflow and fault-injection proof.
- **Level P — direct physical bench proof:** measured optical/temporal/registration behavior with calibrated instruments and an artificial eye/pupil fixture.

This is a provisional interpretation of the requested two-level proof structure. The exact original formulation from earlier user instructions was not recovered in the reviewed source branch. Do not rename or freeze this decomposition as the owner's canonical wording until reconciled.

### 6.3 Level V — virtual/executable proof

Required assets:
- versioned P0/P1 geometry and coordinate frames;
- camera/IMU trajectory with source counters, clock domain and reference pose;
- deterministic replay with declared noise, drift, exposure intervals, dropouts and resets;
- execution of the same typed event, calibration and presentation contracts intended for Node A;
- injected stale pose, wrong epoch/frame, calibration invalidation, missed deadline, queue contention and interlock fault;
- frozen predictive outputs and assumptions before any physical correlation run.

Exit condition: identical input and configuration produce deterministic state decisions; every fault produces the declared reject/degrade/fallback/no-op behavior; virtual prediction outputs and assumptions are frozen. This level cannot prove optical efficiency, eye-box, physical photons, fit, signal quality or eye safety.

Blender may be used for assembly, hinge motion and geometry visualization; it is not a wave-optics solver. A robotics simulation can model selected motion/pose aspects; it is not an optical propagation engine.

### 6.4 Level P — direct physical bench proof

Use an artificial eye/pupil fixture only. No human near-eye operation is permitted before a separate approved optical-safety assessment and applicable regulatory review.

Required instrumentation:
- calibrated motion/angle reference or tracker for fixture truth;
- camera/IMU native timestamp and hardware-trigger capture;
- trigger distributor with measured channel skew;
- independent photodiode at the declared eye-plane observation point;
- calibrated angular/registration camera or target apparatus;
- voltage/current/power measurement on each relevant rail;
- temperature sensors at display/optical, compute, bridge/temple and ambient nodes;
- pre/post instrument assurance records and raw-run manifest;
- independent source-disable observer/interlock state record.

Measure at least:
1. reference fixture motion to sensor exposure midpoint;
2. exposure to validated pose/covariance publication;
3. pose publication to presentation admission;
4. admission/late-latch to scanout;
5. scanout to detector-observed photons;
6. target-to-overlay angular residual at the declared eye plane;
7. thermal/mechanical state to registration residual and calibration validity.

Preserve source clocks and mapping uncertainty. Do not substitute host receive time. Record cable/trigger skew. Keep raw signals, failed runs and reassembly/thermal variations.

### 6.5 Competing conditions

| Condition | Presentation | Purpose |
|---|---|---|
| C0 | fixed screen-/head-locked reticle | conventional baseline and optical-path control |
| C1 | world-registered reticle using local camera/IMU pose and late-latch | candidate integrated path |
| C2 | deliberate stale/uncertain pose, reset, calibration or interlock injection | correctness of inhibition/degradation |

C0 and C1 use the same optical assembly, display mode, brightness target, fixture and measurement geometry where possible. C2 is a fault condition, not a performance competitor.

### 6.6 Outcomes and falsifiers

Primary metrics:
- target-relative angular registration error and uncertainty;
- capture-to-photon p50/p95/p99 and missed-frame proportion;
- pose age, clock/trigger uncertainty and dropout;
- stale/wrong-epoch presentation rate;
- correct fallback/inhibit behavior under C2;
- power, local temperature and thermal registration drift.

The architecture hypothesis is rejected or narrowed if C1 does not improve the baseline after measurement uncertainty, tail latency violates the approved task envelope, invalid state is displayed rather than inhibited, results only hold in simulation, or calibration/compute cost outweighs benefit. Numeric acceptance thresholds and sample counts require owner approval before collection.

## 7. Evidence gates by engineering domain

| Domain | Authored evidence | Required execution/measurement before acceptance |
|---|---|---|
| Software/API | schemas, unit tests, interface tests | target-platform integration, crash/replay and security tests |
| Sensor/time | clock model, replay, synthetic perturbations | hardware trigger, native timestamp and calibration measurements |
| Optical | analytic/ray/wave/RCWA/FDTD inputs | solver convergence plus calibrated eye-plane bench correlation |
| Mechanical/thermal | CAD and reduced-order models | material/fixture characterization, FEM/CFD if needed, thermal and deformation measurement |
| Spatial/VIO | adapters and benchmark harness | native OpenUSD/VIO engine execution on exact dataset/version; ATE/RPE and uncertainty |
| Neural/somatic | acquisition/decoder code and dataset manifest | receiver characterization, artifact controls and held-out user/session evaluation |
| IPP/hardware | Python behavioral reference, queue/descriptor tests | RTL simulation/formal analysis, FPGA/SoC measurements and fault-injection |
| Human factors | task protocol and interaction mock | approved participant protocol, consent, usability/workload and safety governance |

## 8. Spatial SDK and VIO qualification

The spatial SDK line has separate layers:
- provider-neutral scene, coordinate, localization and trajectory contracts;
- deterministic schema and contract tests;
- native OpenUSD and VIO engine integration;
- dataset conversion, exact sequences and calibration;
- trajectory evaluation with ATE/RPE, alignment convention, scale handling and uncertainty.

A skipped native-library test is not a native pass. A harness authored but not executed is PROPOSED/AUTHORED, not SIMULATED or MEASURED. EuRoC or KITTI dataset names do not prove data download, build, execution or metric correctness. Record exact sequence, camera/IMU calibration, timestamp handling, trajectory convention, alignment method and evaluator version.

## 9. Current acceptance state and known blockers

The recovered product co-design records describe a v0.6.4 acceptance and artifact-integrity increment, with proposed requirement groups and guard-banded decision rules. The current register reports the requirements as open rather than closed. The recorded local tests and evidence-importer checks do not imply physical qualification.

The inspected hosted GitHub Actions incidents had no runner execution (runner ID zero and no steps); these are compute/runner availability failures, not completed tests. Do not claim CI success from them.

The visor branch reports local Python/schema/notebook and OpenSCAD checks. It does not report a completed P0 physical optical test, eye-safety qualification or human study. The spatial SDK PR #32/#33 lines provide validation scripts and workflows but do not establish native OpenUSD/VIO or EuRoC execution in the reviewed record. The KEI PR #29 records a local reference suite but no hosted CI or production integration.

## 10. Human/biological and product safety boundary

No human near-eye optical operation is part of P0. Any later human study requires appropriate informed consent, approved safety review, recruitment criteria, exclusion/stop rules, data governance and a calibrated instrument/test protocol. Neural/physiological data handling requires separate privacy/retention controls. A user study cannot substitute for optical safety evaluation, and a safety review cannot substitute for evidence that the interaction is useful.

No system should act on a participant's physiological or inferred intent without explicit interaction policy and operation-specific authority. A research decoder is not a medical device or general thought reader.

## 11. Publication and release gates

A manuscript can be published as an architecture proposal when its novelty boundary, assumptions, interface contracts, limitations and test plan are explicit. An empirical performance claim requires completed and independently reviewed data analysis. A product release claim requires separate engineering, reliability, safety, manufacturing, legal and release approvals.

For each external paper:
- source DOI/arXiv/version/publication date and journal status;
- exact paper/supplement and corrections reviewed;
- dataset release, license, instrument and checksum;
- cohort, splits, baseline, statistical method and uncertainty;
- code commit, environment and reproduction instructions;
- negative results and limitations;
- independent reviewer statement;
- disclosure/IP approval.

## References and source anchors

1. JCGM 100:2008(E), Evaluation of measurement data — Guide to the expression of uncertainty in measurement (GUM), together with JCGM 100:2008/Amd.1:2026 on nonlinearity in measurement models and the applicable GUM supplements. Select the method and coverage convention for each measurand; confirm institutional conformity-assessment policy before product acceptance. https://www.bipm.org/en/committees/jc/jcgm/publications.
2. NIST SP 800-207, Zero Trust Architecture, 2020. https://doi.org/10.6028/NIST.SP.800-207.
3. ISO 9241-210:2019, Human-centred design for interactive systems; confirmed current in 2025. https://committee.iso.org/standard/9241-210?browse=tc.
4. ORANTHRA, hardware/HAA-0.3/docs/verification/P0_WORLD_REGISTERED_INTERACTION_PROOF_v0.7.md.
5. ORANTHRA, hardware/HAA-0.3/experiments/P0_WORLD_REGISTERED_INTERACTION_PROOF_v0.7.json.
6. ORANTHRA, docs/product/ACCEPTANCE_DECISION_RULES_AND_ARTIFACT_INTEGRITY_v0.6.4.md and related v0.6.4 product-level co-design records on the product branch.
7. ORANTHRA, hardware/eyewear/docs/08_EVIDENCE_AND_TOOLCHAIN.md on the visor branch.
8. ORANTHRA, docs/50_DATASET_REPOSITORY_AND_PAPER_ATLAS_v0.20.md and docs/51_RESEARCH_PAPER_AND_EXPERIMENT_PROGRAM_v0.20.md on the system-codesign branch.
9. RCPA-MF, “00 — Research architecture and execution protocol,” Notion source page, 3 December 2026; evidence classes E1–E6, mandatory source and calculation records.
