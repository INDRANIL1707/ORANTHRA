# ORANTHRA Master White Paper — Chapter Authoring Briefs

**Revision:** 0.1  
**Parent:** ORANTHRA Master White Paper Outline v0.1  
**Purpose:** turn every chapter into a bounded research, engineering and writing assignment.

Every chapter owner must submit: (i) purpose and question, (ii) claim/source matrix, (iii) chapter draft, (iv) diagram/table sources, (v) evidence and dataset references, (vi) unresolved questions, (vii) failure/falsification analysis, and (viii) handoff note. Do not write unsupported Results sections.

---

## Front matter

### Abstract
Answer: What is ORANTHRA, what system problem does it address, what architecture is proposed, what has actually been built, and what remains unverified?

Include product definition, central HCI problem, system-level approach, physical/software domains, current evidence boundary and next engineering milestone. Do not include unmeasured performance, claimed complete wearable/BCI/OS, market traction or unsupported novelty.

### Executive technical summary
Give a specialist reader the product thesis, architecture, engineering approach, maturity and open risks in 1–2 pages. Include a compact status table. This is not a second marketing summary.

---

## Part I — Product and interaction thesis

### Chapter 1 — The human–computer interaction problem

**Questions**
- Which concrete interaction costs occur as people move between physical tasks, applications, devices and modalities?
- Which costs are measured, cited, observed in a controlled task or only hypothesized?
- Why does the gap require system-level coordination rather than a single app?

**Research and writing tasks**
- Define at least three representative task contexts and map their interaction sequences.
- Decompose interaction burden into task switching, command translation, context reconstruction, error/correction, information retrieval and action verification.
- Review HCI, spatial-computing, wearable and multimodal interaction prior art.
- Distinguish limitations of a product category from limitations of one implementation.

**Figures/tables**
- FIG-001: fragmented interaction journey versus proposed continuous journey.
- TAB-001: task, user, environment, modality, failure point and measurable cost.
- TAB-002: sourced prior-art comparison.

**Evidence:** literature and user-task study. Without a study, call the first workflow a hypothesis and specify the baseline study.

**Falsifier:** if a simpler app or conventional interface performs equivalently or better on completion, burden and reliability, this is not a convincing entry workflow.

### Chapter 2 — Reality-based interaction

**Questions**
- What does reality-based mean operationally?
- Which parts of the physical world are sensed, represented and acted upon?
- How are digital items associated with physical referents without confusing predictions with observations?

**Required content**
- Typed interaction ontology: observation, derived evidence, hypothesis, prediction, user intent, authority and outcome.
- Spatial and temporal validity.
- Correction, abstention and uncertainty.
- User authority and the difference between an interpreted request and an authorized effect.

**Figures/tables**
- FIG-002: human–environment–device–compute interaction loop.
- FIG-003: observation-to-outcome state machine.
- TAB-003: record classes, provenance, authority and expiry.

**Evidence:** formal contracts and executable reference tests where available.

**Falsifier:** if the semantic distinctions cannot be enforced through interfaces, state and logs, this is conceptual vocabulary rather than an architecture.

### Chapter 3 — ORANTHRA product definition

**Questions**
- What is the product boundary?
- Which experiences require coordinated system capabilities rather than one gadget?
- What belongs in the visor, body modules, compute puck and external ecosystem?

**Required content**
- Primary user hypotheses, environments, jobs-to-be-done and product modes.
- Scope, non-goals and deployment variants.
- Capability-to-subsystem-to-acceptance mapping.
- Product dependencies and what can operate independently.

**Figures/tables**
- FIG-004: product context and four physical domains.
- TAB-004: capability-to-subsystem-to-evidence matrix.

### Chapter 4 — Interaction lifecycle and experience model

**Questions**
- How does the system select a referent, resolve ambiguity, present interaction and recover?
- When is silent adaptation acceptable, and when must it ask?
- How does a user correct or reverse the system?

**Required content**
- At least one fully specified end-to-end scenario.
- Normal, ambiguous, stale-evidence, sensor-failure, network-loss, correction, cancellation, undo and outcome-verification paths.
- Confirmation policy based on consequence, reversibility and authority.
- User-visible feedback at each meaningful state transition.

**Figures/tables**
- FIG-005: sequence diagram for engineering/scientific inspection.
- FIG-006: interaction state machine, including abstain, clarify, cancel, retry and verify.
- TAB-005: action-risk and authorization matrix.

**Evidence:** executable trace and tests for implemented states; otherwise a state-machine proposal.

---

## Part II — Integrated system architecture

### Chapter 5 — System context and deployment architecture

**Questions**
- What are the physical and logical partitions?
- Which functions must remain local and deterministic?
- What happens if nodes or links disappear?

**Required content**
- Node A eyewear visor, Node B body modules, Node C compute puck/reservoir and Node D external ecosystem.
- Component responsibility matrix and interface inventory.
- Boot, discovery, admission, degraded and shutdown states.
- Optional elements and deployment variants.
- Clear boundary between the current host-backed implementation and intended physical deployment.

**Figures/tables**
- FIG-007: physical deployment diagram.
- FIG-008: logical service/dataflow partition.
- TAB-006: node responsibility and local/remote ownership.
- TAB-007: operating mode/failure/degraded-mode matrix.

**Falsifier:** if a critical safety or display function depends on remote inference, the partition is invalid.

### Chapter 6 — Sensing, evidence and temporal integrity

**Questions**
- How are heterogeneous sources represented and aligned?
- How are clock drift, reset, sample loss, buffering and late arrival handled?
- Can events be replayed without replacing capture-time with receive-time?

**Required content**
- Event envelopes, native ticks, clock maps, epochs, uncertainty, quality, calibration and provenance.
- Synchronization and timestamp uncertainty budget.
- Drop, reorder, late-data, duplicate and replay policies.
- Real schemas and tests, where available.

**Figures/tables**
- FIG-009: sensor-to-evidence pipeline with clock domains.
- FIG-010: timing diagram for capture, transfer, processing, presentation and receive timestamps.
- TAB-008: source characteristics, units, rates, clock and quality metadata.
- TAB-009: timing error budget and evidence status.

**Evidence:** schema validation, software tests, hardware-triggered clock measurements and sensor logs. Schema validation is not physical synchronization evidence.

### Chapter 7 — Spatial perception and environmental representation

**Questions**
- Which world representation is required for the first workflow?
- How are frames, transforms, calibration and uncertainty managed?
- What happens when tracking is lost or relocalization changes the frame?

**Required content**
- All frames, handedness, axis directions and transform naming.
- Camera/IMU calibration and time offset.
- Visual-inertial odometry and mapping pipeline.
- Object association, pose covariance and stale-state handling.
- Generalization claim before choosing data splits.

**Figures/tables**
- FIG-011: frame graph from mechanical datum through camera, world, eye and display.
- FIG-012: spatial pipeline and relocalization/failure path.
- TAB-010: calibration dependency and invalidation matrix.
- TAB-011: spatial metrics and dataset split unit.

**Evidence:** reproducible sequence validation, held-out environments, error distributions, ground-truth alignment and calibration records. Dataset benchmark results do not establish wearable product performance.

### Chapter 8 — Eyewear visor and optical architecture

**Questions**
- What optical field must be delivered at the eye and over which eye-position/eye-rotation/task envelope?
- Which architectures remain viable when efficiency, eyebox, field, distortion, colour, thickness, thermal, mass and manufacturability are considered together?
- How do sensing optics constrain display optics?

**Required content**
- Separate ODE output path and OIS input measurement path.
- Full optical functional chain: source, modulation, collection, relay, in-coupler, substrate, extraction, pupil expansion, combiner and eye.
- Measurement planes and photometric/radiometric quantities.
- Candidate branch comparison under common conditions.
- Prescription, fit, eye-relief and mechanical datum dependencies.
- Non-laser bench path and independent safe-off requirements before advanced source branches.

**Figures/tables**
- FIG-013: ODE optical path with interfaces and loss points.
- FIG-014: OIS inward/outward sensing geometry and calibration frames.
- FIG-015: eye-box/FOV measurement geometry.
- FIG-016: visor mechanical envelope and exploded/section view; concept/build status visible.
- TAB-012: candidate architecture trade study.
- TAB-013: optical metric definitions and conditions.
- TAB-014: measurement uncertainty and calibration plan.

**Evidence:** source datasheets, analytical model, executed simulation, fabricated coupon/breadboard photographs, calibrated photometry/spectroradiometry, MTF, angular and pupil scans. A scalar optical calculator is not a ray-traced or full-wave model.

### Chapter 9 — Neural, physiological and neuromotor interaction

**Questions**
- Which task requires a neural or physiological signal?
- What is the incremental benefit over gaze, voice, gesture and conventional input?
- How robust is performance across sessions, users, movement and artifacts?

**Required content**
- Modality-specific acquisition circuits and signal paths.
- EEG, EOG, sEMG and optical gaze as distinct measurands, not interchangeable labels.
- Sampling, anti-alias, reference, contact/impedance, common-mode rejection and artifact control where relevant.
- Training/calibration split, held-out users/sessions and baseline comparison.
- False activation per unit time, abstention, calibration burden and task benefit.
- Ethics, consent, privacy and withdrawal requirements before human collection.

**Figures/tables**
- FIG-017: neural/physiological acquisition and quality pipeline.
- FIG-018: sensor placement and acquisition electronics block diagram.
- TAB-015: modality comparison and measurands.
- TAB-016: baseline/ablation evaluation matrix.
- TAB-017: dataset/split/participant summary.

**Evidence:** synthetic signals validate only reference tests; bench replay validates the acquisition chain, not human decoding; human decoding requires ethically collected, correctly split and independently evaluated participant data.

### Chapter 10 — Interaction software and operating environment

**Questions**
- How does the runtime turn evidence into a typed interaction proposal?
- How are task continuity, device capability and application state represented?
- How are authorization and external effects kept outside untrusted inference?

**Required content**
- Runtime components, APIs and state ownership.
- Interaction/task state, event log, correction and rollback.
- Provider/capability contract and authorization boundary.
- Local/remote runtime services and offline behavior.
- Actual code paths separately from proposed services.
- Software tests mapped to state invariants and user behavior.

**Figures/tables**
- FIG-019: runtime architecture and typed interaction lifecycle.
- FIG-020: capability admission and authorization sequence.
- TAB-018: service/API responsibility.
- TAB-019: state invariant and conformance test matrix.

**Evidence:** reproducible tests, example traces, fault injection and live application adapter. Injected deterministic inference is a software vertical slice, not trained live intelligence.

### Chapter 11 — Connectivity and distributed computing

**Questions**
- Which workloads move between nodes, and why?
- What are the control, data, event-time and management guarantees?
- How is state preserved during link loss, handoff, reset or compute migration?

**Required content**
- Endpoint identity, discovery, admission, capability negotiation and revocation.
- Separate control/data/event-time/management planes.
- Transport candidate per endpoint and payload; no invented universal bus.
- Queue limits, buffer ownership, backpressure, QoS and recovery.
- Clock synchronization and uncertainty.
- Compute-placement inputs and local fallback.

**Figures/tables**
- FIG-021: connectivity planes and physical path map.
- FIG-022: compute placement and task-handoff sequence.
- TAB-020: link/transport candidate matrix.
- TAB-021: workload placement contract.
- TAB-022: network fault/recovery matrix.

**Evidence:** software conformance, emulated faults, endpoint datasheets, measured throughput/latency/power and long-duration tests. A schema fixture is not a link measurement.

### Chapter 12 — Electrical, mechanical, power, thermal and RF integration

**Questions**
- Can required functions fit the proposed wearable and compute domains?
- Which constraints couple through frame and thermal structure?
- Are battery, mass and thermal assumptions physically consistent?

**Required content**
- Source-tagged per-rail and per-load power ledger.
- Average, peak, transient, boot, idle and fault load.
- Energy/runtime with duty cycle, conversion losses, aging and temperature assumptions.
- Mass and centre-of-mass by part, revision and location.
- Thermal boundary conditions and sensor/optics temperature effects.
- Antenna keep-outs, coexistence and EMC verification.
- Assembly tolerances, flex life, service and repair strategy.

**Figures/tables**
- FIG-023: cross-section/exploded mechanical integration.
- FIG-024: power tree and thermal path.
- FIG-025: mechanical/optical/electrical datum dependency.
- TAB-023: component mass ledger.
- TAB-024: rail-level power budget.
- TAB-025: thermal/RF risk and verification matrix.

**Evidence:** component datasheets with conditions, CAD calculations, thermal simulation with stated boundaries, instrumented bench measurements and physical assembly. Scenario-only values remain assumptions.

---

## Part III — Safety, verification and product realization

### Chapter 13 — Human factors and experience qualification
Cover visual comfort, fatigue, attention switching, cognitive workload, distraction, social acceptability, accessibility, trust and correction burden.

**Figures/tables:** FIG-026 task and attention transitions; TAB-026 human-factors protocol and measures.

**Evidence:** scoped usability study, task logs, suitable validated questionnaires, participant/sample description and ethics/consent record. Informal feedback must not be represented as statistical evidence.

### Chapter 14 — Safety, privacy, security and human agency
Cover hazard identification, safe-state transitions, independent source-disable, authorization, sensor privacy, data retention, threat model, least privilege, revocation, human override and incident recovery.

**Figures/tables:** FIG-027 safety boundary and independent disable path; FIG-028 threat/data-flow boundary; TAB-027 hazard analysis and control verification.

**Evidence:** formal invariants only when actually checked, software/hardware fault injection, security review and independent safety review. A written safety argument is not certification.

### Chapter 15 — Verification and experimental methodology
Cover requirements traceability, test taxonomy, measurement uncertainty, statistical design, baseline selection, simulation correlation, reproducibility, artifact integrity, negative results and acceptance rules.

**Figures/tables:** FIG-029 verification/evidence ladder; FIG-030 requirement-to-test-to-result traceability; TAB-028 campaign summary; TAB-029 uncertainty budget.

**Evidence:** exact commands/procedures, raw logs, configuration manifests, hashes, analysis scripts and review records.

### Chapter 16 — Prototype and product realization
Cover progressive demonstrators, decision gates, component selection, integration, serviceability, manufacturing, reliability and regulatory work. Every stage needs entry/exit criteria and evidence.

**Figures/tables:** FIG-031 product maturity ladder; TAB-030 stage-gate table; TAB-031 subsystem integration dependency matrix.

### Chapter 17 — Open problems, limitations and conclusion
List unresolved questions by impact and dependency. State what would change the architecture, what is deliberately deferred and what the next experiment will decide. Include adverse and inconclusive outcomes.

---

## Cross-chapter consistency checks

- Same names for nodes, planes, frames, signals and software services.
- Same event-time and calibration semantics in sensing, spatial, optical, neural and connectivity chapters.
- Same separation of observation, inference, intent, authority and outcome.
- Same local safety path and fallback behavior in architecture, connectivity and safety chapters.
- Same product maturity language across paper, deck, README and application.
- One source for every numerical target and one owner for every approved requirement.
- No diagram may imply an interface not defined in the text.
- No dataset may appear in a chart without a registry ID, license and split description.
- No test result may appear without an immutable result ID and reproducible report.
