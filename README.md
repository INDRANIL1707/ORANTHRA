# ORANTHRA Hardware R&D — Product Co-Design v0.6.0

**Release class:** product-level architecture and co-design proposal. Not a production, fabrication, medical, optical-safety or independently validated performance release.

**Scope:** ORANTHRA hardware product stream: spatial-computing eyewear, display/optical engine interfaces, frame and mechanical datums, neural/somatic acquisition, compute, power/thermal, connectivity/time, software/command boundary, digital twin, calibration and datasets. Distinct from the umbrella RDC/ARC/RCPA-MF theoretical-computing programme and from fellowship drafting.

## v0.6 advances

- Product-level co-design model with product profiles, stable interface IDs, preliminary FMEA, cross-system dependencies, mass/power/runtime/latency accounting, parametric CAD/scene artifacts and integration queue.
- Recommended P0 calibrated bench reference mule → P1 host-assisted monocular engineering mule before a standalone binocular target. This is an engineering-risk recommendation, not an approved product requirement.
- Executable assumption-based budget calculations and sensitivity sweeps. P1 provisional latency allocation is 21 ms against a 20 ms scenario budget; two-hour runtime conflicts with the 4 Wh / 6.1 W / 100 g assumed envelope. P2 binocular assumptions also fail to close at 2 hours / 120 g. These are derived scenarios, not measured device predictions.
- Cross-system product requirements seed, interface control, failure analysis, risk register, integration work queue and 4 technical manuscripts.
- Optical candidate review includes 2026 metasurface-waveguide and freeform-engine research results as candidates, not chosen parts or transferable guarantees.
- Python co-design model, schemas, unit tests, four-plane interface contract, toolchain lock, seven agent prompts, OpenSCAD/Blender/OpenUSD source assets and diagrams.
- CPU-only GitHub Actions CI; no external simulator or hardware-in-loop claims.

## Recommended product sequence

Start with P0 on bench power and an external workstation; close the timed sensor → calibrated state → local command validation → measured display output loop. Then migrate only the necessary parts to P1 host-assisted monocular eyewear while keeping a host/neckband and external battery option. Add binocular optics, EEG, eye cameras or on-frame heavy compute only when the chosen task demonstrates their value and power/latency/thermal budgets close.

The frame is also a metrology structure: bridge datum, optical axes/eyebox, camera and IMU extrinsics, optional eye-camera transforms, neural sensor placement, antenna keep-outs, heat paths, cable flex and centre of mass share versioned coordinate systems and calibration lineage.

## Main entry points

- `docs/product/PRODUCT_LEVEL_ARCHITECTURE_v0.6.md`
- `docs/product/PRODUCT_REQUIREMENTS_SEED_v0.6.md`
- `docs/product/PRODUCT_PROFILES_v0.6.json`
- `hardware/docs/24_PRODUCT_INTERFACE_CONTROL_V0.6.md`
- `hardware/docs/25_PRODUCT_FAILURE_ANALYSIS_V0.6.md`
- `hardware/models/product_cocodesign.py`
- `hardware/schemas/product_profiles.v0.6.schema.json`
- `experiments/v0.6/run_product_cocodesign.py` and `run_sensitivity_sweep.py`
- `papers/v0.6/` and `docs/references/`
- `toolchain/toolchain.lock.yaml`, `prompts/v0.6/`, `sim/openscad/`, `sim/blender/`, `sim/usd/`, `sim/visuals/`

## Reproduce

```bash
python -m pip install -r requirements-hardware.txt
python -m pytest -q tests
python scripts/validate_hardware_package.py
python scripts/validate_dataset_manifest.py
python scripts/validate_product_profiles.py
python experiments/v0.4/run_virtual_federation_experiments.py
python experiments/v0.4/neural_stream_budget.py
python experiments/v0.5/run_architecture_experiments.py
python experiments/v0.6/run_product_cocodesign.py
python experiments/v0.6/run_sensitivity_sweep.py
bash scripts/run_hw_reference_experiments.sh
python scripts/build_v06_papers.py
```

Latest local snapshot: **60 Python tests passed**; package/schema/Python/notebook checks pass; dataset audit passes; federation tests 9/9 and reference experiment set 12/12 pass; profile validation has zero schema/semantic errors; sensitivity scripts emit 360 power/runtime/mass rows and 48 link-capacity scenarios. All data/values are synthetic or derived from assumptions unless explicitly labelled otherwise.

## Non-claims

Blender, Isaac Lab/Sim, standalone OpenUSD runtime/parser, FreeCAD/Gmsh, circuit simulators, HDL/formal/synthesis/STA, commercial optical solvers, on-device intelligence inference, physical optical/neural/interconnect/EMC/power/thermal tests, human-subject research and safety certification were not executed. OpenSCAD exported a schematic envelope with a non-manifold warning; it is not manufacturing CAD. The `.usda` and Blender files are source artifacts, not proof of a successful external scene build.

## Lock-in policy

- **L0:** freeze units, coordinate/time semantics, clock epochs and uncertainty, schemas, evidence labels, calibration lineage, command authority and safe-state semantics after owner review.
- **L1:** freeze numerical interface budgets after the first task and correlated virtual-to-bench vertical slice close.
- **L2:** freeze exact optical topology, electronics, PCB, frame geometry, battery, suppliers and manufacturing process only after calibrated, repeated evidence.

A white paper can be released now as a proposal. A methods/calibration paper needs reproducible instrumented data. Performance claims need locked held-out data, strong matched baselines, uncertainty and independent replication. Accepted Git commits and tests are canonical; Notion is a coordination mirror. Do not change `main` directly; use reviewed, stacked branches and PRs.



## v0.6.3 supplement — requirements-to-evidence gate

The shared branch now includes a schema-backed product verification matrix and evidence-aware gate evaluator:

- `hardware/models/verification_gate.py`
- `hardware/schemas/product_verification_matrix.v0.6.3.schema.json`
- `experiments/v0.6/verification_matrix_baseline.v0.6.3.json`
- `experiments/v0.6/run_verification_gate.py`
- `tests/test_verification_gate.py`
- `docs/product/PRODUCT_VERIFICATION_TRACEABILITY_v0.6.3.md`
- `docs/product/WORK_PACKAGES_v0.6.3.csv`
- `papers/v0.6/06_PRODUCT_VERIFICATION_AND_RELEASE_EVIDENCE_GATES.md`

The current baseline deliberately emits `OPEN`: ten candidate requirements are still `PROPOSED`, ten tests are `PLANNED`, and no requirement is closed for review. `READY_FOR_INDEPENDENT_REVIEW` is the maximum gate outcome; production/safety release authorization remains false.

The owner reports the private GitHub Actions included compute allowance is exhausted. Continue pushing architecture and documentation commits; do not wait for hosted CI, and do not claim a remote CI pass. Latest local check results apply to the extracted v0.6.0 archive plus the v0.6.3 supplement, not to the full v0.6.2 shared branch or physical hardware. See `docs/release/SOURCE_SYNC_STATUS_v0.6.md` for the exact parity boundary.


## v0.6.3 verification/evidence supplement — local recheck 23 Dec 2026

The local v0.6.0 archive + v0.6.3 supplement was re-run: **94 Python tests passed**; package/schema/Python/notebook checks, synthetic dataset audit, profile validation, product co-design runner, 360-row power/runtime/mass sweep, 48-case link sizing, verification gate and evidence-importer fixture runner passed. The gate remains OPEN: 10 active proposed requirements, 0 closed, and production/safety release is unauthorized.

This is local-only validation, not GitHub Actions and not a full clone of all shared v0.6.2 branch sources. Per owner direction, hosted Actions compute is deferred while the included allowance is exhausted. No physical hardware, optical, neural/BCI, power/thermal, EMC, FPGA/RTL, safety or human-subject claim is made. The local evidence importer cannot validate the upstream P0 v0.6.2 schema because it is not included in the v0.6.0 archived directory; the shared branch does contain it. Details: `artifacts/v0.6/VALIDATION_REPORT_v0.6.3.md`.


## v0.6.4 artifact-integrity and guarded-acceptance increment
A root-confined local verifier checks literal file bytes, SHA-256, optional size and symlink/traversal safety. A guard-banded decision helper evaluates upper/lower/interval limits over a declared uncertainty interval; overlap is indeterminate. It requires approved requirement, executed PASS test, measured evidence, verified raw artifacts, matching primary-artifact class, metrology provenance and independent review. User studies require governance/consent provenance. Neither helper closes the verification matrix or authorizes release.

Local archive-plus-supplements validation: 127 Python tests passed; package/schema/notebook, dataset/profile, product budget/sensitivity, gate/importer and synthetic integrity/decision fixtures passed. This is not GitHub Actions and not physical hardware validation. Hosted compute is deferred per owner instruction. The local archive does not fully mirror all v0.6.1/v0.6.2 remote sources. See docs/release/SOURCE_SYNC_STATUS_v0.6.md.
