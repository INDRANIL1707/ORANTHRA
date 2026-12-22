# ORANTHRA v0.21 — consolidated integration status

**Branch:** `agentic/v0.21.0-rdc-organisation-bridge`  
**Current head at status update:** `c8e22dc8d29a1fd59ba8f5da05a87111cc68a221187ea0e0a537bf35f2102607`  
**PR:** #20, open against main.  
**Status:** SUBMITTED / CI INFRASTRUCTURE BLOCKED. Not accepted, not merged and not locally reproduced in this session.

## Included reference work

- RHWCC six-component ↔ explicit RDC whole-machine state bridge; preserves non-equivalent state roles.
- Organisation proposals with schema-compatible parser, freshness/constitution/calibration/expiry/configuration/resource guards, and resolvability checks for model receipt, predicted joint trace and rollback.
- Passing proposals are admitted for supervisor review only; no authorization or execution path.
- CAL-C0–C5 calibration/evidence taxonomy remains separate from CMD-C0–C3 command authority.
- Immutable calibration record and dependency DAG:
  - record/graph canonical hashes;
  - parent graph validation and cycle rejection;
  - current-config fingerprints and explicit invalidation triggers;
  - validity interval and typed evidence class;
  - selective downstream invalidation; missing fingerprints fail closed as UNVERIFIED.
- CFR-compatible calibration status event publisher:
  - durable `calibration.status_changed` events;
  - prior/current status and reasons, record/graph hashes, deterministic event ID;
  - restart replay and idempotent re-publication across graph revisions when immutable record hashes match;
  - event identity and transition predecessor checks.
- Consumer-specific calibration-use gate:
  - explicit target record and required CAL levels;
  - level-specific evidence-class allowlists (C0 traceability cannot be substituted by C3 user-pilot evidence);
  - all ancestors must be valid; missing levels or unapproved evidence reject use;
  - strict JSON mapping codec/schema; accepted use is never command authority.
- Docs 55–59, schemas, tests, v0.21 work-package register, paper P05 and source-led literature update.

## Verification status

The latest exact-head GitHub Actions runs are still infrastructure-blocked. Some jobs terminate with failure but expose `steps: null`, no usable runner identity and no retrievable logs; other matrix jobs remain queued. The test commands therefore have not been reached in a reproducible run. Tracking issue #24.

The local authoring environment did not run the current Python test suite. Do not mark the new calibration graph/journal tests as passed until CI or an independently reproduced environment executes them. Prior v0.19 node/integration checks are historical evidence only and do not validate this increment.

## Explicit non-claims

No Lean proof, physical calibration, verified instrument traceability, actual sensor/clock/thermal revalidation, physical optics/eye-safety test, neural recording, trained NIRA/IIPE model, production provider trust store, distributed consensus, robust thermal MPC or physical RDC device is claimed.

## Next acceptance tasks

1. Restore Actions runner availability; obtain named steps/logs for the exact PR head.
2. Run Python 3.10–3.13 tests, JSON Schema validation, notebook/CLI checks and demo.
3. Add property-based DAG and event-replay/fault-injection tests.
4. Add calibrated continuous environment validity predicates and connect CAL-C2 assessment to SIE transform lookup.
5. Formalize partial RHWCC/RDC mapping and proposal-safety properties in Lean; do not claim proof until a Lake build succeeds.
6. Compare the organisation-proposal method against a simple constitution-aware scheduler and finite-horizon oracle on identical workloads/resources.
7. Add time-indexed thermal trajectory and uncertainty references only after RDC schema ownership stabilizes.
