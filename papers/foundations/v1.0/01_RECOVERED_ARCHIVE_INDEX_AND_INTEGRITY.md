# 01 — Recovered NEXUS / ORANTHRA Archive Index and Integrity Record

**Recovery snapshot:** 24 December 2026  
**Working location:** local recovery staging only; original archives remain unchanged.  
**Purpose:** record exact source packages recovered from the Library, their byte identity, contents screened and what is—or is not—established by them.

## 1. Recovery model

Three source classes are deliberately separate:

1. **NEXUS GitHub repository** — a public historical source repository with its own commit history. It remains read-only for ordinary ORANTHRA work.
2. **Library ZIP archives** — versioned source packages and continuation artifacts uploaded across earlier sessions. They are not the same object as the NEXUS GitHub repository, and some contain source trees absent from the repository snapshot.
3. **ORANTHRA successor repository and prompt packs** — current architectural/implementation sources. These govern new names and decisions; they do not erase NEXUS provenance.

All listed ZIP files were materialized into a separate recovery staging directory and passed Python zipfile integrity checks with no corrupt member reported. SHA-256 values were computed over the materialized archive bytes. This verifies package-byte integrity in the recovered copy, not authorship, completeness, scientific correctness or reproducibility of every contained experiment.

Only the curated set below was materialized and screened in this pass. The Library inventory exposed 134 ZIP entries in total; this record does **not** assert that all 134 were downloaded or audited.

## 2. Core recovered archive manifest

| Archive | Bytes | ZIP entries | SHA-256 | Screened purpose / caveat |
|---|---:|---:|---|---|
| NEXUS.zip | 3,434,397 | 567 | 48c97d55f65a3e2d05625b152594c8f5d5809d4025780eea868470daa7f0ca96 | Broad NEXUS source package: research/architecture docs, Python host/runtime components, C++ native components, Android bridge scaffolding, optics, memory, trust and tests. It differs from the NEXUS GitHub tree; keep both. |
| nexus-kernel(2).zip | 323,597 | 192 | 62a8faba622ef78e69d284218c690a3c96cbf78df5f1ba54c35680b7eb20bc55 | Legacy semantic-kernel package. Same bytes as nexus-kernel(1).zip in the Library inventory. Historical test note in ORANTHRA v0.7.0 reports 296 collected; full suite blocked by optional pyedflib and a long-running experiment timeout. |
| NEXUS_MASTER_ARCHITECTURE_CONTINUATION_PACKET_v4.0.zip | 1,335,988 | 6 | b414fe2777474738d11cf9a4a955bb3e4d2c9b5e68a17b9967316591cf3e5499 | Contains canonical architecture consolidation, v4.0 continuation prompt, source map/corrections, v3.1 master build prompt and a PDF annex. The PDF has not been audited page-by-page in this pass. |
| NEXUS_ACTIVE_CONTINUATION_V3_2026-10-10.zip | 653,650 | 148 | 3a235135892508f828a254e12b769e3b896cb198275a18510dfa82c3ba48b5c7 | Historic continuation handoff and active code copies; must not be confused with later ORANTHRA source-of-truth records. |
| nexus_v1_integrated_prototype.zip | 205,224 | 152 | dfa97e31ab5ca6277aa402cbf682b5dcd0ce4878be0762508b9408a21b3e8c08 | C++20 core, Python runtime, Android AIDL scaffold, tests and compiled/cache artifacts. A current clean build from source was not performed in this recovery; bundled binaries are not proof of rebuildability. |
| NEXUS_SDK_v0.1_source.zip | 60,692 | 48 | dbb5fbc1009153bb89734d3f6e0996891801b9319a622915400e1f2920220364 | Repository-wrapped TypeScript/JavaScript SDK source, protocol v1 schema/fixtures, client, local transports, development reference bridge, tests and CI workflow. |
| NEXUS_SDK_TypeScript_v0.1.zip | 56,511 | 41 | f383dd98ce78dc749b1f50162ddb886c7b6d8c6bca94aff37cf272bea3c69cb3 | Standalone TypeScript/JavaScript SDK package. The 27 package files are byte-identical to the corresponding SDK files in NEXUS_SDK_v0.1_source.zip; the outer source bundle adds repository-level wrapper material. |
| NEXUS_DigitalTwin_v1_3_Continued_Build.zip | 24,846,132 | 94 | e20428cdf048e6a25d25baa74e13b40c14f33a5721707fc1156be91d0c55f20e | Historical USD(A)/GLB/STL, web viewer, geometry, Blender/Isaac/Unreal integration scaffolds and a 19 October 2026 release-validation record. Treat its recorded results as historical NEXUS evidence, not current ORANTHRA qualification. |
| ORANTHRA_Master_Prompt_Pack.zip | 53,402 | 18 | ef2260998411b33b750e2087025356f71fe2633d6035c635a563966b0948df3b | Earlier ORANTHRA specialist prompt pack; retains global directive, programme roles and specialist prompts. |
| ORANTHRA_Environment_Master_Prompt_Pack_v0.1.zip | 109,976 | 24 | afded8acf629bc17e917fafb0388a79842d565c3a8fd09e2b0921d40c38d9f73 | 23 December 2026 pack with global context, task template, repository update plan and 15 specialist prompts, including Prompt 15 for NEXUS migration. This is the active prompt-dispatch baseline unless a later accepted source supersedes it. |
| oranthra-platform-v0.7.0.zip | 302,232 | 156 | 53aa6d4b2a71a5210d09d89b44198484f7792eeacc34a16c6f50b523e4997703 | 20 December 2026 expanded reference baseline; contains architecture, decisions, experiment ledger, status/handoff and migration archive hashes. |
| ORANTHRA_Eyewear_Visor_Optical_Platform_v0.2.zip | 14,002,923 | 152 | e1f397f9734bff6d89a8329f3e88c0bfc13eba2c42777400cfb9c45d0205e193 | 24 December 2026 eyewear/ODE/OIS package, CAD/assembly, schemas, model notebooks, evidence, FMEA, source crosswalk and GitHub handoff for PR #34. This is the most current eyewear package recovered in this pass. |

## 3. Cross-checks and executions performed during this recovery

### 3.1 NEXUS source archives

The ORANTHRA v0.7.0 package includes migration/source_archive_hashes.sha256. Its recorded hashes for NEXUS.zip and nexus-kernel(2).zip match the recovered bytes above. This confirms byte identity with that earlier archive manifest. The archives were intentionally retained as historical source inputs rather than copied wholesale into the ORANTHRA repository.

The NEXUS GitHub main tree and NEXUS.zip are separate source views. The GitHub tree inspection found 373 tree entries (191 file blobs plus directories); the ZIP has 567 entries. Differences are expected and must be reconciled by path/hash rather than assuming either is a mirror of the other.

### 3.2 NEXUS SDK source verification

The two SDK archives contain 27 common package files with identical SHA-256 hashes. The standalone TypeScript/JavaScript package was exercised under Node.js v22.16.0 in the recovered environment:

- node --test: **26 passed, 0 failed**.
- node --check on package source, transports, bridge and examples: passed.
- JSON Schema Draft 2020-12 fixtures: **23 valid request fixtures accepted; 4 invalid request fixtures rejected; 0 classification mismatches**, using Python jsonschema 4.26.0.

These are local package tests. They do not establish runtime integration, Android Binder/AIDL availability, production authentication, OS identity binding, hardware access, a high-rate sensor data plane or conformance against a live ORANTHRA runtime. TypeScript static checking was not run because the package's typescript dev dependency was not installed in the recovery environment.

The SDK package itself identifies as @nexus-environment/sdk 0.1.0. It is a historical source candidate, not an ORANTHRA SDK release. Its protocol must be compared with current ORANTHRA contracts before any migration or compatibility adapter is authored.

### 3.3 Historical NEXUS Digital Twin v1.3 evidence

The included reports/release_validation.json is dated 19 October 2026 and records:
- both screen-first and waveguide GLB/USD/browser variants built;
- OpenSCAD outputs checked against source hashes;
- geometry audit passed;
- eight VTK shaded engineering renders generated;
- inline browser JavaScript syntax checked;
- **27 Python tests passed**;
- package/behavior validation passed;
- a process-level UDP/HTTP bridge smoke test passed;
- one-command stack launch/feed/shutdown passed with **synthetic derived features**, not physical sensors.

The same report explicitly records that Blender/Cycles, Unreal Engine compilation/run, Isaac Lab/Sim, physical optics, calibrated biosensors, human-fit biomechanics, manufacturing tolerances and measured power/thermal performance were not validated. The browser WebGL attempt did not initialize in that host. This report is a historical, bounded NEXUS Digital Twin result; it is not a repeat on ORANTHRA v0.2.

### 3.4 ORANTHRA Eyewear Visor v0.2 evidence

The package's BUILD_RESULTS.md reports its own local software/schema/notebook and geometry checks. The exact reported results and limitations are reproduced in its source record, not upgraded here. The key boundary is unchanged: no direct P0 optical bench measurement, eye-safety qualification, human study, RCWA/FDTD, FEM/CFD, full prescription or production release is claimed.

GITHUB_HANDOFF.md points to ORANTHRA PR #34, open/draft/unmerged, with exact branch/head information. The PR state must be refreshed in GitHub before any later integration decision.

## 4. Recovered prompt and architecture lineage

### 4.1 Current ORANTHRA prompt authority

ORANTHRA_Environment_Master_Prompt_Pack_v0.1.zip contains:
- 00_GLOBAL_CONTEXT.md;
- TASK_ASSIGNMENT_TEMPLATE.md;
- REPOSITORY_UPDATE_PLAN.md;
- MASTER_PROMPTS.md and ALL_IN_ONE.md;
- 15 specialist prompts spanning programme architecture, SDK/ABI, runtime/IIPE, host OS, neural acquisition, optics, multimodal engines, OCSF, IPP, applications, security, verification, product integration, agent operations and NEXUS migration.

The dispatch rule is explicit: global context + exactly one specialist prompt + one concrete task assignment. The project orchestrator owns conflicts. Prompt 15 requires exact archive and SDK inventory, hash, license, test and semantic-contract audit before migration; it forbids claims of migration completion until source is present and conformance tests pass.

ORANTHRA_Master_Prompt_Pack.zip is an earlier specialist prompt generation. The newer 0.1 Environment Pack is the preferred current prompt baseline. The 24 December eyewear v0.2 package is more recent for its physical/optical subdomain.

### 4.2 Recovered NEXUS master-build and optical research sources

The 24 December eyewear package preserves legacy source files under references/legacy-nexus/, including:
- NEXUS_MASTER_BUILD_PROMPT_FINAL.md (65,896 bytes; source file retained);
- NEXUS_OPTICAL_ENGINE_DEEP_DIVE_v1.0.md;
- MASTER_TECHNICAL_RND_WHITEPAPER.md;
- NEXUS_MULTI_ARCHIVE_AUDIT_2026-10-10.md;
- NEXUS_master_assembly.step.

These are preserved under historic identifiers for lineage. The master build prompt's durable constraints remain useful only where consistent with ORANTHRA's newer global prompt: build/test real vertical slices; keep evidence and hypothesis distinct; keep control and data plane separate; preserve local reflex/display paths; route all effects through capabilities and policy; do not claim neural thought decoding or solved optics; simulation is not hardware. Where older NEXUS terminology conflicts, ORANTHRA's 23–24 December source governs new work.

The historical STEP assembly is a neutral reference asset. It is not a parametric ORANTHRA CAD source and its inclusion does not demonstrate a manufacturing-ready product.

### 4.3 NEXUS continuation packet

NEXUS_MASTER_ARCHITECTURE_CONTINUATION_PACKET_v4.0.zip includes a v4.0 continuation prompt, source map/corrections and canonical consolidation v3.2. It is useful for historical architecture context; it does not supersede the 23 December ORANTHRA environment prompt or 24 December eyewear v0.2.

## 5. NEXUS concepts and artifacts: keep / adapt / retire

| Legacy artifact or idea | ORANTHRA treatment |
|---|---|
| IntentIR / ActionIR | Adapt only through explicit hypothesis, commitment, CommandRequest, permit, receipt and outcome semantics |
| Capability Graph | Map to versioned capability/provider registry with native OS identity and receiver-side permission checks |
| Personal Agent / semantic OS | Distribute into runtime, IIPE, KEI, Task Capsule and provider services; retain user-space OS strategy |
| Context/World/Memory | Preserve as typed, provenance-bearing stores with scope, retention, consistency and expiry |
| Compute Fabric / Reservoir | Map to Nodes A–D and IPP/KSOI workload placement with measured locality, thermal and energy constraints |
| NEXUS SDK | Historical source candidate only; audit schema, operation semantics, identity, transport and tests before any migration |
| NEXUS optical deep dive | Preserve its source/modulator/relay/coupler/guide/eyebox chain and experiment logic as lineage; re-evaluate each candidate against current evidence |
| NEXUS Digital Twin v1.3 | Preserve as historical geometry/software evidence; do not call it a current ORANTHRA or physical-optics twin |
| NEXUS master assembly STEP | Reference geometry only until imported, reconciled and made parametric under ORANTHRA ownership |
| NEXUS custom optical/compute ambition | Hypothesis only; retain alternative architectures and kill criteria until physical and measured evidence selects a branch |

## 6. Recovery limitations

- The curated core package above is not every ZIP in the user's Library. The inventory showed 134 ZIP entries, of which this pass materialized and integrity-checked 12 relevant packages.
- The NEXUS PDFs in the GitHub tree and the PDF annex in continuation packet v4.0 were not rendered and audited page by page in this pass. Do not quote technical claims from them until a dedicated visual/text review is completed.
- The legacy master STEP file was inventoried but not re-opened in a CAD kernel here. Its current geometry validity, feature history and tolerances are not newly established.
- The digital twin's historical validation report is recorded, but the build was not rerun here.
- The NEXUS SDK tests were rerun locally; the runtime, Android/AOSP and hardware integration were not.
- Library archive integrity does not establish that every file in each archive is complete, licensed for redistribution, physically valid or scientifically correct.

## 7. Next-source order

1. Close the current OCSF ↔ Sensorium ↔ OIS/ODE contract questions in 02_NEXT_NODE_SENSORIUM_ODE_CONTRACT_CLOSURE.md.
2. Keep the SDK migration as a separate ADR and conformance task; do not transplant source code merely because its API looks familiar.
3. Complete page-by-page review of the recovered thesis/annex PDFs before using them as technical citations.
4. Reconcile the NEXUS Digital Twin and STEP assets only against a named ORANTHRA geometry/configuration baseline and new reproducible evidence.
5. Preserve all source archives and original hashes unchanged.
