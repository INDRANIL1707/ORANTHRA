# Agent handoff — cloud notebook verification for ORANTHRA SDK

## Goal
Run the full Python SDK, real OpenUSD integration, packaging and synthetic evaluation in a managed notebook environment. This agent does not need Docker; native C++ SLAM belongs to CLOUD_NATIVE_SLAM_AGENT_v0.24.md.

## Repository
- Repository: https://github.com/INDRANIL1707/ORANTHRA
- Branch: agentic/v0.24.0-reproducible-spatial-validation
- Notebook: notebooks/ORANTHRA_SDK_OpenUSD_Validation_v0.24.ipynb
- Commands: scripts/spatial_validation/run_sdk_validation.sh
- Strict live pxr test: scripts/spatial_validation/verify_openusd.py
- Dataset/toolchain tests: tests/test_spatial_validation_scripts.py

## Environment
- Python 3.10+ (choose Python 3.11 or 3.12 if compatible with current usd-core wheel).
- Internet access for installing wheel dependencies and downloading the public ORANTHRA branch archive.
- No credentials should be pasted into notebook cells.
- Install from the repository's optional extra group rather than installing pxr manually without recording the resolved usd-core version.

## Required steps
1. Download the exact branch archive and record its SHA-256; do not silently use main or another branch.
2. Run preflight and save Python/platform/CPU/RAM/disk, module versions and pxr presence.
3. Install SDK extra groups test and openusd.
4. Run compileall and the full repository test suite.
5. Run the strict live OpenUSD verifier. It must report PASS with pxr module/version, fixture hash, node count, stage axis, metersPerUnit, world transform and metre-converted translation. An import failure or skipped pytest is not pass.
6. Run the deterministic SE3/Sim3 synthetic evaluator and validate the output schema.
7. Build a wheel, install it into an isolated virtual environment, test public imports, all packaged schemas and relevant tests. Save wheel hash and installed-wheel report.
8. Produce a summary JSON with every command, exit code, logs, environment and remaining blockers.

## Integrity checks
- Keep the synthetic experiment marked synthetic; do not call its near-zero ATE/RPE a SLAM benchmark.
- Keep native SLAM and KITTI sequence execution NOT RUN in this notebook.
- If the current OpenUSD API differs from the adapter assumptions, add a regression test and fix the adapter on the branch. Do not mock the live integration.
- Do not weaken schema, matrix, units, quaternion or covariance assertions just to get green results.

## Output
Upload a ZIP of logs, preflight, live OpenUSD JSON, synthetic output, test summaries, wheel and isolated-wheel validation. Report exact branch/commit, usd-core/Python versions and artifact hashes. Update the PR and Notion handoff, no merge.
