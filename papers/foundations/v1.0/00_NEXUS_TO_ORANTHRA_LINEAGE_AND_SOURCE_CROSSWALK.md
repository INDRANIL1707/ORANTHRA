# NEXUS → ORANTHRA: Recovery Record and Architectural Crosswalk

**Prepared:** 24 December 2026  
**Purpose:** preserve recovered source identity, map architectural continuity and prevent the historic project from being mistaken for a current ORANTHRA implementation.

## 1. Recovery result

The original public GitHub repository INDRANIL1707/NEXUS is accessible. Its main tree at the recovery snapshot contains 373 tree entries (191 file blobs plus directory entries). It is a distinct repository and is not renamed or overwritten by ORANTHRA.

The ORANTHRA repository INDRANIL1707/ORANTHRA is private and was accessible through the connected GitHub account with read/write permission. Its latest main-branch commits inspected in this recovery are dated 22–23 December 2026. Its open branches and pull requests carry substantial successor architecture and implementation work.

No ZIP archive or DOCX file was found among the tracked NEXUS GitHub blobs at the inspected main snapshot. The NEXUS repository contains the following substantial source items:

| Source | Location | Recovered status |
|---|---|---|
| Frontier-problem research assessment | NEXUS-CORE-folder/Frontier_problems.md | Retrieved as Markdown; 10 September 2026 working draft |
| NEXUS OS architecture | nexus-os/NEXUS_OS_README.md | Retrieved as Markdown; extensive semantic OS/system architecture |
| Master execution plan | nexus-os/papers/NEXUS-Master-Execution-Plan.md | Retrieved as Markdown; strategic plan, not a technical architecture authority |
| Engineering and research annex | NEXUS-CORE-folder/NEXUS_Engineering_and_Research_Annex_v2.0.pdf | File exists in the repository; not visually or textually audited in this recovery |
| Master engineering thesis / whitepaper | NEXUS-CORE-folder/NEXUS_MASTER_ENGINEERING_THESIS.pdf and duplicate nexus-os/papers/NEXUS_MASTER_ENGINEERING_WHitepaperv0.1.pdf | File exists in the repository; not visually or textually audited in this recovery |
| Safety programme stub | NEXUS-CORE-folder/NEXUS-Safety program.md | One-byte file; not a substantive safety specification |

The NEXUS top-level README is only a minimal title. The nexus-os/NEXUS_OS_README.md and Frontier_problems.md are the substantive Markdown sources recovered here.

The separate Library ZIP corpus **was recovered** in this pass and materialized under a dedicated staging directory; it is not part of the NEXUS GitHub tree. Thirteen curated packages passed ZIP member-integrity checks and SHA-256 recording, including NEXUS.zip, nexus-kernel(2).zip, two NEXUS SDK packages, the v1.3 digital twin, continuation packets, the current ORANTHRA prompt pack, ORANTHRA platform v0.7.0 and the 24 December eyewear v0.2 package. See 01_RECOVERED_ARCHIVE_INDEX_AND_INTEGRITY.md for exact size/hash/evidence boundaries. The Library inventory exposed 134 ZIP entries overall, but only the curated 13 were materialized and screened in this pass.

## 2. NEXUS concepts that survive

| NEXUS concept | ORANTHRA successor formulation | Status |
|---|---|---|
| Intent-first computing rather than app-first interaction | RHWCC state and task-continuity architecture | Retained and formalized as a falsifiable hypothesis |
| World/context/memory/intent/capability/action abstractions | B/W/T/M/U/P typed state, Task Capsule, evidence/hypothesis records, provider capabilities and authority | Retained with stricter semantic separation |
| Human signal bus | Sensorium events and source-specific adapters | Retained; no common raw-signal semantics are assumed |
| EEG/EMG/gaze/voice/vision/IMU input portfolio | NIRA, OIS/SIE, AIE, GIE/CIE, somatic and conventional adapters | Retained, with per-modality quality and physical distinctions |
| Intent IR and Action IR | Typed observations, intent hypotheses, InteractionPlan, CommandRequest, permit and outcome contracts | Refined; inference and execution authority are separate |
| Personal agent and context graph | IIPE, KEI, Task Capsule, RHWCC and replaceable model providers | Distributed across explicit components; not one all-powerful agent |
| Compute fabric | Node A/B/C/D placement, federation, provider capabilities and IPP workload placement | Retained and made locality/resource aware |
| Adaptive near-eye optics | ORANTHRA eyewear visor with separate ODE output and OIS input/measurement engines | Retained and expanded into physical subsystem architecture |
| Closed-loop human–computer interaction | Evidence → hypothesis → interaction plan → scoped authority → provider receipt → independently checked outcome | Retained, with additional failure and audit semantics |

## 3. Concepts that are superseded or narrowed

1. NEXUS as active project identity. ORANTHRA is the current project. NEXUS remains a historical source and predecessor name only.
2. Personal agent as the central system abstraction. ORANTHRA is a reciprocal human–world–compute environment. A model or agent is a replaceable participant, not the system authority.
3. One generalized signal-to-intent path. EEG, EOG, camera gaze, sEMG, voice, gesture, and conventional controls measure different phenomena. Each needs a specific acquisition, clock, calibration, quality and inference contract.
4. Intent-to-action as one transition. ORANTHRA separates interpretation, task/intent commitment, interaction compilation, capability resolution, per-operation authority, execution, receipt and independent outcome verification.
5. Eyewear as the complete product. The eyewear visor is Node A of a four-domain deployment architecture, not the whole ORANTHRA platform.
6. OS as replacement kernel. The present OS layer is a user-space semantic/runtime layer over existing host OSs and platform drivers. It is not a bootable kernel, hypervisor or universal driver suite.
7. A future custom accelerator as an assumed requirement. IPP is a heterogeneous execution and data-movement architecture. Custom logic must be justified by measured bottlenecks against tuned CPU/GPU/NPU/DSP and standard IP baselines.

## 4. Current ORANTHRA architecture and implementation anchors

The following state was recovered from exact repository branches, open pull requests and Notion records. These tracks are not all merged into main.

| Track | GitHub anchor | Recovered scope | State at inspection |
|---|---|---|---|
| HAA-0.2 hardware baseline | main | Nodes A–D, H1–H8 domains, deterministic spatial path, multimodal evidence path, action path, OCSF and IPP stance | On main |
| Product co-design / hardware v0.6.4 | PR #21; branch research/product-level-codesign-v0.6.0 | Metrology, thermal-to-registration, real-time workload admission, requirement/evidence import, artifact integrity and guard-banded decisions | Open, unmerged; PR reports a conflict against main |
| Hardware stack v0.6.4 | PR #22; branch based on research/hardware-architecture-v0.5.0 | Product/hardware methods, metrology and acceptance supplements | Open draft, unmerged |
| OS/Sensorium | PR #28; agentic/v0.22.0-os-layer-sensorium | User-space input/event runtime, intent and command handoff, capability and authority boundaries | Open draft, unmerged |
| Spatial SDK | PR #31; agentic/v0.23.0-spatial-sdk-openusd-slam-contracts | Provider-neutral scene/localization/trajectory contracts and OpenUSD/SLAM adapters | Open draft, unmerged |
| Reproducible spatial validation | PR #32; agentic/v0.24.0-reproducible-spatial-validation | Native build, KITTI validation harness, self-hosted runner instructions | Open draft, unmerged; real native execution not claimed |
| EuRoC VIO validation | PR #33; agentic/v0.25.0-euroc-stereo-inertial-validation | Stereo-inertial dataset validation, ROS bag conversion, ORB-SLAM3/VINS-Fusion runner and metric evaluator | Open draft, unmerged; dataset/native run not claimed |
| HAA-0.3 system co-design | PR #30; research/oranthra-system-codesign-v0.7.0 | P0–P6 dataflow partitions, optical/HCI/neural contracts, local deterministic path, IPP reference, P0 world-registered interaction protocol | Open draft, unmerged |
| Kernelized Ecosystem Intelligence | PR #29; research/oranthra-kernelized-ecosystem-intelligence-v0.1.0 | Typed kernel graph, persistent intent, task and outcome continuity | Open draft, unmerged |
| Eyewear visor / ODE-OIS | PR #34; research/oranthra-eyewear-optical-platform-v0.1 | Physical visor architecture, ODE/OIS, CAD and reduced-order models, schemas, notebooks and work packages | Open draft, unmerged |

## 5. Terminology lock for this paper series

- ORANTHRA: the current integrated human–world–compute platform and product/research identity.
- NEXUS: historical predecessor and source lineage. Do not use as the active product name.
- Eyewear visor: canonical name for Node A. The prior transcription variant “iwear/IWARE” is not a component or product.
- Node A: eyewear visor and its optical/spatial sensing and local deterministic endpoint.
- Node B: body-worn sensing and haptic/acquisition modules.
- Node C: compute reservoir, workstation or host-class compute.
- Node D: external phones, PCs, displays, robots, machines and permissioned services.
- ODE: Optical Display Engine — outgoing optical presentation chain.
- OIS: Optical Interaction Sensing — inward eye and outward world measurement system.
- NIRA: neural/neuromotor reconstruction and evidence interpretation, not action authorization.
- IIPE: Interaction Interpretation and Prediction Engine, which proposes hypotheses and semantic projections, not permissions.
- Sensorium: typed event ingress, time/provenance, freshness and source-quality fabric.
- Interaction Compiler: chooses a least-disruptive sufficient presentation/interaction plan; does not execute.
- CFR / CommandAuthority: authority, commitment, permission, risk, confirmation and execution-receipt boundary.
- IPP: heterogeneous interaction processing platform; not automatically one custom accelerator or chip.
- KEI: Kernelized Ecosystem Intelligence research stream; not an OS kernel and not merged with RDC theory.
- RDC/ARC: separate foundational computational research. ORANTHRA may consume a versioned backend contract; it must not absorb RDC assumptions or claim a validated new physical substrate.

## 6. Evidence boundaries carried forward

The NEXUS Frontier Problems document explicitly distinguished established evidence, inference, hypothesis and speculation. ORANTHRA tightens the evidence record with measurement/proof classes and claim-level status.

The following must remain separate:

- observed sensor values versus reconstructed tokens;
- direct decoding versus context-conditioned completion versus prediction;
- sensor quality versus model confidence;
- intent confidence versus user commitment;
- commitment versus authorization;
- a permit versus a provider receipt;
- a provider receipt versus independently verified physical outcome;
- local software/schema/unit tests versus hosted CI;
- synthetic/reduced-order simulation versus solver execution;
- solver execution versus calibrated physical measurement;
- a measurement versus an approved acceptance decision.

## 7. Recovery caveats and next actions

- The archived NEXUS PDFs are present but were not audited in the active recovery. Before quoting them, render and inspect every page, then extract searchable text and record checksums.
- The NEXUS and ORANTHRA Library ZIPs listed in the recovered archive index are now byte-verified in the recovery staging area. Do not infer that the entire 134-item Library ZIP inventory was audited.
- Do not modify the NEXUS repository as part of normal ORANTHRA development. Keep lineage as a read-only source unless an explicit archival correction is approved.
- Update only successor documents and add source crosswalks. Preserve old NEXUS and early ORANTHRA drafts for traceability.
- The recovered NEXUS SDK is not migrated. Its standalone JavaScript/TypeScript package passed 26 Node tests and schema-fixture validation during this recovery, but it still needs an ORANTHRA protocol/identity/transport/permission conformance ADR before adoption.
- The NEXUS v1.3 Digital Twin archive carries a historical 19 October 2026 release validation (27 tests and software/geometry/bridge checks) with synthetic sensor inputs; its own report marks Blender/Cycles, Unreal, Isaac, optical physics, biosensors, human-fit biomechanics and measured power/thermal performance unvalidated.
- The 23 December ORANTHRA Environment Master Prompt Pack v0.1 is the current dispatch baseline: Global Context + exactly one specialist prompt + task assignment. Prompt 15 is the required migration/audit procedure. The 24 December eyewear v0.2 package governs its physical subdomain.
- Reconcile each paper against the exact branch head and PR diffs before external publication.
