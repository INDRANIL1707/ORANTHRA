# Local validation snapshot — ORANTHRA Hardware R&D v0.6.4

Run date: 23 December 2026 (Asia/Kolkata). Scope is the v0.6.0 archived source plus v0.6.3/v0.6.4 supplements, not a clean clone of all shared source.

- Full local tests: 127 passed in 1.77 seconds.
- Package/schema/Python/notebook validation: PASS.
- Synthetic dataset manifest validation: PASS (six synthetic records).
- Product profile schema/semantic validation: PASS, zero errors.
- Product co-design scenario runner: PASS (three profiles; intended budget conflicts detected).
- Sensitivity sweeps: PASS (360 power/runtime/mass rows; 48 display link sizing cases).
- Verification-gate runner: PASS as software evaluator; gate OPEN, ten proposed requirements, zero closed.
- P0 evidence importer fixture: PASS as synthetic contract; gate OPEN. Local archived tree lacks upstream v0.6.2 P0 manifest schema; core-structure-only check is stated.
- v0.6.4 artifact-integrity runner: PASS as synthetic fixture; artifact ALL_VERIFIED and decision OPEN_UNAPPROVED_REQUIREMENT; matrix closure NONE; release false.
- Toolchain YAML parse: PASS; paper 08 DOCX/PDF QA: three pages, no visible clipping/overlap.
- Scenario estimates are derived from assumptions, not measured or approved product requirements.
- No GitHub Actions result is claimed. Owner reports included hosted compute allowance exhausted, so hosted checks are deferred. No physical optics/eyebox/MTF/eye-safety, camera, neural/BCI, AFE/ADC, power/thermal, SI/PI/EMC, firmware/FPGA/RTL/formal/synthesis/STA, user study or safety result is claimed. Blender, Isaac Lab/Sim, OpenUSD runtime and optical/analog solvers were not run as a correlated design build.
- Local archive does not contain every v0.6.1/v0.6.2 remote source. PR #22 open/draft/unmerged. PR #21 open/unmerged and conflicts with main.
