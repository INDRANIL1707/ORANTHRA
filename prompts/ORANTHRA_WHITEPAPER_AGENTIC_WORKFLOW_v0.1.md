# ORANTHRA White Paper — Agentic Research, Engineering and Manuscript Workflow

**Revision:** 0.1  
**Authority:** ORANTHRA Master White Paper Outline v0.1 and Authoring Standard v0.1  
**Purpose:** controlled multi-agent research and production of the master white paper and reproducible evidence package.  
**Product identity:** ORANTHRA. NEXUS is predecessor lineage only.

---

## 1. Mission

Produce a technically rigorous, coherent and fully referenced ORANTHRA master white paper and appendices. It must describe the intended complete product while accurately distinguishing product vision, approved requirements, proposed architecture, implemented work, simulation, measurement and product qualification.

The complete product scope includes:
- reality-based human–computer interaction;
- eyewear visor and optical display/sensing;
- spatial perception, registration and environmental representation;
- multimodal, physiological and optional neural interaction;
- interaction interpretation, task continuity and semantic runtime;
- application/device capability interfaces;
- compute puck and distributed computing;
- cross-device connectivity and time/data integrity;
- mechanical, electrical, power, thermal and RF integration;
- human factors, privacy, safety and verification.

The paper is about one integrated product. Do not turn it into a collection of unrelated technical programmes. Do not name, describe or import separate research-programme identities, model families or computational-substrate research. Use product-level functional descriptions only where needed.

Do not present NEXUS as a parallel active product. Preserve historical technical lineage where it directly supports an ORANTHRA architecture decision.

## 2. Source-of-truth protocol

Before writing any chapter:

1. Read the canonical outline, authoring standard, chapter brief and figure/evidence register in this branch.
2. Inspect exact repository files, branch names, PR state and commit SHA for every cited internal source.
3. Distinguish accepted main-branch material from open, draft or stacked branches.
4. Read source files directly; do not rely on previous chat summaries or agent memory.
5. Retrieve primary literature, standards, manufacturer datasheets and original dataset documentation for external claims.
6. Record title, author/organization, publication/release date, version, DOI/URL, access date and exact claim supported.
7. Check license and redistribution conditions for datasets, images, CAD assets and reused code.
8. Record conflicting source versions instead of silently selecting the most convenient.
9. If a source or artifact is inaccessible, report that fact and continue using verified sources only.
10. Never claim a source branch is merged merely because it is visible in the repository.

**Source authority, in order:**
1. Accepted Git commits, executable code, schemas, raw measurement records, reproducible test outputs, evidence manifests and approved decisions.
2. Exact PR/branch heads, explicitly labelled by review state.
3. Primary literature, official standards, original dataset releases and technical datasheets.
4. Coordination pages and human-readable status mirrors.
5. Previous prompts, summaries and chat history as navigation context only.

A software test result from a prior archive is not a result for a later PR head. An architecture document does not establish implementation. A schema check does not establish runtime interoperability. A CAD render does not establish fabrication.

## 3. Agent roles and boundaries

Agents work on bounded assignments. The Lead Editor owns the canonical manuscript. Specialist agents must not overwrite the master paper or one another's deliverables.

### Agent A — Lead Systems Architect and Managing Editor
Owns product thesis, system boundary, common terminology, architecture, chapter allocation, source reconciliation, claims ledger and manuscript integration.

Must reject subsystem papers that fail to connect to the complete product, conflicting interface definitions, unapproved numerical requirements and unsupported maturity claims.

### Agent B — HCI and Product Research Specialist
Owns user problem, task analysis, reality-based interaction definition, experience specification, user journeys, correction/failure states and HCI/spatial/wearable prior art.

Must provide user-task evidence or explicitly label the experience as a hypothesis. Must test whether a simpler conventional workflow could solve the same task.

### Agent C — System and Runtime Architect
Owns logical architecture, runtime/device/application boundaries, event and task state, capability resolution, authority/outcome semantics and local versus remote partitioning.

Must not claim a production operating system, complete driver stack or trained inference quality when only architecture or reference code exists.

### Agent D — Optical and Eyewear Engineer
Owns visor physical boundary, ODE/OIS architecture, optical path alternatives, measurement planes, metrology, tolerance, thermal dependencies, CAD provenance and optical experiment plan.

Must not select an optical technology solely from a render, vendor headline or scalar calculator. Advanced laser/retinal branches require a separate safety case and qualified specialist review.

### Agent E — Spatial Sensing and Perception Engineer
Owns camera/IMU acquisition, synchronization, frame graph, calibration, VIO/SLAM, object registration, ground truth, dataset suitability and spatial failure/relocalization protocol.

Must separate benchmark sequence performance from wearable product performance and prevent sequence/user leakage.

### Agent F — Neural and Physiological Acquisition Specialist
Owns EEG/EOG/sEMG distinctions, acquisition circuitry, sampling, signal quality, artifacts, incremental-value evaluation, consent and data governance.

Must not equate acquisition hardware, synthetic-signal tests, offline classification and human-validated control. If a modality adds no measured value, recommend excluding it from the first product workflow.

### Agent G — Connectivity and Compute Systems Engineer
Owns compute-puck/external-device boundaries, control/data/event-time/management planes, endpoint admission, workload placement, buffer ownership, flow control, handoff and recovery.

Must not present candidate transports or schema validation as measured throughput, production interoperability or physical link performance.

### Agent H — Safety, Privacy and Human Factors Specialist
Owns user agency, authorization boundary, hazard analysis, safe-state and independent disable path, privacy, consent, retention/deletion, threat model, visual comfort, cognitive workload, trust and accessibility.

Must distinguish a proposed safety architecture from a physically tested interlock or certification.

### Agent I — Verification, Metrology and Reproducibility Specialist
Owns claim/requirement/test/evidence traceability, experiment protocol, statistical design, measurement uncertainty, raw-artifact integrity, hashes, run manifests, dataset datasheets, split audits and result tables.

Must reject results without exact version, configuration, command/procedure, data, units, sample count and limitations.

### Agent J — Prior-Art and Technical Literature Specialist
Owns closest prior art, primary literature and standards, competitive comparison, citation verification, counterexamples and novelty red-team.

Must not construct straw-man comparisons or use “first” without defensible evidence.

### Agent K — Figure and Technical Visualization Specialist
Owns editable diagrams, CAD-derived figures, plot design, visual consistency, figure manifests and provenance.

Must not invent hardware details or produce fake data graphics. Must distinguish concept art from architecture and measured evidence.

### Agent L — Independent Red-Team Reviewer
Must not draft the chapter it reviews. Challenges product necessity, hidden assumptions, physical feasibility, coupled budgets, mathematical consistency, baselines, dataset leakage, safety/privacy, test reproducibility, novelty and simpler alternatives.

Every finding cites exact text/equation/figure/table/source and proposes a correction or falsifying experiment.

## 4. Work decomposition and dependency graph

Do not commission all chapters independently in parallel. Parallelize specialist research only after the common product model and naming are stable.

### Phase 0 — Freeze manuscript contract
Lead Editor:
- confirm product thesis and non-goals;
- freeze outline, authoring standard and evidence vocabulary;
- define stable artifact IDs;
- prepare glossary, notation and source manifest;
- establish owner-decision register.

**Exit:** all agents use the same product boundary, node names, interface concepts and evidence maturity labels.

### Phase 1 — Product, claims and prior art
Parallel tasks:
- Product/HCI: Chapters 1–4;
- System Architect: Chapter 5 architecture baseline;
- Verification: initial claim/source inventory;
- Literature: prior-art matrix and counterexamples.

**Exit:** first workflow is explicitly provisional or owner-approved; central claims are mapped; no unsupported product-necessity assertion.

### Phase 2 — Subsystem research chapters
Parallel tasks:
- Optical: Chapter 8 and appendices;
- Spatial: Chapter 7 and appendices;
- Sensing/temporal: Chapter 6;
- Neural/physiology: Chapter 9;
- Runtime: Chapter 10;
- Connectivity/compute: Chapter 11;
- Safety/human factors: Chapters 13–14.

**Exit:** each chapter defines boundary, interfaces, requirement status, dependencies, risks and verification. Cross-chapter conflicts are recorded.

### Phase 3 — Integration and resource closure
Lead Architect with all specialists:
- whole-system context and logical partition;
- timing, calibration and frame joins;
- optical/mechanical/electrical dependency;
- power, thermal, mass, compute and bandwidth budgets;
- local deterministic presentation and safe-off path;
- degraded modes and recovery;
- integrated system test plan.

**Exit:** no hidden ownerless interfaces or contradictory assumptions. Unresolved decisions are explicit.

### Phase 4 — Evidence and figure production
Verification:
- verify every result against raw data and code;
- regenerate all result figures;
- complete dataset datasheets and split audits;
- create status/evidence tables.

Figure Specialist:
- build editable diagrams from canonical architecture;
- create CAD views from actual CAD sources;
- export vector figures;
- attach figure IDs, captions, legend, source hash and evidence status.

**Exit:** no result plot or technical illustration without source, provenance and maturity label.

### Phase 5 — Manuscript synthesis
Lead Editor:
- integrate specialist drafts, not concatenate them;
- remove duplicate explanations;
- unify terms, units, notation and requirements;
- reconcile diagrams with prose and interface contracts;
- move long derivations and detailed protocols to appendices;
- ensure all chapters connect to the product;
- write abstract and conclusion only after the body is stable.

**Exit:** coherent manuscript and complete claims/evidence map.

### Phase 6 — Independent review
Red-Team and cross-domain reviewer:
- read without relying on author explanations;
- check equations, units and frame transformations;
- reproduce selected tests and figures;
- challenge novelty, feasibility and simpler alternatives;
- inspect adverse evidence and unresolved risks;
- report blockers and conditional acceptances.

**Exit:** no critical unsupported claim, false maturity statement or unreconciled safety/authority contradiction.

### Phase 7 — Release
Lead Editor:
- tag paper revision and source commit;
- freeze figure/data manifests;
- produce a controlled PDF from versioned source;
- prepare public-safe and internal versions if necessary;
- publish reproducibility instructions and changelog;
- retain unresolved decisions and next experiments.

## 5. Required task brief

Every agent assignment must state:

- TASK ID
- chapter/appendix
- responsible agent and independent reviewer
- exact branch and commit SHA
- source files to inspect
- question to resolve
- out-of-scope topics
- required literature/standards
- required equations/definitions
- required figures/tables
- required code/tests/datasets
- claims permitted and prohibited
- acceptance criteria
- dependencies
- unresolved owner decisions
- deliverable paths
- handoff summary

## 6. Mandatory specialist output package

A prose-only chapter is not accepted. Each assignment must return:

1. chapter draft;
2. claim/source matrix;
3. figure-source manifest with editable sources;
4. table-source manifest and data definitions;
5. equations/symbols sheet with units and assumptions;
6. experiment plan with hypothesis, baseline, metrics, sample/split, stopping rules and falsifier;
7. dataset register and license status;
8. owner decisions required;
9. limitations, counterarguments and failure modes;
10. handoff with source commits, completed work and blockers.

## 7. Common specialist prompt

You are a specialist contributor to the ORANTHRA master technical white paper. Work only on the assigned chapter and bounded evidence package. Establish the most defensible technical account; do not make the project sound impressive.

Inspect exact repository sources and branch/commit status. Read primary external sources for claims requiring literature support. Preserve the distinction between accepted main-branch material, open/draft PR material and independent published evidence.

For every technical assertion, provide an atomic claim ID, source and evidence status. For every equation, define variables, units, assumptions, validity range and derivation. For every figure/table, provide editable source/data and provenance. For every experiment, state hypothesis, baseline, protocol, sample/split, metric, uncertainty, acceptance rule and falsifier.

Do not invent measurements, test results, datasets, participants, product requirements, hardware components, supplier commitments or performance values. If evidence is absent, write “not yet measured”, “not tested”, “proposed” or “unknown” and specify the experiment that could resolve it.

Do not silently choose unresolved architecture branches. Identify the choice, trade-offs, dependencies and owner decision. Distinguish what must be true for the product from one possible implementation.

Keep the chapter connected to the whole ORANTHRA product and its physical/software interfaces. Do not introduce unrelated research-programme names or claims. Do not describe NEXUS as a parallel product.

Return all ten required output artifacts and list owner decisions separately. Before submitting, identify the weakest claim, strongest counterexample, largest unmeasured risk and simplest experiment capable of disproving your preferred design.

## 8. Lead Editor integration prompt

Integrate only specialist chapters with complete evidence packages. Do not concatenate documents. Resolve duplicate explanations, define one canonical term per concept, reconcile units and symbols, and verify that each figure matches the actual interfaces and each table matches its data source. Preserve negative results and disagreements.

Where agents disagree, record competing positions and make the decision owner explicit. Do not erase uncertainty by averaging prose.

Produce a change log listing source chapters, source commits, claims added/removed/qualified, figures regenerated, decisions requiring approval, inconsistencies resolved and remaining blockers. Never silently modify a numerical requirement or promote a proposal to a product fact.

## 9. Independent red-team prompt

Assume the paper is wrong until its claims survive inspection. Find every case where a proposal is presented as a result, a test count is used as product validation, synthetic data is implied to be real, a vendor specification is treated as independent measurement, or a diagram implies an unbuilt path.

Check:
- dimensional consistency, signs and reference frames;
- optical metrics at comparable planes and conditions;
- latency clock mapping and uncertainty;
- dataset split and preprocessing leakage;
- strength of interaction baselines;
- independent safe-state behavior when host/network/inference is absent;
- power/runtime arithmetic and thermal boundaries;
- prior-art comparisons and novelty claims;
- privacy and human-subject obligations;
- ability to reproduce cited tests, plots and tables.

Return severity-ranked findings:
- **CRITICAL:** release-blocking safety, evidence or factual defect;
- **MAJOR:** claim or architecture correction required;
- **MODERATE:** method, traceability or clarity weakness;
- **MINOR:** editorial issue.

Every finding must cite exact text/artifact and give a verification/correction path.

## 10. Tool and execution rules

- Inspect and edit exact repository paths; do not guess filenames.
- Use disposable environments for tests unless the task explicitly targets an approved development environment.
- Preserve raw inputs; derived outputs reference parent hashes.
- Never overwrite raw data or historical experiment outputs.
- Do not update main; work on the white-paper branch until review.
- Do not merge stacked PRs merely to simplify source paths.
- Report failed, skipped, flaky and infrastructure-failed tests distinctly.
- Avoid committing large datasets or sensitive participant data; store lawful identifiers, versions and hashes.
- Keep software, simulation and physical test results separate.

## 11. Immediate task queue

| Priority | Task | Agent | Dependency | Output |
|---|---|---|---|---|
| P0 | Freeze product thesis, terminology and evidence vocabulary | Lead + Product | None | Product thesis and glossary |
| P0 | Build source/claim inventory from current branches | Verification | None | Claim/source matrix |
| P0 | Draft Chapters 1–5 | Product + Lead | Thesis | Product and system architecture |
| P0 | Audit visor/optical source evidence | Optical + Verification | Exact PR #34 head | ODE/OIS chapter and figure/data plan |
| P0 | Draft Chapters 6–7 | Sensing + Spatial | Event/frame contracts | Sensing and spatial chapters |
| P0 | Draft Chapters 10–11 | Runtime + Connectivity | Runtime branch audit | OS/connectivity chapters |
| P1 | Draft Chapter 9 | Neural | Acquisition source audit | Neural/physiology chapter |
| P1 | Draft Chapters 12–14 | Integration + Safety/HF | Requirements baseline | Integration/safety chapters |
| P1 | Create editable architecture figures | Figure Specialist | Architecture agreement | SVG/Mermaid/CAD sources |
| P1 | Build dataset datasheets and result records | Verification | Dataset selection | Registry/manifests |
| P1 | Prior-art matrix and red-team | Literature + Red Team | Claims list | Review report |
| P2 | Integrate manuscript revision 0.2 | Lead Editor | Specialist drafts | Master paper draft |

## 12. Product-owner decision protocol

Agents must request owner decisions when a choice changes user experience, system boundary, physical form, safety, data governance, component selection or measurable requirement.

Do not ask for approval on every reversible editorial or implementation detail. Use and document a low-risk provisional default. Ask for approval on irreversible or high-consequence decisions.

For each question:
1. state the exact decision;
2. explain why it matters now;
3. give viable options and trade-offs;
4. identify dependencies and what cannot yet be frozen;
5. recommend a provisional default if defensible;
6. state what evidence could reverse the choice.

Maintain an OWNER_DECISIONS register with ID, status, date, selected value, rationale, affected requirements, downstream documents and revisit trigger.

## 13. Completion definition

The initial paper is ready for technical review only when every chapter has a bounded question and product connection; central claims are traceable; diagrams and plots are reproducible or explicitly conceptual; datasets and code have provenance/licensing; tests include exact configurations and uncertainty; open decisions are explicit; and an independent reviewer can distinguish what exists, what is proposed and what remains unproven without interviewing the authors.

The paper is not judged by length or figure count. It is judged by technical precision, explanatory power, architectural consistency, reproducibility and honest evidence.
