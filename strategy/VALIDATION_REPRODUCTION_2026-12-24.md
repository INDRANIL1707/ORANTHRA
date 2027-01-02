# Reproducible Package Audit — 24 December 2026

**Purpose:** record fresh local verification of the latest accessible RDC, INT×RDC and ORANTHRA package snapshots.  
**Scope:** archive-level software validation only. This does not establish physical hardware performance, independent scientific replication, trained-model quality or production readiness.

## 1. Environment

- Python 3.13.5
- pytest 9.0.2
- NumPy 2.3.5
- SciPy 1.17.0
- PyTorch 2.10.0+cpu
- CUDA unavailable in this runtime
- C++ compiler: g++ 14.2.0 (Debian build)

All archives were extracted with path-traversal checks before test execution. The source archives in the Library were not modified. The INT schema repair described below was applied only to a disposable extracted working copy.

## 2. ORANTHRA v0.7.0

**Input archive:** oranthra-platform-v0.7.0.zip  
**SHA-256:** 53aa6d4b2a71a5210d09d89b44198484f7792eeacc34a16c6f50b523e4997703

### Fresh results

| Check | Result |
|---|---|
| PYTHONPATH=src python -m pytest -q | **171 passed in 13.10 s** |
| python scripts/validate_package.py | **PASS** |
| JSON Schema meta-validation | 17 schemas passed |
| Notebook code validation | 9 notebook code-cell sets parsed/compiled |
| Package structure / Python AST checks | **PASS** |
| PYTHONPATH=src python scripts/run_demo.py | **PASS** |
| Wheel build | **PASS**, oranthra_platform_reference-0.7.0-py3-none-any.whl |
| Clean-target install/import | **PASS**; oranthra and QualityAwareIIPE imported |

### What the demo actually proves

The reference vertical slice accepted two synthetic observations, created an instruction hypothesis, passed through a task/commitment trace and reached allow_dry_run. The demo injects deterministic test inference. It invokes no external provider and causes no real-world side effect.

### Critical maturity boundary

The package contains:
- typed observations, instruction hypotheses, instructions, capabilities, authorization receipts and execution receipts;
- event-time and clock-uncertainty handling;
- causal time-aware evidence fusion and quality-aware IIPE reference modules;
- calibration, abstention and null false-activation metrics;
- persistent task/continuity and execution-outbox references;
- provider admission and policy/authorization boundaries;
- first-order optical budget calculations and evaluation scaffolding.

It does **not** contain trained IIPE/NIRA/INT/RT-JEPA–WSM weights, real sensor acquisition, a validated gaze estimator, real participant study, a calibrated waveguide/near-eye display, a production host OS adapter, distributed production consistency or product-market-fit evidence. The IIPE model is explicitly untrained; the runnable demo uses injected deterministic inference. The optical calculator is scalar first-order, not a ray-traced, RCWA/FDTD or bench-correlated model.

**Interpretation:** ORANTHRA has a tested software reference platform and a deterministic dry-run vertical slice. It is not yet a live multimodal product or wearable hardware prototype.

## 3. RDC Frontier Research v0.2 — 22 December 2026

**Input archive:** RDC_FRONTIER_RESEARCH_2026-12-22_v0.2.zip  
**SHA-256:** 842443f544607978525cdcf0f88bb15e0713170d3afa0af9dca4ed5f20dfa8d6

### Fresh results

| Check | Result |
|---|---|
| PYTHONPATH=src python3 -m pytest -q tests | **28 passed in 2.53 s** |
| python3 -m compileall -q src tests | **PASS** |
| PYTHONPATH=src python3 run_frontier_experiment.py | **PASS**, structured reference output generated |
| C++20 thermal oracle build (-O2 -Wall -Wextra -Werror) | **PASS** |
| C++20 thermal oracle execution | **PASS** |

The Python reference and C++20 two-node thermal oracle agree to maximum absolute difference **1.5987211554602254 × 10⁻¹⁴**, below the declared **5 × 10⁻¹²** tolerance.

The finite research increment includes:
- complete joint-kernel quotient checks;
- a finite exact-rational organisation dual-control witness;
- persistent-parameter retention and observation-conditioned posterior/action choice;
- energy-price reversal between co-organised sensing/process choice and fixed organisation;
- a two-node thermal model with an energy-balance check;
- Bellman recursion cross-checked against exhaustive finite action-sequence enumeration.

These are exact finite/software and illustrative numerical results. The thermal parameters are illustrative, not calibrated to a physical device. The package does not demonstrate an RPE/RCF device, physical energy advantage or an experimentally validated computational substrate.

## 4. INT × RDC v0.7.6 Cycle 5

**Input archive:** INT_RDC_v0.7.6_CYCLE5.zip  
**Archive scope:** 934 members; extracted working copy used for the run.

### Unmodified archive result

Command: python -m pytest -q

**Result:** 378 passed, 1 failed, 85 unittest subtests passed.

The single failing test is:
tests/test_agent_workspace.py::AgentWorkspaceTests::test_task_packets_validate

It exposes two enum mismatches in:
orchestration/schemas/multi_system_task.schema.json

1. A task packet at orchestration/inbox/WP-RDC-RDPC-ASM-001/TASK.json uses lane architecture, which is absent from the schema's allowed lane enum.
2. The same task packet uses evidence class FORMAL_SOURCE, which is absent from the schema's allowed evidence-class enum.

This is a schema/fixture contract mismatch. It is not evidence that all other INT/RDC tests failed; 378 tests and 85 subtests passed in the unmodified run.

### Disposable-copy patch experiment

Only in the extracted working copy, the schema enum was extended with:
- lane: architecture
- evidence class: FORMAL_SOURCE

The second value is semantically useful because authored formal source must remain distinguishable from FORMAL_MODEL and FORMAL_PROOF_CHECKED; source authored is not a checked proof.

After this local-only patch:

**Result:** **379 passed, 85 subtests passed in 5.97 s.**

This confirms that the observed failure is cleared by the two enum additions in this snapshot. It does not modify the user's Library archive or canonical repository. Before adopting the fix, update the authoritative schema, validate every task packet and preserve the change in the INT/RDC repository's normal review/CI path.

### Other INT evidence boundary

The package's Programme I (Foundational Inorganic Intelligence) includes MRTF-RA1 finite dimensionally typed representation search and PTA bounded theory admission. Its own project-state record reports a known negative result: the finite hand-defined grammar fails to recover an out-of-grammar tanh operator, despite a validation-gain heuristic passing. This is important and should be retained as a falsification result, not hidden.

Programme II (Embodied Autonomous Intelligence) includes EWSM-0, CWSR, sensor scheduling, predictive model portfolio and MQG-0. The current reduced-order 2D simulator is not MuJoCo/Isaac, not 3D contact qualification and not physical validation.

The package contains authored Lean/TLA+ material and several formal/simulation workstreams, but Lean/Lake and TLC are not thereby verified. The package records no external lab review or independent replication. Use the precise per-experiment status and do not infer that the entire architecture has been proven by the test count.

## 5. What can be stated externally now

### Safe claims

- ORANTHRA v0.7.0 is a tested Python software reference with 171 passing tests, a schema/notebook validation script, a deterministic dry-run vertical slice and a buildable/importable wheel.
- RDC Frontier v0.2 has a finite rational reference suite with 28 passing tests, an executed deterministic experiment and an independent C++20 numerical cross-check for the stated thermal example.
- INT×RDC v0.7.6 Cycle 5 has a broad executable research package; the fresh unmodified run has one task-schema mismatch, cleared in a disposable copy by adding two missing enum values.
- The work contains meaningful research hypotheses, exact finite models, simulation and software contracts, but its physical and general-intelligence claims remain open.

### Claims not supported

- Physical RDC substrate advantage or fabricated RPE/RCF.
- Trained, reliable general-purpose IIPE or NIRA.
- Human neural decoding performance.
- Product-grade near-eye optical engine or measured FOV/MTF/eyebox/brightness/efficiency.
- General intelligence, scientific superintelligence or Level-5 autonomy.
- Independent replication, institutional endorsement, customer traction or revenue.

## 6. Immediate next actions

1. Apply and review the two enum additions in the canonical INT/RDC task schema; add a regression test for the packet and rerun CI.
2. Freeze one Programme I MRTF experiment and one Programme II EWSM-0 qualification experiment; do not collapse their objectives.
3. For ORANTHRA, audit the v0.7.0 IIPE and runtime code against the current HAA-0.2 repository before implementing another version. Reuse what is valid; record migrations and gaps.
4. Turn the deterministic IIPE vertical slice into a small, safe user-task benchmark with a real baseline and correction/false-activation metrics.
5. Prepare public-safe, technically bounded research briefs. Keep private implementation details and non-public source archives out of first-contact emails.
6. Keep physical optical and RDC device measurements as later gates requiring a precise apparatus, calibration and supervised lab access.
