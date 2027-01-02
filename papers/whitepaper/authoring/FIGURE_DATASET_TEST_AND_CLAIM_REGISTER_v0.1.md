# ORANTHRA White Paper — Figure, Dataset, Test and Claim Registers

**Revision:** 0.1  
**Purpose:** define visual, data and result artifacts required by the master paper.  
**Status:** planned register. Entries are requirements until linked to actual artifacts.

---

## 1. Stable artifact identity and traceability

Use stable identifiers:

| Prefix | Artifact |
|---|---|
| CLM | Technical/product claim |
| REQ | Product or subsystem requirement |
| ADR | Architecture decision record |
| FIG | Figure or diagram |
| TAB | Technical table |
| DAT | Dataset or data collection |
| EXP | Experiment or measurement campaign |
| TST | Software, model, simulation or hardware test |
| RES | Result record |
| RSK | Risk, hazard or failure mode |
| SRC | Literature, standard, datasheet or external source |
| DEC | Product-owner decision |

Every figure, table, dataset, test and result must map to at least one chapter and one claim or requirement. IDs are stable: supersede records instead of silently reusing an ID.

### 1.1 Claim record

| Field | Meaning |
|---|---|
| claim_id | Stable ID, e.g. CLM-OPT-004 |
| statement | Atomic, falsifiable claim |
| scope | Product revision, configuration and environment |
| claim_class | Requirement, design, analytical, software, simulation, measurement, human study or qualification |
| evidence_class | Type of evidence supporting it |
| status | Proposed, authored, tested, simulated, measured, human-evaluated, integrated or qualified |
| assumptions | Conditions required for the claim |
| sources | Repository path, commit hash, primary literature or source ID |
| verification | Test/experiment and acceptance rule |
| falsifier | Observation that would invalidate the claim |
| limitations | Confounds, exclusions and unresolved issues |
| paper_location | Chapter, figure or table IDs |

### 1.2 Requirement state vocabulary

Use the existing product requirements seed vocabulary:
- **R — approved requirement:** owner-approved, measurable and tied to an acceptance test.
- **H — hypothesis:** candidate target/design statement to be tested.
- **A — assumption:** analysis input with range and sensitivity.
- **M — measurement:** captured with identified equipment, calibration, conditions, uncertainty and raw hash.
- **S — source claim:** specification or claim from an external source, with conditions and attribution.

Do not promote H/A/S into M or R without owner decision and evidence.

---

## 2. Planned figure register

The following are figure slots. Their presence does not mean artwork or experiments already exist.

| ID | Working title | Type | Chapter | Required source/evidence | Release condition |
|---|---|---|---:|---|---|
| FIG-001 | Fragmented versus reality-based interaction journey | User journey | 1–2 | Explicit workflows and assumptions | Not presented as empirical comparison |
| FIG-002 | Human–environment–device–compute loop | System concept | 2 | Product interaction semantics | Every edge has defined meaning |
| FIG-003 | Observation-to-outcome lifecycle | State diagram | 2, 4, 10 | Typed interaction contracts | Authority and failure transitions defined |
| FIG-004 | ORANTHRA product context and four deployment domains | System context | 3, 5 | Canonical system boundary | Node names and responsibilities reconciled |
| FIG-005 | Flagship engineering-inspection sequence | Sequence diagram | 4 | Scenario and device/application endpoints | Normal, ambiguous and failure path included |
| FIG-006 | Physical and logical architecture | Block diagram | 5 | System architecture/interface inventory | Local/remote/optional paths explicit |
| FIG-007 | Sensor event-time and evidence pipeline | Dataflow/timing | 6 | Event contract and clock semantics | Capture and receive times distinguished |
| FIG-008 | Spatial coordinate-frame graph | Frame graph | 7 | Frame definitions and calibration dependencies | Axes, handedness and transform convention approved |
| FIG-009 | Spatial pipeline and relocalization | Block/state | 7 | Implementation and fault behavior | Tested/proposed functions labelled |
| FIG-010 | ODE optical functional path | Optical schematic | 8 | Optical design source | Planes/components defined; no fake raytrace |
| FIG-011 | OIS inward/outward measurement geometry | Optical/sensor layout | 8 | CAD/sensor layout and calibration plan | Concept vs installed hardware distinguished |
| FIG-012 | Eye-box and FOV metrology geometry | Test apparatus | 8 | Measurement procedure/coordinates | Aperture, pupil, field and instrument explicit |
| FIG-013 | Visor mechanical architecture | CAD exploded/section | 8, 12 | Editable CAD source and revision | Concept geometry labelled |
| FIG-014 | Neural/physiological acquisition and quality path | Block diagram | 9 | Acquisition architecture/channel specs | EEG/EOG/sEMG distinct |
| FIG-015 | Runtime, task state and capability boundary | Architecture | 10 | Runtime interfaces/authority contract | Inference cannot authorize effects |
| FIG-016 | Connectivity planes and node links | Network/system diagram | 11 | Link contracts/transport candidates | Control/data/time/management separated |
| FIG-017 | Compute placement and task handoff | Sequence/decision diagram | 11 | Workload contracts/runtime source | State migration/recovery defined |
| FIG-018 | Power tree and thermal path | Engineering schematic | 12 | Rail ledger and thermal model | Assumptions and measurements distinguished |
| FIG-019 | Mechanical/optical/electrical datum dependencies | Dependency graph | 12 | CAD datums and calibration docs | Invalidation triggers explicit |
| FIG-020 | Safety and independent source-disable boundary | Safety diagram | 14 | Hazard analysis/control architecture | No claim of tested interlock without evidence |
| FIG-021 | Verification and evidence ladder | Process diagram | 15–16 | Test taxonomy/acceptance rules | Authored/simulated/measured/qualified distinct |
| FIG-022 | Product maturity ladder | Roadmap | 16 | Approved stage gates | Dates marked planning windows |
| FIG-023 | Optical measured trade-space | Data plot | 8 | Comparable normalized candidate measurements | No plot until comparable raw data exists |
| FIG-024 | Spatial validation error distributions | Data plot | 7 | Dataset, ground truth and analysis | Split/ground truth/uncertainty stated |
| FIG-025 | Interaction task performance and failure analysis | Data plot | 4, 13 | Controlled trial or user study | Sample size/protocol shown |
| FIG-026 | Latency distribution across system path | Data plot | 6, 10, 11 | Hardware-triggered or trace-derived clocked measurement | Start/end event and clock uncertainty stated |
| FIG-027 | Power versus task duty cycle | Data plot | 12 | Rail-level instrumented traces | Load and thermal condition stated |
| FIG-028 | Thermal transient and steady-state response | Data plot | 12 | Instrumented thermal experiment | Sensors, ambient and boundary conditions stated |

### 2.1 Figure rules

- Prefer original, editable diagrams over stock imagery.
- Use one visual grammar and stable labels.
- Do not let visual polish conceal unknown engineering details.
- Distinguish conceptual illustration, CAD concept, simulation, bench photograph and product photograph.
- Every result plot must be generated by a committed script from a committed or versioned dataset.
- Plot distributions/raw observations where relevant, not only smoothed curves or averages.
- Show uncertainty, sample count and baseline where relevant.
- Never make an image look like a measurement if it is not one.
- External images require source, license and usage conditions.
- Internal hardware photographs require prototype ID, date, setup and editing metadata.
- Generated artwork is only concept visualization; never use it as measured engineering evidence.

---

## 3. Dataset registry plan

### 3.1 Dataset classes

- **PUBLIC_EXTERNAL:** public dataset with exact source, version and license confirmed.
- **INTERNAL_CAPTURE:** project-acquired data under documented protocol.
- **SYNTHETIC:** generated by an identified model, script and parameter set.
- **DERIVED:** processed from one or more parent sources.
- **REFERENCE_FIXTURE:** deterministic calibration/regression input, not representative user data.

### 3.2 Dataset categories by domain

These are data needs, not approved dataset selections.

| Domain | Candidate content | Required metadata | Main leakage/validity risk |
|---|---|---|---|
| Spatial/VIO | Camera/IMU sequences, calibration targets, motion and ground truth | Intrinsics/extrinsics, IMU rate, synchronization, trajectory reference, environment | Sequence overlap, calibration mismatch, domain shift |
| Eye/gaze | Eye images, gaze targets, eye/head pose | Camera geometry, illumination, participant/session, target and gaze reference | Subject/session leakage, camera mismatch |
| EEG | Multichannel EEG, event markers and task labels | Electrode montage, reference, sampling, filters, participant/session, quality | Window leakage, session contamination, preprocessing leakage |
| EOG | Eye-movement signals and event labels | Placement, reference, sampling, calibration and artifact labels | EOG confused with gaze ground truth or EEG intent |
| sEMG | Muscle activity and gesture/effort labels | Sensor placement, channel, sample rate, gain, task and subject/session | Placement sensitivity, subject leakage, movement artifacts |
| Audio/voice | Speech/commands and acoustic conditions | Language, microphones, sampling, noise, consent and transcript provenance | Identity/privacy, room/phrase leakage and transcription uncertainty |
| Environment/object | Object geometry, labels, technical documents and spatial anchors | Source/license, object identity/revision, coordinates and annotation provenance | Stale documentation, false identity, geometry mismatch |
| Runtime/connectivity | Event traces, link measurements, task/provider receipts | Device/software versions, timestamps, clock maps, load, payload and injected faults | Replay bias and hardware/configuration mismatch |
| Optical | Simulated fields, bench images, photometry, MTF and pupil scans | Wavelength/spectrum, polarization, field angle, aperture, plane, pupil location, instrument calibration | Incommensurable conditions, synthetic/physical mismatch |
| Human factors | Task times, errors, workload and comfort responses | Protocol, consent, participants, task order, environment, questionnaire version | Small samples, order effects, demand effects, poor representativeness |

### 3.3 Candidate public sources

A candidate source may be added only after the data steward verifies exact version, license, terms, acquisition protocol, channels, timestamps, labels and suitability for the generalization claim. Existing spatial validation work references a public visual-inertial sequence source; its exact release, split policy and provenance must be checked before any figure is included in the paper.

Do not list dataset names merely to look comprehensive. Prefer a small number of technically appropriate, well-documented sources over a large uncurated list.

### 3.4 Dataset datasheet template

For every dataset, answer:

1. What motivated its creation or use?
2. Who created/collected it, and under what authority?
3. What does it contain (subjects, sessions, samples, sensors, labels, units)?
4. How was it collected (apparatus, environment, timing and calibration)?
5. What transformations, filtering, annotation or exclusions were applied?
6. What is the intended use and what uses are inappropriate?
7. What are the license, access, redistribution and citation terms?
8. How are splits grouped, and how is leakage prevented?
9. What biases, missingness, artifacts and limitations are known?
10. How will it be versioned, maintained, withdrawn or deleted?
11. Which code, experiments, plots and paper claims depend on it?

No human data is collected without the appropriate consent, privacy and ethics process.

---

## 4. Experiment and test register

Every planned test needs an EXP or TST record before execution. Every reported output needs a RES record. Failed, negative and inconclusive results must be retained.

### 4.1 Test classes

| Class | Meaning | Example |
|---|---|---|
| T0 — Static/source audit | Static type, schema, source or configuration inspection | Schema validation |
| T1 — Unit/contract | Isolated function and interface behavior | Clock map, parser, state transition |
| T2 — Integration | Multiple modules in an executable workflow | Runtime plus application adapter |
| T3 — Simulation | Model-generated result under stated assumptions | Optical/thermal model, synthetic sensor |
| T4 — Bench measurement | Physical measurement with calibrated equipment | Eye-plane photometry, trigger latency |
| T5 — Human evaluation | Approved participant experiment | Task completion, signal usability |
| T6 — Integrated qualification | Complete defined product configuration | End-to-end workflow under operating corners |

T0–T2 are not physical performance evidence. T3 does not validate a physical model without correlation. T4 is not automatically representative of human use. T5 with a small exploratory sample is not population-level proof. T6 is limited to the tested configuration and operating envelope.

### 4.2 Experiment protocol

Every experiment begins with:
- EXP ID and title;
- question and falsifiable hypothesis;
- linked CLM/REQ IDs;
- owner and independent reviewer;
- equipment/software/hardware configuration;
- dataset and license/consent references;
- apparatus, instruments and calibration;
- procedure and environmental conditions;
- metrics and units;
- baseline/comparator;
- sample size and statistical plan;
- acceptance and stopping rules;
- hazard/ethics review where needed.

### 4.3 Result record

Every result record must include:
- RES ID and EXP/TST ID;
- exact Git commit and source branch/tag;
- environment and dependency lock;
- device/firmware/driver/model/optics/calibration revision;
- command or laboratory procedure;
- random seed and nondeterminism notes;
- input data ID, split, hash and exclusions;
- raw output/log paths and cryptographic hashes;
- analysis script and version;
- metric values, units, sample size and uncertainty;
- baseline and comparator conditions;
- acceptance rule and outcome;
- deviations, anomalies, failures and limitations;
- independent reviewer and review status.

### 4.4 Metric rules

- **Latency:** define start/end events, clock source, clock uncertainty, sample count, distribution, p50/p95/p99/max and dropped/time-out samples.
- **Spatial accuracy:** define reference frame, ground truth, alignment method, translation/rotation error, drift and relocalization handling.
- **Optics:** define wavelength/spectrum, polarization, field, pupil, aperture, measurement plane, ambient and instrument calibration.
- **Neural interaction:** state channel montage/placement, filters, windowing, baseline, held-out unit, false activations per hour, abstention and per-session/user variability.
- **Runtime reliability:** event loss, duplicate/reorder, state invariants, provider receipt and idempotency outcomes.
- **Connectivity:** payload size, link, distance, interference, load, throughput, tail latency, jitter, loss and power.
- **Human factors:** protocol, participant count, task order, validated instrument, missing responses and effect uncertainty.

A value without a declared measurement boundary and unit is not a result.

---

## 5. Initial proposed experiment matrix

These are proposed campaigns. None is implied to have been executed.

| EXP ID | Question | Baseline/comparison | Core metric | Required evidence |
|---|---|---|---|---|
| EXP-HCI-001 | Does context-aware interaction reduce task interruption? | Native application workflow | Task completion, time, context switches, corrections | Controlled task and trace |
| EXP-INT-001 | Can evidence association resolve target ambiguity safely? | Single-modality and naive-fusion baselines | Target accuracy, abstention, false activation | Held-out task traces |
| EXP-SPAT-001 | Does spatial pipeline maintain registration under motion? | Ground-truth trajectory/fixture | Translation/rotation error, drift, pose age | Sequence data/reference |
| EXP-SPAT-002 | How does calibration change after reassembly/temperature? | Same unit before/after controlled condition | Transform residual and covariance | Physical metrology |
| EXP-OPT-001 | Which candidate combiner has best task-relevant trade-off? | Candidates at common eye-plane conditions | FOV, eyebox, eye-plane luminance, MTF, distortion, efficiency | Calibrated optical bench |
| EXP-OPT-002 | How uniform is eyebox over position and field? | Reference target and pupil stage | 2D luminance/contrast/MTF map | Pupil scan with raw data |
| EXP-NEU-001 | Does physiological/neural input add task value? | Conventional plus gaze/voice/gesture baseline | Incremental task gain, false activations, abstention | Correctly split dataset or approved trial |
| EXP-NEU-002 | Does performance transfer across sessions/users? | Within-session versus held-out session/user | Calibration burden, performance drop, false activation | Grouped splits and participant results |
| EXP-CONN-001 | Are link planes robust under congestion/loss? | Reference transport and controlled load | Tail latency, jitter, loss, recovery | Reproducible network tests |
| EXP-SYS-001 | Does end-to-end workflow degrade safely? | Nominal versus injected faults | Task completion, safe-state correctness, recovery time | Integrated fault injection |
| EXP-PWR-001 | Does physical partition meet energy/runtime goals? | Measured workload profiles | Rail energy, average/peak power, temperature | Instrumented power bench |
| EXP-HF-001 | Is interaction comfortable and controllable? | Conventional and ORANTHRA task conditions | Workload, errors, discomfort, trust | Approved human-factors protocol |

---

## 6. Evidence bundle layout

Recommended layout for each campaign:

    evidence/experiments/<EXP-ID>/<run-id>/
      manifest.json
      raw/
      processed/
      analysis/
      results.json
      report.md
      figures/
      review.md

- manifest.json: configuration, commit, dataset, protocol and instrument IDs;
- raw/: immutable originals or pointers to restricted storage;
- processed/: derived files with parent hashes;
- analysis/: scripts/notebooks and environment lock;
- results.json: machine-readable metrics and uncertainty;
- report.md: human-readable procedure and interpretation;
- figures/: generated plots with source scripts;
- review.md: reviewer notes and decision.

Large or sensitive datasets should not be committed directly. Store stable IDs, permitted access route, version and hashes. Public distribution requires license and privacy review.

---

## 7. Current evidence boundary to preserve

The 24 December 2026 ORANTHRA v0.7.0 archive reproduction report records:
- 171 tests passed;
- 17 JSON Schemas passed meta-validation;
- nine notebook code-cell sets parsed/compiled;
- package checks passed;
- deterministic dry-run passed;
- wheel build and clean-target import passed.

The demo uses injected deterministic test inference, causes no external provider side effect and does not establish trained-model performance, real sensor acquisition or live multimodal product operation.

Current eyewear/optical files contain architecture, CAD concepts, reference models, notebooks and proposed measurement protocols. They do not by themselves establish a manufactured visor, characterized eye-plane optical performance or safety qualification.

OS/runtime and connectivity files include architecture proposals and software reference work. They do not establish a production OS, complete driver stack, validated external trust provider or product-wide end-to-end operation.

Before any statement is copied into a public paper, re-run or re-verify the exact code snapshot and create a result record linked to the current commit. The 24 December archive audit is not evidence for later unreviewed PR heads.

---

## 8. Review questions for every published figure/table

1. Can the reader identify concept, architecture, simulation, bench result or product photograph?
2. Is editable source or image provenance available?
3. Are axes, units, frames, conditions and legends complete?
4. Is data/source revision identified?
5. Does the figure imply integration or validation that does not exist?
6. Does it agree with adjacent prose and interface definitions?
7. Are uncertainty, sample count and baseline shown where relevant?
8. Can it be regenerated or independently audited?
9. Are external images/data licensed for intended use?
10. Does it disclose sensitive or personal information?
