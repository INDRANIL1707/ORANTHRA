# ORANTHRA v0.21.1 — RDC organisation bridge status

Branch: agentic/v0.21.1-rdc-organisation-bridge
Base: current v0.20 integration candidate, after exact-PR-head CI checkout correction.
Status: additive review candidate; remote CI pending. This document is not an acceptance decision.

## Added reference work
- Reference-only mapping between RHWCC's six typed state groups and the explicit RDC whole-machine state roles.
- Strict bridge snapshot validation with clock uncertainty, calibration epoch, constitution digest, organisation epoch and parent-state digest.
- Typed organisation proposals with a schema-compatible parser.
- Supervisor-review-only precheck with resolvability checks for model invocation receipt, predicted joint trace and rollback reference.
- Freshness, constitution, calibration, expiry, admitted configuration, energy, peak-temperature, memory and latency guards.
- CAL-C0–C5 calibration evidence architecture, kept separate from CMD-C0–C3 command-authority assurance.
- Paper P05 and a literature delta on near-eye optical and silent-speech/somatic research.

## Verification boundary
The local authoring environment could not execute the current Python test suite in this session. The new code is not marked locally reproduced. GitHub Actions is the authoritative next test gate. Schemas and code must pass the CI matrix before the branch can advance beyond SUBMITTED.

The structural precheck does not dereference references, prove hardware state, authenticate providers, verify signatures, evaluate a time-indexed thermal trajectory, or grant authority. A successful result is admissible for independent supervisor review only.

## Integration dependencies
1. v0.20 PR #18 must pass corrected full-tree CI and be accepted before this stacked branch is treated as an integration candidate.
2. Hardware v0.5 PR #17 remains a separate draft review; L0 interface semantics can be reviewed, but L1 budgets and L2 component locks remain open.
3. The 22 December RDC thermal/organisation reference is a parent research input, not a Lean proof or physical device result.

## Next acceptance tasks
- Run Python 3.10–3.13 test matrix and resolve failures.
- Validate both JSON schemas against structural test fixtures.
- Add crosswalk/property-based tests for every explicit RHWCC and RDC state role.
- Formalize partial mapping and proposal safety properties in Lean; do not label proof machine-checked until Lake build succeeds.
- Add thermal trajectory and parameter-belief references once the parent RDC schema is stable.
- Compare against a stateless scheduler and exhaustive finite-horizon reference on matched workload/resource boundaries.