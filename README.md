# ORANTHRA

ORANTHRA is the current umbrella for the project’s spatial HCI, sensor fusion, multimodal command routing, local intelligence runtime and device integration work.

The goal is not to wrap existing apps with a chat layer. The goal is to build a structured interaction stack where voice, gaze, gesture, BCI, optical context and conventional input can converge into a single policy-aware command path.

## Current focus

- OS-layer design for multi-bus sensorial input.
- Intent synthesis from separate evidence streams.
- Policy and authority checks before execution.
- Execution receipts and replayable audit trails.
- SDK-shaped reference modules and tests.
- Professional repository structure with explicit docs and validation.

## Architecture at a glance

The current software architecture is organized into the following layers:

- **Device / adapter layer** — raw capture from sensors, UI surfaces and system events.
- **Normalization layer** — typed observations with provenance, timing and confidence.
- **Fusion layer** — separate buses per modality, merged only for explicit reasoning.
- **Intent layer** — compile a candidate command from the strongest evidence.
- **Authority layer** — approve, require confirmation, or reject.
- **Execution layer** — route the approved action to the right executor.
- **Audit layer** — persist receipts, evidence and outcomes.

The OS-layer reference implementation lives in `src/oranthra/oslayer.py`.

## Repository map

- `src/oranthra/` — runtime modules and reference implementations.
- `tests/` — executable validation for the contracts.
- `docs/` — architecture notes, research summaries and acceptance criteria.
- `notebooks/` — smoke checks and exploratory work.
- `datasets/` — synthetic or curated fixtures with provenance notes.
- `optics/` — optical manifests and trade-study inputs.
- `sync/` — integration and release manifests.

## Working documents

- `docs/45_ORANTHRA_OS_LAYER_AND_SDK_ARCHITECTURE.md` — OS-layer and SDK boundary.
- `docs/44_COMBINED_NODE_INTEGRATION.md` — combined node integration baseline.
- `docs/43_RDC_INT_CONFORMANCE.md` — RDC/INT conformance reference.
- `docs/42_CFR_KSOI_FEDERATION_REFERENCE.md` — continuity and federation reference.

## Status

This branch is a review candidate. It is intended to keep the OS layer concrete and testable while the broader hardware and research workstreams remain separate and explicitly documented.

## Next implementation step

Extend the OS-layer reference model with:
- one additional cross-modal fusion rule;
- one device-capability gate;
- one receipt/audit path for blocked commands;
- and a small notebook or smoke test demonstrating the path end to end.
