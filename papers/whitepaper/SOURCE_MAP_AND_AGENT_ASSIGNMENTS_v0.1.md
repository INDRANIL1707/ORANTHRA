# ORANTHRA White Paper — Source Map and Agent Assignments

**Snapshot date:** 28 December 2026  
**Branch:** docs/oranthra-master-whitepaper-outline-v0.1  
**Status:** source-audit baseline; branch and PR state must be rechecked before release.

This file maps the available engineering work to manuscript chapters. It is not a merge approval. The paper may cite draft material only when it labels it as a proposal or draft and records the exact branch/commit.

## 1. Repository baseline

The current main README presents ORANTHRA as a unified human–computer environment and correctly states that the platform is in an architecture/research-engineering stage. It does not claim a completed visor, characterized optical engine, wearable BCI, custom silicon or qualified end-to-end system. Preserve this maturity boundary.

The product-level requirements seed states that no first application or numerical product requirements have been approved. Values in product profiles are scenarios, not approved requirements. The paper must preserve that distinction.

## 2. Existing source workstreams

| PR | Head branch | Base | State at snapshot | White-paper use | Integration caution |
|---|---|---|---|---|---|
| #21 | research/product-level-codesign-v0.6.0 | main | Open, non-draft | Product requirements, risk, traceability, metrology and evidence gates | #22 shares the same head but has a different base; reconcile, do not merge both blindly |
| #22 | research/product-level-codesign-v0.6.0 | research/hardware-architecture-v0.5.0 | Open draft | Alternate base for overlapping product/hardware co-design | Duplicate/overlapping history; review against #21 |
| #28 | agentic/v0.22.0-os-layer-sensorium | agentic/v0.21.0-rdc-organisation-bridge | Open draft | Foundational runtime/Sensorium contracts | Draft branch; verify exact code and tests |
| #30 | research/oranthra-system-codesign-v0.7.0 | agentic/v0.22.0-os-layer-sensorium | Open draft | Integrated optical, sensing, processing and HCI contracts | P0 interaction protocol is a test design, not a physical test result |
| #31 | agentic/v0.23.0-spatial-sdk-openusd-slam-contracts | agentic/v0.22.0-os-layer-sensorium | Open draft | Spatial SDK and frame/interface contracts | Must be read before #32/#33 |
| #32 | agentic/v0.24.0-reproducible-spatial-validation | #31 head | Open draft | Reproducible spatial validation infrastructure | Review dataset/split/toolchain details |
| #33 | agentic/v0.25.0-euroc-stereo-inertial-validation | #32 head | Open draft | A specific stereo-inertial validation increment | Benchmark evidence is not wearable product performance |
| #34 | research/oranthra-eyewear-optical-platform-v0.1 | main | Open draft | Current eyewear visor, ODE/OIS, CAD, reference models, notebooks and metrology plan | Concept CAD and proposed optical models are not physical qualification |
| #35 | research/us-access-thiel-evidence-2026-12 | main | Open draft | Fellowship application answers, deck outline and proof-gate references | Existing narrative is too narrow; rewrite around complete ORANTHRA product |
| #37 | research/oranthra-foundational-architecture-papers-v1.0 | #30 head | Open draft | Whole-system, runtime, visor, processing and qualification manuscripts | Use F01–F04/F06 source material selectively; do not concatenate manuscripts; exclude unrelated programme-specific manuscript content |
| #39 | agentic/v0.26.0-reality-system-runtime | #28 head | Open draft | Reality-based runtime, state, system fabric and compute placement | Architecture/reference increment; no production OS or full provider trust stack claimed |
| #40 | agentic/v0.27.0-spatial-interaction-runtime | #39 head | Open draft | Selected spatial runtime, compute-puck, buffer and handoff contracts | Branch contains mixed research material; use only product-relevant files and exclude unrelated model/programme names and their research content |
| #41 | docs/oranthra-master-whitepaper-outline-v0.1 | main | Open draft | Canonical outline, roadmap, authoring standard and paper workflow | This branch is the white-paper documentation baseline |

## 3. Dependency structure

The visible branch stack includes:

- OS/runtime: #28 → #39 → #40.
- Integrated system manuscripts: #28 → #30 → #37.
- Spatial validation: #31 → #32 → #33.
- Eyewear: #34 branches from main.
- Product/hardware co-design: #21 and #22 overlap the same head but use different base histories.
- Fellowship draft: #35 branches from main.

Do not merge the entire stack merely to simplify citations. First select one integration baseline, reconcile interfaces and duplicate changes, and run tests from that exact candidate. Source material may be cited by immutable branch/commit without declaring it integrated.

## 4. Assignment map

| Chapter/work | Primary agent | Primary sources to inspect | Deliverable |
|---|---|---|---|
| 1–4 Product/HCI | Product Research | main README, PRD seed, application/deck draft, HCI prior art | Problem framing, product thesis, first workflow and task measures |
| 5 System architecture | Lead Architect | HAA master, PR #30, F01 source manuscript, runtime system context | System context, node responsibilities, logical architecture |
| 6 Evidence/time | Runtime + Verification | OCSF/Sensorium contracts, event/time schemas, #39 | Event envelope, clock uncertainty, provenance and failure semantics |
| 7 Spatial | Spatial Engineer | #31–#33, frame/SDK documents and source datasets | Frame graph, spatial methods, split audit and validation results |
| 8 Optical/visor | Optical Engineer | #34, ODE/OIS documents, CAD, notebooks, experiment plan | ODE/OIS chapter, candidate trade study and measurement plan |
| 9 Neural/physiology | Acquisition Specialist | NEU acquisition documents and BCI evaluation protocol | Acquisition chain, baseline/ablation plan, dataset and ethics boundary |
| 10 Runtime | Runtime Architect | #28, #39, relevant #40 files, F02 | State, capability, authorization and task continuity chapter |
| 11 Connectivity/compute | Connectivity Engineer | OCSF, #39, product-relevant #40 docs/schemas/source | Link planes, compute placement, buffer ownership and handoff |
| 12 Integration | Systems + Hardware | #21/#22, #34, HAA documents, CAD and budget sources | Power/mass/thermal/RF/mechanical integration |
| 13–14 Human factors/safety | Safety/HF | product risks, optical safety, authorization and privacy sources | Human factors, hazards, threat model and safe-state |
| 15 Verification | Verification Lead | F06, product evidence imports, tests, dataset registry | Test taxonomy, measurement uncertainty and traceability |
| 16–17 Roadmap/open problems | Lead + Product | product plan, owner decisions and all subsystem handoffs | Stage gates, open engineering questions and conclusion |

## 5. Mandatory exclusions and language controls

- The master paper is about ORANTHRA's human–computer product. Do not name or develop separate intelligence-model or computational-substrate research programmes in this paper.
- Do not use internal programme labels as a substitute for an externally understandable functional description.
- Do not turn future neural, optical, spatial or compute capabilities into present-tense product claims.
- Keep the physical visor, body modules, compute puck and external ecosystem in the same system description.
- Do not assume EEG is necessary for the first useful product. Compare against non-neural baselines.
- Do not claim that a private GitHub repository is accessible to application reviewers.
- Do not imply that open PR branches are merged or independently reviewed.

## 6. Evidence snapshot already available

The 24 December reproduction report records a fresh archive-level software audit of ORANTHRA v0.7.0: 171 tests passed; 17 schemas passed meta-validation; nine notebook code-cell sets parsed/compiled; package checks, deterministic dry-run, wheel build and clean-target import passed. The demo injects deterministic test inference and causes no external provider side effect. This supports a tested software reference claim for that archive snapshot, not trained model quality or a live sensor-driven wearable product.

The visor workstream contains parametric CAD, Python reference models, notebooks, schemas and proposed optical measurement protocols. These support architecture and tooling maturity; they do not establish a manufactured or optically qualified visor.

The product-requirements seed is explicit that no first application or numeric product requirements were approved in that snapshot. Preserve this in the paper until the product owner resolves the relevant decisions.

Before publication, reproduce the tests against the exact source commit being cited and store a RES record. Older archive results must not be copied as results for newer branch heads.

## 7. Immediate review order

1. Product owner confirms the first validation workflow and specific physical object.
2. Lead Editor freezes product thesis and terminology.
3. Verification agent builds the claim/source ledger.
4. Optical, spatial, sensing and runtime agents submit chapter drafts with source packages.
5. Product and system architecture agents reconcile cross-domain interfaces.
6. Figure agent generates editable diagrams from those contracts.
7. Verification agent audits all datasets, plots, test records and claims.
8. Red-team reviews before manuscript revision 0.2.
