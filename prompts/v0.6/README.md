# ORANTHRA v0.6 Product Co-Design Agent Workflow

These prompts define bounded assignments for parallel work. They are not proof that agents have executed; the authoring agent cannot accept its own result.

## Required session envelope

Every agent receives the same immutable baseline commit, product profile, interface contract, relevant sources and evidence labels. Work in an isolated branch/worktree or submit a patch; do not overwrite accepted artifacts.

Required output:
1. Delta summary and exact research/engineering question.
2. Baseline commit, changed files, commands, environment/tool versions, source/data/output hashes.
3. Claim/source/experiment/risk/ADR identifiers, evidence class and verification status.
4. Raw outputs, negative runs, tests, uncertainty and reproduction steps.
5. Explicit non-completed work, assumptions, conflicts and owner decisions.
6. One recommended next action and a falsifier/kill criterion.

## Role map

- 00 product system architect: cross-system partition, interfaces, requirements and lock decisions.
- 01 opto-mechanical co-design: optical/frame datum chain, eye-box and calibrated measurements.
- 02 neural/BCI data engineering: acquisition electronics, signal quality, provenance and grouped evaluation.
- 03 connectivity/power/firmware: link, clocks, rail budgets, resets, interlocks and fault tests.
- 04 digital twin/CAD/toolchain: OpenUSD/Blender/Isaac task, geometry and simulation fidelity manifest.
- 05 independent red-team: challenge assumptions, try to falsify closure and catch evidence inflation.
- 06 release/paperwork: source synchronization, provenance, manuscript build, CI and release manifest.

Shared frame datums, calibration lineage, power and latency are system interfaces; specialist agents must not silently redefine them.