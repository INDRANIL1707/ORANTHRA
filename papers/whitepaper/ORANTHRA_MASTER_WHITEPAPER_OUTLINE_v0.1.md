# ORANTHRA Master Technical White Paper — Canonical Outline

**Proposed title:** ORANTHRA: A Reality-Based Human–Computer Interaction Environment  
**Subtitle:** Product Architecture, Optical Engineering, Multimodal Interaction and Distributed Computing  
**Document:** Master technical white paper / living product architecture prospectus  
**Revision:** 0.1 — outline baseline  
**Status:** Structure proposed for internal review; not a completed or experimentally validated product specification  
**Product identity:** ORANTHRA. NEXUS is preserved predecessor lineage, not a parallel active product.

---

## 1. Purpose and editorial contract

This paper defines the product thesis, system boundaries, interaction model, principal hardware and software domains, engineering interfaces, verification programme and staged product-realization path for ORANTHRA.

It is intended to be the authoritative, integrated technical account of the product. It is not a marketing brochure, a collection of disconnected subsystem papers, a claim of a finished wearable, or a statement that proposed performance targets have been achieved.

The paper must:
- describe the complete intended product architecture while identifying what is actually implemented today;
- connect human interaction, physical sensing, optical presentation, spatial computing, software/runtime, connectivity and device operation as one system;
- distinguish requirements, design proposals, analytical results, simulations, software tests, bench measurements, human studies and product qualification;
- preserve unresolved design alternatives until comparable measurements justify a selection;
- state assumptions, units, coordinate frames, timing semantics, safety boundaries and failure behavior;
- identify experiments that could falsify important architectural choices.

The paper will evolve. Revision 0.1 establishes the canonical structure and terminology; later revisions add validated requirements, subsystem results, integrated demonstrations and independently reviewable evidence.

## 2. Central product thesis

ORANTHRA is a reality-based human–computer interaction environment intended to let people engage with digital information, applications, computing resources and physical devices through a continuous interaction model grounded in their surroundings, activities and active task.

Its value does not reside in a single pair of glasses, a single input modality, an isolated assistant or a replacement for every existing operating system. The product is the coordinated environment: sensing, spatial registration, interaction interpretation, presentation, capability access, computation and verified outcomes operate through coherent interfaces.

The system must be multimodal without requiring every modality to be active at all times. It must preserve uncertainty and allow abstention. A sensed event, inferred interpretation or predicted next step is not by itself authorization to perform an operation.

## 3. Canonical paper structure

### Front matter
- Title page, authorship and revision history.
- Abstract.
- Executive technical summary.
- Product status and evidence statement.
- Terminology and notation.

### Part I — Product and interaction thesis

**1. The human–computer interaction problem**
- Application- and device-specific interaction.
- Context loss and repeated task reconstruction.
- Separation between digital information and physical activity.
- Limitations of isolated screen, voice, gesture and wearable interfaces.
- Requirements for continuity, situational relevance, control and trust.

**2. Reality-based interaction**
- Operational definition of reality-based HCI.
- Human, environment, task and computing system as a coupled interaction setting.
- Physical referents and digital information.
- Spatially situated presentation.
- Context continuity and user correction.
- Boundaries of sensing and inference.

**3. ORANTHRA product definition**
- Product capabilities and non-goals.
- User-facing value.
- Interaction surfaces and deployment modes.
- Product principles: context, multimodality, continuity, bounded autonomy, user agency and graceful degradation.

**4. Interaction lifecycle and experience model**
- Observe, associate, interpret, propose, authorize, execute and verify.
- Ambiguity, competing hypotheses and abstention.
- User correction and undo.
- Immediate versus consequential operations.
- A provisional flagship workflow: engineering/scientific inspection of a physical apparatus, with verified information and spatially registered interaction. This is a validation scenario, not a permanent market restriction.

### Part II — Integrated system architecture

**5. System context and deployment architecture**
- Physical domains: eyewear visor, body-worn modules, compute puck/reservoir and external ecosystem.
- Logical subsystem decomposition.
- Responsibility boundaries and local versus remote functions.
- Required behavior during network loss, compute migration and device absence.

**6. Sensing, evidence and temporal integrity**
- Voice, visual, eye, gaze, movement, gesture, physiological and optional neural sources.
- Source identity, capture time, clock domain, epoch and synchronization.
- Signal quality, calibration, provenance and expiry.
- Missing, stale, delayed, contradictory and corrupted observations.
- Data handling and retention boundaries.

**7. Spatial perception and environmental representation**
- Camera/IMU acquisition and synchronization.
- Visual-inertial odometry, mapping and tracking.
- Coordinate frames and transform ownership.
- Object association, motion, occlusion and persistence.
- Calibration epochs, uncertainty propagation and relocalization.
- Failure detection and degraded spatial modes.

**8. Eyewear visor and optical architecture**
- Product form, fit, mass distribution and mechanical datums.
- Output Display Engine (ODE): source, modulation, relay, coupling, propagation, extraction and eye box.
- Optical Input/Sensing system (OIS): eye-facing and world-facing acquisition.
- Candidate display and combiner architectures.
- FOV, eye relief, eyebox, eye-plane luminance, MTF, distortion, color, efficiency and stray light.
- Prescription, fit, thermal drift, calibration and serviceability.
- Optical safety and source-disable behavior.

**9. Neural, physiological and neuromotor interaction**
- EEG, EOG, sEMG and other modality-specific acquisition boundaries.
- Electrodes, references, analog front end, ADC, sampling and synchronization.
- Artifacts, motion contamination and signal-quality estimation.
- Calibration and cross-session/user generalization.
- Incremental-value experiments against strong non-neural baselines.
- False activation, abstention, user control and consent.
- Explicit distinction between acquisition capability and validated BCI performance.

**10. Interaction software and operating environment**
- Device and sensor discovery.
- Event and state representation.
- Interaction interpretation and task continuity.
- Application/provider integration.
- Presentation and interaction scheduling.
- Capability resolution, policy and authorization.
- User correction, rollback, outcome receipts and recovery.
- Runtime architecture versus implementation maturity.

**11. Connectivity and distributed computing**
- Visor–compute-puck, puck–host and external-device communication.
- Control, data, event-time and management paths.
- Clock mapping and cross-device timestamps.
- Transport abstraction and link selection.
- Buffer ownership, bounded queues, backpressure and flow control.
- Workload placement, migration, handoff and local fallback.
- Authentication, encryption, isolation and failure recovery.

**12. Electrical, mechanical, power, thermal and RF integration**
- PCB partition and interconnect.
- Power tree, battery, charging and power-state policy.
- Thermal paths and temperature-dependent calibration.
- Antenna placement, coexistence and EMC.
- Frame, hinge, flex, enclosure, ingress protection and service.
- Mass, balance, manufacturability and repair.
- Budget closure using measured subsystem loads rather than assumed totals.

### Part III — Safety, verification and product realization

**13. Human factors and experience qualification**
- Visual comfort, accommodation and fatigue.
- Cognitive workload and attentional interruption.
- False activation and correction burden.
- Accessibility, social acceptability and sustained use.
- Trust calibration and user understanding of uncertainty.

**14. Safety, privacy, security and human agency**
- Data minimization, consent, retention and deletion.
- Permissioned capabilities and least privilege.
- Separation of inference from authority.
- Independent safety controls and safe-off behavior.
- Threat model, attack surface and recovery.
- Human override and auditable outcomes.

**15. Verification and experimental methodology**
- Claim/requirement/test/evidence traceability.
- Analytical models and sensitivity analysis.
- Software tests and interface conformance.
- Simulation and model correlation.
- Optical, electrical, RF and thermal bench measurements.
- Hardware-in-the-loop testing.
- Human-subject study design and statistical treatment.
- Uncertainty, guard bands, reproducibility and independent review.

**16. Prototype and product-realization roadmap**
- Software-backed interaction demonstrator using available devices.
- Calibrated optical and sensing benches.
- Host-assisted visor engineering mule.
- Body-sensing and optional neural experiments.
- Compute-puck and cross-device integration.
- Integrated system trials.
- Product qualification, manufacturing and service planning.
- Explicit entry/exit criteria for each stage.

**17. Open problems, limitations and conclusion**
- Unresolved technical questions.
- Competing architecture branches.
- Falsification criteria and kill criteria.
- What must be measured before design freeze.
- Long-term product direction without presenting future capabilities as present achievements.

### Technical appendices
- **A.** System context, physical/logical decomposition and responsibility matrix.
- **B.** Event, clock, calibration, quality, provenance and expiry contracts.
- **C.** Coordinate frames, transforms, covariance and spatial registration.
- **D.** Optical parameter definitions, eye-plane metrology and test procedures.
- **E.** Neural/physiological acquisition, artefact controls and incremental-value protocol.
- **F.** Connectivity, stream envelopes, buffer ownership and compute workload contracts.
- **G.** Electrical, battery, thermal, RF, mechanical and mass budgets.
- **H.** Safety case, threat model, failure modes and authorization state machine.
- **I.** Product requirements, interface-control documents and traceability.
- **J.** Experiment manifests, evidence ledger, raw-data integrity and reproducibility.
- **K.** Prior-art and competing-architecture analysis.
- **L.** Glossary, abbreviations and notation.

## 4. Mathematical and engineering treatment required

The paper should define the following models where applicable, and expand them only when supported by actual system contracts or experiments.

### 4.1 Time and event integrity

An event representation should preserve payload identity, source timestamp, clock and epoch, quality, calibration, provenance and validity. Clock conversion must include uncertainty, not merely an offset:

\[
t_r = a_i t_i + b_i + \delta_i,
\]

where the mapping parameters and residual uncertainty are tracked for the relevant clock epoch.

### 4.2 Spatial registration

Transform notation must explicitly identify source and destination frames. Composition, calibration dependencies, covariance propagation, frame resets and validity epochs must be specified. A visually plausible overlay is not sufficient evidence of accurate registration.

### 4.3 Evidence, intent and authority

Represent interaction as distinct typed stages:
\[
\text{Observation}
\rightarrow \text{Evidence}
\rightarrow \text{Hypothesis}
\rightarrow \text{Intent}
\rightarrow \text{Authorization}
\rightarrow \text{Commitment}
\rightarrow \text{Outcome}.
\]
The state machine must define abstention, clarification, expiry, cancellation, idempotency and outcome reconciliation.

### 4.4 Optical output

Use an explicitly defined eye-plane measurement model. A first-order relation such as
\[
L_{eye} \approx T_{world}L_{world}+L_{virtual}
\]
may be used only with stated spectral, angular, polarization and measurement assumptions. It is not a substitute for contrast, color, stray-light or eye-box characterization.

### 4.5 Latency, power and resource budgets

Decompose end-to-end latency into capture, clock mapping, transport, processing, presentation scheduling and display response. Report tail distributions and jitter, not only means. Distinguish measured subsystem load from placeholder scenarios. Do not freeze mass, battery, thermal or performance targets without a defined use case and evidence.

## 5. Evidence and claim policy

Every material claim must carry both an evidence class and a verification state.

**Evidence classes:** requirement/assumption; analytical derivation; software test; simulation; bench measurement; statistical human-study result; integrated-system qualification.

**Verification states:** proposed; authored; locally tested; CI tested; simulated; bench measured; human evaluated; integrated and qualified.

A passing unit test does not establish optical performance. A CAD render does not establish manufacturability. A schema validation does not establish runtime interoperability. A simulated signal does not establish human BCI performance. A proposed architecture does not establish a completed product.

Each experiment record should identify objective, hypothesis, apparatus, configuration, calibration, procedure, data version, analysis code, raw-artifact hash, uncertainty, result and limitations.

## 6. Source integration policy

The master paper is synthesized from the current ORANTHRA repository and its reviewed engineering branches. It must not be assembled by concatenating subsystem manuscripts. Relevant optical, spatial, sensing, runtime, connectivity, compute and verification material should be reconciled into one coherent system description.

NEXUS is predecessor lineage. Preserve its technical continuity and source history without presenting it as a second current product.

The public-facing white paper remains focused on ORANTHRA's human–computer product. Unrelated research programmes are outside its scope. Product-level capabilities may be described functionally without importing unrelated programme branding or claims.

When branch sources conflict, record the conflict, identify the branch and revision, and resolve it against the chosen integration baseline. Do not silently promote a draft branch into an accepted requirement.

## 7. Revision plan

- **0.1 — Outline baseline:** freeze this structure, product thesis, evidence vocabulary and source map.
- **0.2 — Architecture draft:** complete the central product, interaction, system, optical, sensing, runtime and connectivity chapters.
- **0.3 — Engineering specification draft:** add interface contracts, requirements, equations, budgets, safety analysis and verification methods.
- **0.4 — Evidence-integrated draft:** incorporate reproducible software, simulation and bench results with raw artifacts and limitations.
- **1.0 — Reviewable technical release:** resolve terminology and traceability, complete prior-art analysis, obtain technical review and publish only claims supported by evidence.

A revision number denotes document maturity, not product maturity.

## 8. Immediate application-edition scope

For an application-ready first edition:
1. Complete the abstract, product thesis, problem definition, interaction lifecycle and system architecture.
2. Include the four-node deployment model and the ODE/OIS distinction.
3. Explain multimodal and neural interaction with explicit limitations.
4. Explain the runtime, connectivity and authorization boundaries.
5. Include the staged product roadmap and a compact evidence/status table.
6. Link to selected code, tests, CAD and experiment artifacts that reviewers can access.
7. Label all unfinished hardware, untrained or unvalidated components, simulations and proposals accurately.

The application edition should be concise and internally consistent. Detailed numerical budgets and subsystem reports may remain in appendices or linked technical records until verified.

## 9. Initial source map to be reconciled

This is a working map, not an assertion that the listed branches have been merged or accepted.

- main: current repository identity and public-facing project thesis.
- Product co-design work: product requirements, risk register, traceability, metrology and evidence integrity.
- OS/runtime work: event semantics, task continuity, capabilities, presentation and cross-device operation.
- Integrated system co-design: optical, neural, spatial and compute partition contracts.
- Eyewear workstream: physical visor architecture, ODE/OIS, CAD, reference models, notebooks and optical measurement plans.
- Foundational manuscripts: whole-system architecture, runtime, visor architecture, heterogeneous processing and evidence-driven qualification.
- Spatial SDK and validation work: spatial interfaces and reproducible validation.
- Fellowship working material: application answers and deck structure; must be rewritten to represent the complete ORANTHRA product accurately.

All source references must be rechecked against exact branch heads before the paper is released.

## 10. Non-claims at revision 0.1

Unless new evidence is added, this document does not claim:
- a manufactured or qualified ORANTHRA visor;
- a selected and fully characterized optical architecture;
- a validated wearable BCI or general neural command decoder;
- a production-ready operating system or complete driver ecosystem;
- custom processor silicon or measured silicon performance;
- a fully integrated compute puck and wearable system;
- human-subject validation or demonstrated product-market fit;
- final battery life, mass, FOV, luminance, latency or safety certification.

The purpose of revision 0.1 is to define the engineering system clearly enough that subsequent implementation and experiments can prove, revise or reject its constituent design choices.
