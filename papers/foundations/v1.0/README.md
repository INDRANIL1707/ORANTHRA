# ORANTHRA — Foundational Architecture Papers

**Series:** ORANTHRA Foundational Architecture Series  
**Working revision:** 1.0-draft  
**Prepared:** 24 December 2026  
**Status:** architectural manuscripts for internal technical review; not peer-reviewed, not empirically validated as a complete system, and not submission-ready.

## Purpose

This series consolidates the recovered NEXUS architecture lineage with the current ORANTHRA implementation and research records. It does not replace the source specifications, accepted repository history, open pull requests, or individual subsystem documents. The papers define the architecture and the falsifiable research programme that connects those artifacts.

## Canonical source order

1. Accepted Git commits, code, schemas, tests, experiment manifests, evidence ledgers and accepted architecture decisions.
2. Exact branch/PR heads and their review state.
3. Referenced primary research, standards, datasets and source artifacts.
4. Notion records as coordination, status and navigation mirrors.
5. Chat summaries and prior prompts as continuity aids only.

When sources disagree, record the conflict and reconcile against exact Git state. Do not silently rewrite history or promote a proposal to an accepted requirement.

## Paper set

| ID | Manuscript | Architectural responsibility | Maturity |
|---|---|---|---|
| F01 | Reciprocal Human–World–Compute Architecture | Whole-system state, planes, boundaries, task continuity and evidence-to-effect semantics | Architecture proposal |
| F02 | Sensorium and the Evidence-to-Effect Runtime | Multimodal event/time fabric, evidence and hypothesis rails, intent, interaction compilation, authority and receipts | Runtime/contract proposal |
| F03 | Eyewear Visor: ODE/OIS Physical Architecture | Node A product boundary, optical output, eye/world sensing, local deterministic path and multi-physics co-design | Hardware architecture proposal |
| F04 | Heterogeneous Interaction Processing Platform | Workload/dataflow, memory/interconnect, descriptor ownership, locality, bounded service and custom-logic gates | IPP architecture proposal |
| F05 | Persistent Intent and Kernelized Ecosystem Intelligence | Typed kernel composition, intent/task continuity, memory classes and independently verified outcomes | KEI research proposal |
| F06 | Evidence-Driven Qualification and Proof Protocol | Evidence taxonomy, metrology, virtual-to-physical proof, uncertainty, artifact integrity and acceptance gates | Verification methods proposal |

## Lineage and source reconciliation

See 00_NEXUS_TO_ORANTHRA_LINEAGE_AND_SOURCE_CROSSWALK.md and 01_RECOVERED_ARCHIVE_INDEX_AND_INTEGRITY.md. The historic NEXUS repository and the ORANTHRA successor are kept intact as separate Git histories; 13 curated Library ZIP packages were also recovered and hash-verified. NEXUS is lineage, not a parallel active product identity.

## Recovery and next integration node

- 01_RECOVERED_ARCHIVE_INDEX_AND_INTEGRITY.md records the recovered NEXUS/ORANTHRA ZIP sources, SHA-256 values, local SDK test results and historical digital-twin validation boundaries.
- 02_NEXT_NODE_SENSORIUM_ODE_CONTRACT_CLOSURE.md defines the next technical node: close OCSF quality versus Sensorium confidence, native capture time, spatial calibration/covariance, ODE presentation semantics and payload security before a Node A vertical slice.

## Required companion sources

- ORANTHRA system model: docs/45_ORANTHRA_SYSTEM_ARCHITECTURE_v0.20.md.
- HAA-0.2 baseline: hardware/HAA-0.2/docs/architecture/HAA-0.2-master-architecture.md.
- HAA-0.3 integration and contracts: hardware/HAA-0.3/.
- OS/Sensorium implementation proposal: docs/61_OS_LAYER_SENSORIUM_AND_COMMAND_RUNTIME_v0.22.md on the v0.22 line.
- KEI architecture and contracts: docs/62–docs/67 on the KEI branch.
- Eyewear ODE/OIS and runtime: hardware/eyewear/docs/01–docs/11 on the visor branch.
- Product co-design, metrology and evidence acceptance: PR #21 and #22, v0.6.4 line.
- Spatial SDK and validation: PRs #31–#33.

These are branch-specific source references. They are not all merged into main.

## Publication policy

Each manuscript must be revised against the exact branch heads before external release. Every factual claim requires a source record. Every experiment must have a protocol, environment, code and data version, raw-artifact hashes, uncertainty and result status. A simulation, unit test, schema check or CAD render must never be described as a direct physical measurement.

No novelty claim is made for multimodal fusion, smart eyewear, agent orchestration, task memory, an OS-like assistant, waveguides, metasurfaces, or heterogeneous compute individually. Any novelty claim must survive a direct prior-art comparison and a matched falsifiable experiment.

## Current limitations

- The current papers specify architecture and proposed tests; they do not establish a complete ORANTHRA implementation.
- The current open PRs remain open/draft/unmerged unless their exact GitHub state changes.
- Hosted GitHub Actions did not execute tests in the latest reviewed incident records; failures with runner ID zero and no steps are infrastructure-blocked, not passing tests and not source-code test failures.
- The eyewear package records local software/model checks, but the P0 direct optical bench experiment has not been executed.
- Native OpenUSD and VIO execution remain outstanding; PR #32/#33 contain harnesses and protocols, not proof of a completed native benchmark.
- The KEI reference is not a production runtime or trained intelligence model.
- RDC/ARC remains a separate foundational research programme. ORANTHRA only consumes a versioned backend contract; it does not absorb or certify RDC theory.

## Next review order

1. Review F01 and freeze only the shared vocabulary and system boundary.
2. Red-team F02 and the evidence/authority boundary.
3. Reconcile F03 to the current visor PR #34 and ODE/OIS contract, including recent optical eye-sensing prior art.
4. Reconcile F04 against the HAA-0.3 IPP descriptor and queue references.
5. Review F05 against KEI PR #29 and close its persistent-storage and integration gaps.
6. Close ORA-INT-NODE-01 contract decisions and conformance tests before Node A integration.
7. Approve one P0 proof task, the measurement chain and owner-specified thresholds before any direct physical acceptance claim.
