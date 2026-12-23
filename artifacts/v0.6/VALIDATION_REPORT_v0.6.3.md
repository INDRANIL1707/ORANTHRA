# Local validation snapshot — ORANTHRA product co-design v0.6.3

**Run date:** 23 December 2026 (Asia/Kolkata). **Evidence scope:** local working directory initialized from the v0.6.0 archive plus the v0.6.3 verification-gate and P0 evidence-importer supplement. This report is not a full checkout of the entire shared v0.6.2/v0.6.3 branch.

## Checks re-run locally

- `python -m pytest -q tests`: **94 passed in 1.24 seconds**.
- `python scripts/validate_hardware_package.py`: PASS (local JSON/schema parsing, Python compilation, notebook structure and package structure).
- `python scripts/validate_dataset_manifest.py`: PASS (six synthetic records; no participant data).
- `python scripts/validate_product_profiles.py`: PASS, zero schema and semantic errors.
- Product co-design runner: PASS for three exploratory profiles and expected conflict checks.
- Sensitivity runner: PASS, 360 power/runtime/mass rows and 48 display link-sizing scenarios; all values derived from assumptions.
- Verification gate runner: input valid; gate remains OPEN, 10 active proposed requirements, zero closed and production/safety release unauthorized.
- Evidence importer fixture runner: PASS as synthetic software-contract validation; test statuses/evidence classes remain preserved and the gate remains OPEN.

## Boundary and caveats

The local P0 evidence-importer run reports that the upstream v0.6.2 P0 manifest schema is not present in this archived source folder, so it performs core-structure checking only. The shared GitHub branch contains the P0 manifest schema and validates against it when run from a complete checkout. The local folder does not fully mirror v0.6.1/v0.6.2 branch sources.

No GitHub Actions pass is claimed. Per owner instruction, the included hosted Actions compute allowance is exhausted; source commits and draft PR updates continue. No physical optical/pupil/MTF/eye-safety, AFE/ADC, camera, connectivity, rail-power, thermal, SI/PI/EMC, FPGA/RTL/formal/synthesis/STA, neural/BCI, user study or product-safety result was produced. Blender, Isaac Lab/Sim, OpenUSD runtime, CAD/optics/analog solver chain were not executed as an integrated design build. The OpenSCAD envelope remains schematic and has a non-manifold warning.

## Live source and reviews

- Shared branch `research/product-level-codesign-v0.6.0`, source head at report creation: `63b0123dad6835af166121342861b72fb1dba3de78fd97375ffb4b9732d64232`.
- [PR #22 — hardware-specific metrology and evidence importer](https://github.com/INDRANIL1707/ORANTHRA/pull/22): open, draft, unmerged, stacked above the v0.5 hardware review branch.
- [PR #21 — broader product co-design](https://github.com/INDRANIL1707/ORANTHRA/pull/21): open, unmerged, currently has a merge conflict with main.
- [Issue #24 — hosted Actions compute/runner tracking](https://github.com/INDRANIL1707/ORANTHRA/issues/24).

The local 135-page combined PDF includes the previous 128-page archive plus papers 06 and 07. Local DOCX/PDF archives are not automatically committed to GitHub.
