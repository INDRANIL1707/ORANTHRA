# ORANTHRA Product Co-Design v0.6.3 — Verification Traceability Increment

**Status:** architecture/verification workflow increment. Not a product acceptance or physical validation release.

## Added

- JSON Schema for product requirement → acceptance test → evidence linking.
- Evidence-aware Python gate evaluator and test matrix runner.
- Baseline with ten proposed requirements and ten planned test procedures across product data, timing, optics, power/thermal, source-disable, resource admission, command reconciliation, mechanical metrology and AFE/ADC.
- Requirement-to-evidence policy that distinguishes approved/proposed/deferred/retired requirements; planned/not-run/pass/fail/inconclusive tests; evidence allowlists; hash provenance; and class-specific metrology, governance and independent-review references.
- Regression tests for failure blocking, unapproved requirements, planned tests, disallowed evidence classes, missing calibration/uncertainty, bad hashes, missing IDs, unmapped tests and unqualified design-only records.
- Work packages WP-0630–WP-0636.

## Expected baseline behavior

`python experiments/v0.6/run_verification_gate.py` should succeed as a document/schema/evaluator check while emitting overall gate status `OPEN`, zero closed requirements and `production_or_safety_release_authorized: false`. A successful command is not a claim of product readiness.

## Not claimed

No requirement has been owner-approved by this increment. No P0 physical measurement, optical/thermal/BCI/EMC test, FPGA run, safety validation or human-subject study is included. The GitHub-hosted Actions compute allowance is exhausted per the project owner; Git pushes and PR updates continue, but hosted compute checks are deferred. Local Python/schema checks are reported separately.


## P0 evidence importer follow-on

- Added a provenance-only importer for linking the v0.6.2 P0 manifest and resource-rate report to acceptance-test IDs.
- Added explicit procedure-to-instrument mapping; the run-level instrument register is not assigned to every measurand by default.
- The adapter preserves `test_status` and `evidence_class`, reports incomplete metadata and never authorizes production/safety release.
- Added synthetic fixture, runner, regression tests and methods-paper draft.
- Hosted Actions compute checks remain deferred per owner direction; no remote CI result is claimed.


## v0.6.4 — artifact integrity and guarded acceptance
- Added local content-addressed artifact verifier for literal SHA-256, size, missing/altered files and root/path/symlink confinement.
- Added uncertainty-aware upper/lower/interval decision rules. Uncertainty overlap remains indeterminate.
- Requires approved requirement/owner, PASS test, measured evidence, verified raw files, matching primary-artifact class, instrument/calibration/uncertainty/method/rule references and a separate reviewer; user study evidence also needs governance provenance.
- Added synthetic fixture, two JSON schemas, regression tests and runner. Synthetic file bytes verify while acceptance remains OPEN_UNAPPROVED_REQUIREMENT.
- No artifact is promoted to measurement, no verification matrix is closed, and no product/safety release is authorized. Hosted Actions compute remains deferred per owner instruction.
