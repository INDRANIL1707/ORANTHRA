# ORANTHRA Product and Repository Development Plan, 2027–2029

**Revision:** 0.1  
**Status:** development baseline for review  
**Scope:** complete ORANTHRA product and repository, not an application-only work plan  
**Product identity:** ORANTHRA; NEXUS is preserved predecessor lineage.

---

## 1. Executive direction

ORANTHRA must be developed as one product whose physical devices, sensing systems, optical presentation, interaction software, operating environment, compute resources, connectivity and safety model work together. The project must not become a collection of technically impressive but disconnected subsystems.

The long-term product is comprehensive. Its realization is incremental and evidence-gated.

The development strategy therefore has two simultaneous responsibilities:

1. Maintain a complete system architecture so that near-term choices do not create avoidable dead ends.
2. Build and validate progressively smaller integrated experiences so that the product becomes useful before the complete custom hardware exists.

No major subsystem is considered complete merely because a design document, simulation, CAD model, schema or unit test exists.

## 2. Product-level architecture

### 2.1 Physical deployment domains

| Domain | Product element | Core responsibility |
|---|---|---|
| A | Eyewear visor | Optical presentation, eye/world sensing, local timing and deterministic interaction path |
| B | Body modules | Optional neural, physiological and neuromotor acquisition; haptics and peripheral sensing |
| C | Compute puck/reservoir | Personal compute, orchestration, persistent state and heavier workloads |
| D | External ecosystem | Phones, computers, workstations, displays, peripherals, machines and authorized services |

The four domains are logical deployment boundaries. A prototype may combine several domains in one host or use commodity devices. The product must not require every envisioned physical unit to exist before a useful experience can be tested.

### 2.2 Coupled engineering workstreams

**W0 — Product definition and experience**
- Product requirements document (PRD).
- User profiles, jobs, environments and use-case selection.
- Interaction experience specification with full task sequences.
- Acceptance criteria and task-level metrics.
- Product decisions, assumptions and change history.

**W1 — Interaction runtime and operating environment**
- Event and state contracts.
- Device discovery and capability registry.
- Interaction lifecycle, uncertainty, clarification and abstention.
- Task continuity and user correction.
- Application/provider adapters.
- Authorization, commitment, outcome and recovery.
- Presentation admission and runtime observability.

**W2 — Eyewear and optical engineering**
- Product envelope, fit, frame datums and mechanical architecture.
- ODE output path and OIS input/sensing path.
- Candidate source, modulation, relay, coupling and combiner branches.
- Optical reference models and calibrated metrology fixtures.
- Eye-facing/world-facing camera geometry.
- Optical safety, source disable, temperature and calibration dependencies.

**W3 — Spatial perception**
- Camera/IMU capture and clock mapping.
- VIO/SLAM and world registration.
- Coordinate frames and calibration epochs.
- Object association, tracking and spatial persistence.
- Uncertainty propagation, drift detection and relocalization.
- Deterministic presentation interface.

**W4 — Neural and physiological interaction**
- Acquisition hardware and analog front-end design.
- EEG, EOG, sEMG and other modalities kept technically distinct.
- Signal-quality and artifact models.
- Bench signal generator and acquisition validation.
- Human evaluation only under appropriate consent and review.
- Incremental value versus non-neural baselines.
- False activation and calibration/transfer evaluation.

**W5 — Compute puck and distributed connectivity**
- Compute and power partitioning.
- Control, data, event-time and management paths.
- Clock synchronization and link-health contracts.
- Buffer ownership, bounded queues and backpressure.
- Workload placement, handoff and local fallback.
- Host/device adapters and secure capability access.

**W6 — Electrical, mechanical and thermal integration**
- PCB and subsystem partition.
- Power tree, battery and charging.
- Thermal path and temperature-dependent calibration.
- RF/antenna placement and coexistence.
- Mechanical stack-up, serviceability and reliability.
- Mass, fit and manufacturing process.

**W7 — Human factors, privacy and safety**
- Visual comfort and cognitive workload.
- Distraction and interaction error.
- Accessibility and social acceptability.
- Data minimization, consent and deletion.
- Threat model and least privilege.
- Safe-state behavior, human override and auditability.

**W8 — Verification, evidence and product qualification**
- Requirements traceability.
- Reproducible test harnesses and fixtures.
- Simulation-to-bench correlation.
- Hardware-in-the-loop testing.
- Human interaction studies.
- Release evidence, independent review and residual-risk decisions.

## 3. First product experience and integration strategy

### 3.1 Provisional flagship workflow

Use engineering/scientific inspection as the first end-to-end validation scenario:

1. The user examines a physical component or apparatus.
2. The system associates the user's target with a physical referent.
3. It retrieves relevant, attributable technical information.
4. It distinguishes verified data from uncertain identification or inference.
5. It presents information in an appropriate spatial or conventional display.
6. The user refines the task using voice, gaze, gesture or a conventional input.
7. The task can move between supported applications or devices without losing its active context.
8. Consequential operations require the appropriate permission or confirmation.
9. The system records the result and verifies whether the requested operation actually occurred.

This workflow is a test vehicle for the wider product thesis. It is not a final decision that ORANTHRA serves only engineers or laboratories.

### 3.2 Three implementation levels

- **Level 1 — Host-backed interaction:** existing camera, microphone, display and computer; real interaction state and application context; software-observable traces.
- **Level 2 — Spatial and physiological integration:** calibrated gaze/spatial sensing and selected body-sensing peripherals; measured registration and signal quality.
- **Level 3 — ORANTHRA hardware integration:** eyewear optical prototype, local deterministic path, body modules, compute puck and external capability fabric.

Each level must complete a defined user task and produce a reproducible evidence record. A disconnected montage of features does not qualify as an integrated product demonstration.

## 4. Repository structure and ownership

The repository should evolve toward clear, durable ownership while retaining existing source history. Do not reorganize large parts of the tree just to make the directory names look complete.

### Canonical areas

| Repository area | Responsibility |
|---|---|
| README and product thesis | Public-safe product identity and concise system vision |
| docs/product | PRD, user journeys, experience modes, decisions and acceptance criteria |
| docs/architecture | Context, logical/physical architecture, interface control and integration |
| docs/interaction | Interaction semantics, state machines, task continuity and user experience |
| docs/spatial | Spatial frames, perception, calibration, uncertainty and registration |
| docs/optics | ODE/OIS requirements, optical design and metrology |
| docs/neural | Acquisition, signal quality, protocols and human evaluation |
| docs/connectivity | Link contracts, clock mapping, buffers, discovery and recovery |
| docs/safety and docs/security | Safety case, privacy, threat model and authority boundaries |
| docs/verification | Test plans, traceability, acceptance and release evidence |
| hardware/eyewear | Visor CAD, mechanical, optical, electrical and sensing integration |
| hardware/body_modules | Acquisition peripherals, electrode/sensor placement and haptics |
| hardware/compute_puck | Compute, power, enclosure, thermal and interfaces |
| src/oranthra | Runtime, state, interaction, spatial, device adapters and capability execution |
| sdk and applications | External integration contracts, developer tools and flagship experience |
| simulations and experiments | Reproducible models, notebooks, fixtures and measurement campaigns |
| datasets | Data registry, licences, provenance, splits and evaluation adapters |
| validation and tests | Unit, integration, hardware-in-loop and human-factor evidence |
| papers/whitepaper | Canonical master paper and technical appendices |
| papers/foundations | Source manuscripts and subsystem foundations |
| evidence | Test reports, raw measurement references, hashes and decisions |
| public | Public project page, non-confidential technical brief and demonstrations |

### Required canonical product artifacts

The following are required before the repository can serve as a coherent engineering programme:

1. Product Requirements Document (PRD).
2. Product Experience Specification (PXS), including interaction sequences and failure states.
3. System Architecture Description (SAD).
4. System Interface Control Document (ICD).
5. Product-Level Budget Book: optical, spatial, latency, power, mass, thermal, RF and compute.
6. Risk, hazard and failure-analysis register.
7. Verification and Validation Plan (VVP).
8. Integrated Demonstrator Specification.
9. Research/data governance and human-study protocol where applicable.
10. Productization, serviceability and manufacturing plan.
11. Decision record and evidence ledger.

Each document must have an owner, revision, status, source links and change history. The same requirement must not be independently redefined in several files.

## 5. Existing repository integration sequence

The inspected work is distributed across open pull requests and stacked branches. The order below is an integration strategy, not an instruction to merge everything unchanged.

### 5.1 Product requirements and evidence foundation
- Review the two overlapping product/hardware co-design submissions as one requirements and evidence programme.
- Resolve duplicated files and alternate bases before integration.
- Establish one canonical requirements, risk, metrology and evidence-acceptance baseline.
- Do not accept scenario numbers as frozen product requirements unless they have an owner, rationale and verification method.

### 5.2 Visor and optical foundation
- Review the independent eyewear workstream against the canonical system architecture.
- Preserve parametric CAD, reference models, notebooks, measurement schemas and optical test plans.
- Verify CAD generation and model tests in a reproducible environment.
- Keep design concepts and rendered geometry distinct from manufacturing release and physical qualification.

### 5.3 Runtime and system integration
- Integrate the OS/runtime stack in dependency order, beginning with its foundational event and capability contracts.
- Review later system-fabric and compute-placement changes against the same interfaces.
- Resolve naming, schema and state-machine conflicts before advancing.
- Keep the local deterministic visual path independent of remote inference and provider availability.
- Require device-side authorization and outcome receipts for consequential operations.

### 5.4 Integrated hardware/software contracts
- Reconcile the integrated system co-design branch with the product requirements baseline and runtime interfaces.
- Maintain distinct acquisition, deterministic spatial/presentation, multimodal interpretation and external-effect paths.
- Promote proposed timing or performance thresholds only after task and bench evidence supports them.

### 5.5 Spatial validation
- Review spatial SDK/interface work before its validation extensions.
- Integrate validation datasets and protocols only after the corresponding interface and frame conventions are stable.
- Preserve split hygiene, calibration metadata and independent evaluation.

### 5.6 Foundational manuscripts and Fellowship materials
- Use the whole-system, runtime, visor, processing and qualification manuscripts as source material for the master paper.
- Do not concatenate them into a single manuscript.
- Keep the separate persistent architecture manuscript out of the ORANTHRA master paper unless a product-level requirement can be stated without importing its unrelated research framing.
- Rewrite the Fellowship draft and deck to describe the complete ORANTHRA product accurately. Do not merge the existing application narrative unchanged.

### 5.7 Integration controls
- Protect the current main branch as a known reference.
- Use one integration branch for each release baseline.
- Record exact source commit, dependency and test evidence for every accepted increment.
- Merge only after interface and test review; do not merge stacked branches out of order.
- Keep application/public documentation independent from private research material.
- Treat hosted CI failure, missing logs or unexecuted jobs as unresolved—not as pass or source failure.

## 6. Staged development roadmap

### Stage 0 — Application and architecture baseline (December 2026)
**Deliverables**
- Application response package.
- Master white-paper outline and concise first edition.
- 8–10 slide product deck.
- Public-safe project landing page or reviewer-accessible evidence page.
- Evidence index with exact maturity labels.
- First selected end-to-end workflow and demonstrator specification.

**Exit criteria**
- No inaccessible-only project link as the sole evidence route.
- Every application claim maps to a source, test, artifact or clearly stated proposal.
- No proposed hardware is presented as built.
- One coherent product story across application, paper, deck and repository.

### Stage 1 — Product definition and interface freeze (2027 Q1)
**Deliverables**
- PRD and initial user/task specification.
- Interaction lifecycle and state-machine contracts.
- System context and node responsibility baseline.
- Event/time/calibration/provenance contracts.
- Product risk and decision register.
- Baseline test harness and evidence manifest.

**Exit criteria**
- One flagship workflow has measurable task acceptance criteria.
- Critical interfaces have owners and versioned schemas.
- Local deterministic behavior and authority boundaries are explicit.
- Product-level budgets identify measured, assumed and unknown terms separately.

### Stage 2 — First useful host-backed product (2027 Q1–Q2)
**Deliverables**
- A runnable ORANTHRA interaction environment on available computers and devices.
- At least one real application/device adapter in a controlled environment.
- A complete workflow with input, context, user correction, authorization and verified outcome.
- Trace/replay tooling and fault injection.
- User-task baseline and usability observations.

**Exit criteria**
- The workflow can be repeated from a clean setup.
- Task completion, failure, correction, latency and false-activation data are recorded.
- No external operation can bypass its capability and authorization boundary.
- The system degrades predictably when a modality, network or provider is absent.

### Stage 3 — Optical and sensing subsystem proof (2027 Q2–Q3)
**Deliverables**
- Non-laser optical breadboard and calibrated eye-plane measurement setup.
- Candidate ODE/combiner comparison under common test conditions.
- OIS camera/IMU bench and spatial calibration procedure.
- Body-sensing acquisition reference hardware or validated off-the-shelf acquisition setup.
- Signal-quality, artifact and timing tests.
- Neural incremental-value protocol with strong baselines.

**Exit criteria**
- Optical performance is measured at the relevant plane with uncertainty.
- Spatial calibration repeatability and drift are measured.
- Neural/physiological channels have independent acquisition evidence.
- Human-facing experiments are reviewed and consented where required.
- No modality is retained merely because it is conceptually attractive.

### Stage 4 — Host-assisted engineering mule (2027 Q3–Q4)
**Deliverables**
- Wearable/visor engineering mule, potentially monocular first if the measured constraints support it.
- Local capture, clock, pose, presentation and safe-off path.
- Compute-puck or host connectivity with explicit link and recovery behavior.
- Integrated flagship workflow.
- Power, thermal, mechanical and human-factor measurements.

**Exit criteria**
- Integrated task succeeds repeatedly under defined conditions.
- Critical-path tail latency, pose age and presentation stability are measured.
- Network/compute loss does not compromise local safety behavior.
- Optical, weight, power and thermal limitations are documented honestly.

### Stage 5 — Product refinement and system qualification (2028)
**Deliverables**
- Revised optical/visor architecture based on measured trade-offs.
- More complete body sensing and interaction integration.
- Compute-puck hardware and workload placement refinement.
- Cross-device ecosystem and SDK.
- Repeated human-factor trials.
- Reliability, serviceability, security and environmental testing.

**Exit criteria**
- Product requirements are supported by repeatable tests.
- Reliability and failure recovery are measured across relevant operating conditions.
- Design alternatives are closed or explicitly retained with rationale.
- Product and manufacturing risks have owners and mitigation plans.

### Stage 6 — Product engineering and platform expansion (2029)
**Deliverables**
- Stable product architecture and detailed engineering release.
- Manufacturing-intent design, component strategy and test fixtures.
- Safety, EMC, optical and regulatory work appropriate to target markets.
- Developer/platform interfaces and supported application ecosystem.
- Pilot deployment and field feedback.
- Product support, repair, update and lifecycle plan.

**Exit criteria**
- Release requirements, manufacturing tests and safety evidence are closed.
- Field reliability and user value are supported by real deployments.
- Long-term architecture decisions are supported by measured product constraints.

The dates are planning windows, not predictions or claims of guaranteed completion. Work advances when its exit evidence exists.

## 7. Core measurement programme

| Domain | Required evidence |
|---|---|
| Interaction | Task completion, time, correction count, disambiguation, false activation and user override |
| Spatial | Pose error, registration angular/position error, drift, relocalization and pose age |
| Optical | FOV, eye relief, eyebox map, eye-plane luminance/radiance, MTF, distortion, transmission, efficiency, color and stray light |
| Neural/physiological | SNR, artifact rate, usable-channel fraction, false activations/hour, calibration time and held-out user/session performance |
| Runtime | State consistency, event loss, capability errors, authorization bypass attempts and recovery |
| Connectivity | Throughput, tail latency, jitter, clock error, packet loss, handoff and reconnect behavior |
| Compute | Workload completion, memory/buffer pressure, thermal throttling, placement and energy per task |
| Physical integration | Mass, balance, fit, temperature, battery endurance, RF coexistence and mechanical durability |
| Human factors | Visual comfort, cognitive workload, sustained use, trust calibration and accessibility |
| Security/privacy | Threat coverage, retention verification, consent enforcement, access control and audit integrity |

No numerical target is frozen by this plan. Targets must be derived from the selected user task, system boundary and measured design trade-offs.

## 8. Architecture and evidence gates

Every work package should pass the following gates:

- **G0 — Problem validity:** user, task and environment are defined.
- **G1 — Requirements:** measurable requirement, units, boundary and owner exist.
- **G2 — Interface:** data, timing, authority, failure and version contracts are defined.
- **G3 — Model:** assumptions, analysis and simulation are reproducible.
- **G4 — Bench:** relevant subsystem measurements exist with calibration and uncertainty.
- **G5 — Integration:** end-to-end behavior works with fault injection and traceability.
- **G6 — Human/product:** real-user evidence and product-safety review support the intended use.
- **G7 — Release:** acceptance evidence, unresolved risks and release decision are recorded.

A gate may be deferred with an explicit reason, but a later-stage claim cannot be inferred from an earlier-stage pass.

## 9. Public/private evidence policy

The current engineering repository is private. A Fellowship reviewer cannot be assumed to have access merely because its URL is supplied.

Create a public-safe project surface containing:
- product thesis and original architecture visual;
- high-level system description;
- a short demonstrator video or accessible demonstration;
- selected reproducible code or sanitized examples;
- evidence-status table;
- a concise technical brief and contact route.

Keep detailed schematics, unreleased CAD, sensitive implementation details and private research artifacts in controlled access. Public material must be derived from the same canonical facts and must not exaggerate maturity.

## 10. Immediate priorities

1. Freeze the white-paper outline and align product vocabulary.
2. Rewrite the application narrative around the complete ORANTHRA product.
3. Select and specify one flagship interaction workflow.
4. Audit all claims and reproduce the software evidence that will be cited.
5. Prepare an accessible public-safe project page and concise deck.
6. Establish a single product requirements and evidence baseline.
7. Review stacked pull requests in dependency order and integrate only tested, non-duplicative increments.
8. Start the next working product slice while the paper evolves.

The governing principle is: **architect the complete product, implement one coherent experience at a time, and promote every claim only when its evidence justifies it.**
