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
