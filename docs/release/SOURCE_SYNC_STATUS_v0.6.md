# v0.6 source synchronization status

This stacked branch is a source-controlled review increment, not a mirror of every file in the local distribution ZIP.

## Present in this branch
- Product scenario profiles and JSON schema.
- Deterministic budget calculator, unit tests, product budget runner and sensitivity sweep.
- Product requirements seed, interface control, preliminary failure analysis, risk register and integration work queue.
- Product architecture and optical frontier review companions.
- Toolchain/repository index and version/status matrix.
- Prompt handoff index, profile validator and CPU-only CI workflow.

## Local release items not yet committed here
- Full-length v0.6 manuscript versions and their DOCX/PDF exports; the branch has review-companion manuscripts rather than all local render artifacts.
- Full v0.5 and earlier historical source tree, notebook copies and all generated CSV/JSON outputs.
- Rendered PNG/SVG diagrams, OpenSCAD/STL envelope, OpenUSD stage, Blender scene build, final PDF volume and all checksum manifests.
- Full previous federation/calibration models and all 60-test historical suite. This branch currently CI-tests the product-level subset only; it does not claim that the 60-test local package is fully reproducible from this source branch yet.

## Required sync closure before declaring repository parity
1. Import exact prior hardware code/docs needed by any tests or manifests.
2. Add remaining product ICD and source manifests without replacing unrelated agents' changes.
3. Add visual/CAD/scene sources and generated-output manifest; keep the STL warning visible.
4. Decide which PDF/DOCX assets belong in Git LFS or release assets rather than ordinary Git blobs.
5. Clean-clone the branch, install dependencies, run the included CI path, compare artifact hashes and update the release manifest.
6. Preserve main and the v0.5 draft branch until owner/independent review; never report this stack as merged unless GitHub confirms it.



## v0.6.3 supplement now present on the shared branch

- Added `hardware/models/verification_gate.py`, `hardware/schemas/product_verification_matrix.v0.6.3.schema.json`, baseline matrix JSON, gate runner and focused regression tests.
- Added the product verification traceability document, v0.6.3 work-package CSV, changelog, and methods paper `papers/v0.6/06_PRODUCT_VERIFICATION_AND_RELEASE_EVIDENCE_GATES.md`.
- The baseline intentionally stays OPEN: ten proposed requirement groups, ten planned tests, zero closed for review, and no safety/production release authorization.
- The local v0.6.3 distribution remains an archived v0.6.0 source tree plus the v0.6.3 supplement. It does not yet mirror every v0.6.2 remote source/older historical dependency/generated artifact. The GitHub shared branch is the canonical review source.
- GitHub Actions hosted compute is deferred per owner direction because the included compute allowance is exhausted. This is not a product-code diagnosis or a claim that remote tests passed. Local validation and GitHub compute status remain separate.


## v0.6.3 P0 evidence importer now synced

- Added `hardware/models/verification_evidence_importer.py`, `tests/test_verification_evidence_importer.py`, synthetic fixture and `run_evidence_importer.py`.
- Added `docs/product/EVIDENCE_IMPORTER_P0_TRACE_AND_RATE_SCREEN_v0.6.3.md` and `papers/v0.6/07_P0_TRACE_AND_RESOURCE_EVIDENCE_IMPORT.md`.
- CI workflow now includes importer tests and fixture runner. Hosted Actions compute allowance is exhausted per owner direction; this push makes no CI-pass claim.
- Importer is provenance-only and preserves test status/evidence class; instrument attribution requires explicit procedure-level mapping. The fixture is not measurement data.


## Latest local validation snapshot (23 Dec 2026)

A local run against the v0.6.0 archived source plus the v0.6.3 supplement reports 94 passing Python tests and successful profile, package/schema/notebook, dataset, product scenario/sensitivity, verification-gate and synthetic importer-fixture checks. This does not prove the whole remote branch is locally reproducible and does not constitute a GitHub Actions result. Local importer caveat: upstream P0 v0.6.2 schema is absent in the archived local directory; the shared branch contains it. The 135-page combined local PDF contains the prior 128-page volume plus manuscripts 06/07 and is not binary parity for the shared branch.


## v0.6.4 artifact integrity and guarded acceptance
- Added content-addressed local artifact verifier, evidence-class-aware decision helper, two schemas, focused regression tests, synthetic manifest/template and runner.
- Added method note and paper 08 source. DOCX/PDF are local release outputs unless explicitly uploaded as binaries.
- Local archived v0.6.0 source plus v0.6.3/v0.6.4 supplements: 127 tests passed; synthetic file hash verifies while acceptance stays OPEN.
- No GitHub Actions pass is claimed; hosted compute is deferred per owner direction. No physical performance/safety result is claimed. Local tree is not full parity with all v0.6.2 remote sources.
