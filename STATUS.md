# ORANTHRA Hardware R&D status — v0.6.0

Status: product-level architecture proposal and local reproducibility checkpoint. No product-level lock is approved.

## Recommended progression
P0 bench reference mule → P1 host-assisted monocular engineering mule → P2 binocular spatial-compute only after L1/L2 budgets close. Keep deterministic local control and source-enable safety independent of model/host. Keep heavy inference and possibly battery external until measured power/thermal/mass/latency support on-frame placement.

## Main scenario findings
All values below are analyst-selected assumptions and derived arithmetic, not requirements or physical measurements.
- P1 rails assume 6.1 W, 4 Wh battery, 80% usable energy, 88% DC/DC and 220 Wh/kg. Estimated runtime ≈27.7 min; two-hour energy ≈17.33 Wh; modelled full mass ≈161.8 g vs scenario 100 g. Provisional latency sum 21 ms vs 20 ms.
- P2 rails assume 10.35 W and 8 Wh battery. Estimated runtime ≈32.6 min; two-hour energy ≈29.4 Wh; modelled mass ≈234.7 g vs scenario 120 g.
- Pixel/camera/neural rates are per-interface calculations. Capacity estimates omit unmodelled blanking, compression, FEC, transactions and endpoint limits.

## Architecture contracts
Frame datums and transforms retain calibration IDs and invalidation rules; four logical planes are payload, command/control, time/event and power/reset/safety; acquisition, quality, inference, interaction policy and command authority stay separate; data records carry source/config/firmware/scene/model hashes, capture clock/epoch, uncertainty and grouped split keys. Evidence classes are not interchangeable.

## Local verification
60 Python tests passed. Package/schema/Python/notebook checks, dataset audit, product profile validation, product co-design calculations and sensitivity runs passed. Federation contracts 9/9; reference tests 12/12; power/runtime/mass sweep 360 rows and link sizing 48 scenarios. These are local software and derived-scenario results, not independent replication.

## Not run / not measured
No physical eyewear, optical bench, neural/BCI bench, SI/PI/EMC, rail/thermal, user study, trained intelligence model, FPGA/RTL/formal or ASIC/PCB results. Blender, Isaac Lab/Sim, OpenUSD runtime, FreeCAD/Gmsh, analog simulators and optical ray/wave solvers were unavailable or not run. OpenSCAD mesh warning persists; schematic is not for fabrication.

## GitHub
The v0.5 review remains a draft PR. The v0.6 product branch is stacked above the v0.5 branch and must remain a draft PR until source/test reproduction and independent review. The local ZIP/PDF/DOCX files must not be called uploaded until each relevant artifact is committed.


## v0.6.1 method supplement

Added a metrology-spine and thermal-registration methodology. It formalizes transform/covariance composition, time-to-space error, thermal-to-geometry calibration invalidation and staged P0/P1/P2 evidence gates. Four new work packages (WP-0613–WP-0616) cover calibration dependencies, thermal drift, capture-to-photon instrumentation and conventional-vs-somatic task comparison. This is a method proposal; no new physical measurements are claimed.


## v0.6.3 requirements-to-evidence gate

A traceability evaluator now links proposed/approved/deferred/retired requirements to acceptance-test IDs, allowed evidence classes, source/configuration hashes, raw result hashes, calibration/instrument/uncertainty provenance and independent-review references. Its baseline is correctly OPEN: ten proposed requirement groups and ten planned test procedures; no physical test is claimed.

The current local directory passed **79 tests** on Python 3.13.5 for the v0.6.0 archived source plus the v0.6.3 supplement. Package/schema/notebook structure, historical dataset/profile validators, product scenario runner, 360-row power/runtime/mass sweep, 48-case link sizing sweep, and verification-gate baseline runner passed locally. These are local software/contract and derived-scenario checks, not GitHub Actions, not full v0.6.2 branch reproduction, and not physical product validation.

GitHub Actions compute checks are deferred per the owner’s report that the included allowance is exhausted. Continue code/document pushes and PR updates without claiming a CI pass.


## v0.6.3 local validation snapshot (23 Dec 2026)

The archived v0.6.0 local workspace plus v0.6.3 gate/importer supplement passed **94 Python tests**; local package/schema/Python/notebook, dataset-manifest, product-profile, product-co-design, 360-row power/runtime/mass sensitivity, 48-case link sizing, verification-gate and importer-fixture checks passed. This is not a GitHub Actions pass. The evidence gate stays OPEN with ten proposed requirements and zero closed. The local P0 importer reports its missing upstream v0.6.2 manifest schema and performs core-structure-only checking; the full shared GitHub branch contains the schema. No physical hardware or product safety validation is claimed.


## v0.6.4 — artifact integrity and guarded acceptance
Local validation: 127 tests passed; schema/package/notebook, synthetic dataset, profile, budget/sensitivity, verification-gate, P0 importer and v0.6.4 integrity/decision runners passed. Synthetic file result is ALL_VERIFIED; decision remains OPEN_UNAPPROVED_REQUIREMENT, matrix closure NONE and release false. These are local software checks only, not hosted CI or physical hardware. No physical optical/neural/power/thermal/EMC/FPGA/safety/human result is claimed.
