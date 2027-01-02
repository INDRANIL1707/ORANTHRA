# ORANTHRA Technical White Paper — Authoring and Editorial Standard

**Revision:** 0.1  
**Applies to:** master white paper, technical appendices, figures, tables and evidence supplements  
**Status:** working standard for the first integrated manuscript

## 1. Purpose

This standard governs research, writing, illustration, testing, review and release of the ORANTHRA white paper. The target is a serious systems-engineering paper: technically exact, readable by specialists across optics, HCI, embedded systems, sensing, spatial computing and software architecture, and auditable by a skeptical reviewer.

The paper is neither a conventional experimental paper (much of the product is still under development) nor a marketing brochure. It combines a product problem and system thesis, requirements-driven architecture, subsystem engineering, implementation and experiment methods, measured results where measurements exist, explicit unknowns and a reproducible evidence package.

## 2. Governing principles

### 2.1 One product thesis

Every chapter must answer how its subject contributes to one human–computer product. Optics, spatial perception, physiological sensing, runtime, connectivity and compute are coupled subsystems, not separate ventures.

### 2.2 Comprehensive target architecture, incremental product maturity

Describe the intended system, but label maturity precisely. Use the following vocabulary:

- **Specified:** written interface, requirement or protocol exists.
- **Authored:** source code, schema, CAD or notebook exists.
- **Implemented:** a working software or physical artifact exists; this does not imply successful testing.
- **Software-tested:** a named test was executed in a specified environment.
- **Simulated:** a defined model was run with identified inputs and assumptions.
- **Bench-measured:** a physical measurand was captured with identified instruments, calibration, conditions, raw data and uncertainty.
- **Human-evaluated:** an appropriate participant protocol was executed, with consent/ethics and sample details.
- **Integrated:** the named configuration completed a defined end-to-end test.
- **Qualified:** acceptance criteria for a defined release configuration were met and reviewed.

Avoid unqualified words such as “revolutionary”, “first”, “seamless”, “zero-latency”, “brain-controlled” and “production-ready”. Replace them with operational definitions and testable claims.

### 2.3 Claim discipline

Every important technical claim must have an identifier and map to sources, claim class, evidence class, verification state, scope/assumptions, falsifier or acceptance test, and the figures/tables that present it.

No result may be created from an architectural expectation. No metric may be inferred from a diagram, vendor headline, uncorrelated simulation, CAD render or unit-test count.

### 2.4 Required subsystem treatment

For every subsystem, explain its boundary, responsibility, inputs/outputs, interfaces, operating envelope, clock/calibration dependencies, power/compute/memory/bandwidth consequences, adjacent-system dependencies, failure modes, degraded behavior, verification method and unresolved design decisions.

### 2.5 Mathematical restraint and depth

Use mathematics where it makes a system property more precise. Every symbol must be defined and used consistently. Every approximation must state assumptions and validity domain. Keep long derivations in appendices, while retaining decisive equations in the main text.

For physical equations, state SI units, reference frames, sign conventions, boundary conditions, temperature/frequency/spectrum and uncertainty. Distinguish measured, nominal, inferred and assumed values. For software/state models, define types, states, transitions, invariants, event-time versus receive-time, expiry, sequence, idempotency, replay and failure behavior.

## 3. Recommended chapter microstructure

Adapt this sequence to each chapter:

1. **Purpose and question:** what problem is being resolved?
2. **Boundary and assumptions:** what is in and out of scope?
3. **Requirements and interfaces:** what must the subsystem guarantee?
4. **Architecture:** functions, partitions, dataflow and physical relationships.
5. **Analysis/model:** equations, budgets, sensitivity, trade-offs and bounds.
6. **Implementation status:** exact source, build, CAD, firmware or prototype state.
7. **Verification method:** how would the claim be tested?
8. **Results:** actual results only, linked to immutable evidence.
9. **Failure and limitations:** what does not work or remains unknown?
10. **Decision and next experiment:** what is retained, rejected or deferred?

A chapter without measurements must still be rigorous. Include its model, requirements, alternatives, assumptions, verification protocol, expected observables and falsifiers. Do not manufacture a Results section; call it “Verification plan and current evidence”.

## 4. Literature and prior-art practice

For each major contribution claim:

1. Search primary literature, standards, official technical documentation and product specifications.
2. Identify the nearest competing architecture, not merely the best-known product.
3. Record publication date and the version/date of the underlying technology.
4. Extract only what the source actually supports.
5. Compare equivalent system boundaries and conditions.
6. Include counterexamples and failure cases.
7. State what ORANTHRA integrates, changes or leaves unresolved.

Do not compare source-panel brightness with eye-plane luminance, nominal FOV with usable eyebox, sensor sample rate with end-to-end latency, offline classification accuracy with live false-activation rate, or theoretical bandwidth with sustained application throughput.

A prior-art matrix should include system, year/version, modalities, optical architecture, spatial sensing, application/runtime model, compute distribution, evidence level, limitations and relevance. Competitor descriptions must be neutral and cited.

## 5. Figure and diagram standard

### 5.1 Purpose and provenance

Every figure must answer a technical question and have:
- stable figure ID and concise title;
- one-sentence claim or question supported;
- source file and generation method;
- source data/input files and revision/hash;
- legend, units and coordinate-frame definitions;
- references to text interpreting it;
- evidence status: concept, architecture, simulation, measurement or photograph;
- provenance and usage rights.

### 5.2 Preferred figure forms

Use system context/deployment diagrams, block diagrams with physical/logical boundaries, timing/sequence diagrams, state machines, coordinate-frame graphs, optical path schematics, mechanical exploded/section views, power/thermal/dataflow diagrams, measured plots with uncertainty, Pareto trade spaces, and test-apparatus layouts.

### 5.3 Visual semantics

Use consistent colours and meanings throughout. Arrow style must have one declared meaning: it may encode data/control semantics or implementation maturity, but must not ambiguously encode both. In architecture diagrams, a solid arrow normally denotes a logical relationship or flow in the proposed design; it does not establish that the path is implemented. State implementation maturity in the caption/legend and distinguish implemented, proposed, optional and unverified paths explicitly. Label direction, units, clocks and reference frames. Separate physical hardware, firmware, runtime software, external services and user authority. Show the local safety path independently of remote compute. Never rely on colour alone.

### 5.4 Editable source

Prefer Mermaid for architecture/sequence/state diagrams where semantics remain precise; SVG generated from source for vector figures; Python/Matplotlib for plots; OpenSCAD/CADQuery and native CAD sources for geometry; notebooks for reproducible analysis. A rendered image without editable source is insufficient for a central architecture or result figure.

### 5.5 Photographs and concept images

A real hardware photograph must include date, prototype ID, context/setup and whether it was edited. Do not imply illustrative CAD is a manufactured prototype. AI-generated or artist-rendered imagery is permitted only as clearly labelled concept illustration. It cannot be evidence of hardware, optical performance, sensor placement, manufacturability, or a tested user experience. Never generate fake plots, ray-traces, CAD, circuitry or experimental apparatus.

## 6. Mandatory technical tables

At minimum:
1. product scope, non-goals and deployment domains;
2. subsystem responsibility and interface matrix;
3. requirements classification (approved requirement / hypothesis / assumption / source claim / measurement);
4. optical architecture comparison;
5. sensing modality comparison and incremental-value test;
6. spatial frame and calibration dependency table;
7. connectivity planes and endpoint contracts;
8. power, mass, thermal and compute budget with provenance for every value;
9. risk and failure-mode register;
10. evidence and test summary;
11. unresolved owner-decision register;
12. prior-art comparison.

Every numerical table must identify units, conditions, source and status. Illustrative scenario values must never appear styled as approved requirements.

## 7. Results and test reporting

Every result-bearing table should include:

| Field | Required content |
|---|---|
| Result ID | Stable experiment/test identifier |
| Claim/requirement | Claim or requirement tested |
| Configuration | Hardware, firmware, software, model and calibration versions |
| Data | Dataset ID, raw hash, split and exclusions |
| Procedure | Exact command or laboratory protocol |
| Environment | OS, toolchain, libraries, hardware and ambient conditions |
| Metric | Definition, unit and estimator |
| Outcome | Value, uncertainty/interval and sample count |
| Baseline | Comparator under matched conditions |
| Status | Pass / fail / indeterminate / exploratory / not run |
| Limitations | Confounds, scope and exclusions |
| Artifact | Report, raw data, log and analysis source |

For stochastic metrics, include sample size, repeated runs, confidence intervals or another justified uncertainty estimate, seed policy, grouping and dependence structure. Report p50/p95/p99/max for latency where appropriate, not only the mean. Report per-subject/per-session results when sample size permits.

A passing test is not proof of requirement satisfaction unless the acceptance rule was declared in advance and the tested configuration matches the claim scope.

## 8. Dataset and data-governance standard

Every dataset used in analysis, training, simulation or evaluation must have a manifest and datasheet.

Minimum dataset record:
- stable dataset ID, title, version and release date;
- source and exact URL/DOI/commit/archive;
- access date and source hash;
- creator/owner and license/terms;
- motivation and intended role;
- modality, channels, sampling rates, units and timing semantics;
- population, environment and acquisition apparatus where known;
- data format and size;
- labels, annotation procedure and known ambiguity;
- preprocessing, exclusions and transformations;
- participant/session/sequence grouping;
- train/validation/test split and leakage controls;
- missingness, imbalance, biases and known artifacts;
- privacy, consent, retention and redistribution constraints;
- known limitations and inappropriate uses;
- experiments, figures and tables using it.

Dataset classes:
- **PUBLIC_EXTERNAL:** published, license-checked source.
- **INTERNAL_CAPTURE:** project-acquired data under a documented protocol.
- **SYNTHETIC:** generated by an identified model/script and parameter set.
- **DERIVED:** processed from one or more parent datasets.
- **REFERENCE_FIXTURE:** deterministic calibration/regression input, not representative user data.

Split by the unit required by the generalization claim: participant, session, sequence/environment, device/configuration or time. Never randomly split highly correlated overlapping windows when claiming unseen participant/session performance. Fit preprocessing, normalization, feature selection and calibration only on appropriate training/calibration partitions.

Human-subject collection requires appropriate ethics, consent, privacy and safeguarding before collection. Minimize identifiable data. Record withdrawal, retention and deletion. Every modality must answer a defined research question.

## 9. Citation and source policy

Use numbered references or author–year consistently. Every factual claim about a product, standard, dataset, physical mechanism or prior result must cite its source close to the claim.

Prefer original papers, official standards, datasheets and primary documentation. Include exact version, section, page or DOI where practical. Distinguish vendor specification from independent measurement. State when a source is a preprint or unreviewed report.

External guidance informing this standard:
- IEEE Author Center, Research Reproducibility: https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/research-reproducibility/
- IEEE Author Center, Structure Your Article: https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/create-the-text-of-your-article/structure-your-article/
- Gebru et al., “Datasheets for Datasets”: https://arxiv.org/abs/1803.09010
- NIST AI Risk Management Framework 1.0, especially Measure: https://www.nist.gov/itl/ai-risk-management-framework

These are general method references, not endorsements of ORANTHRA.

## 10. Release quality gate

A white-paper revision may be released only when product terminology and system boundaries are consistent; every chapter has scope and status; figures have editable source or provenance; plots are reproducible from identified data/code; dataset licenses and restrictions are recorded; all quantitative claims have units, conditions and evidence; assumptions and measurements are distinguishable; limitations and adverse results are included; branch status is accurate; a red-team review finds no critical unsupported claim; and the public version excludes confidential details and personal/human-subject data.

A document can be structurally complete while evidence remains incomplete. It must then be released as a draft/prospectus, not as an empirical validation paper.
