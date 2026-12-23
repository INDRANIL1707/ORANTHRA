# ORANTHRA v0.21.2 change log

## Integrated engineering additions

- Reference-only RHWCC↔RDC bridge preserving all six RHWCC coupling-state groups and explicit RDC whole-machine roles.
- Constitution-constrained organisation proposal schema/parser and deterministic supervisor-review precheck.
- Freshness, constitution, calibration, expiry, allowlisted configuration and energy/peak-temperature/memory/latency guards.
- Explicit resolvability requirements for model invocation receipt, predicted joint trace and rollback reference.
- CAL-C0–C5 evidence/calibration architecture separated from CMD-C0–C3 command authority.
- Immutable calibration record and dependency graph with fingerprint, validity, provenance, deterministic hash, and selective invalidation.
- CFR calibration status-change event publisher with deterministic event identity, graph-revision-safe replay and idempotent restart behavior.
- Consumer-specific calibration-use gate with a strict schema codec and per-CAL-level evidence allowlists; no universal level ladder or command authority is inferred.
- Docs 55–60, v0.21 acceptance/work-package register, paper P05 and dated literature update.

## Validation boundary

The reference code/schema/tests are submitted but the current GitHub Actions runner startup is blocked: jobs return `steps: null` or remain queued and logs are unavailable. No new test pass is claimed. No Lean proof, physical calibration, optical or neural measurement, trained model, production trust store, distributed consensus or physical RDC hardware is claimed.
