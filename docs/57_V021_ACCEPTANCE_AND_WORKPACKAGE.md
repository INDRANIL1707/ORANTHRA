# v0.21.1 acceptance and work-package register

## WP-OR-021 — RHWCC/RDC state bridge

Research question: can the ORANTHRA reciprocal coupling representation reference an RDC whole-machine state without conflating process state, semantic topology, physical embedding, constitutive device parameters, parameter belief, organisation, constitution, resource/fault state and authority?

Owner role: ORANTHRA integration lead. Independent verifier: formal/conformance reviewer.
Baseline: current v0.20 integration candidate.
Scope: reference-only envelope, explicit crosswalk, schema parser and fail-closed structural checks.
Non-goals: payload transport, distributed consensus, cryptographic authentication, physical write access, thermal MPC or a claim that RHWCC and RDC have equivalent state spaces.

Acceptance:
1. Every six-part RHWCC component reference is present and typed.
2. Every explicit RDC role is retained; missing role fails closed.
3. Persistent device parameters remain distinct from belief about them.
4. Semantic topology remains distinct from fabricated physical adjacency.
5. Constitution remains distinct from current organisation and user permission.
6. Event-time uncertainty and clock/calibration epochs survive the envelope.
7. Raw modality buffers are out-of-line and unknown inline payloads are rejected.
8. Snapshot hashes and constitution digest are structurally checked; actual trust/attestation is external.

Falsifier: if the bridge requires flattening essential RDC roles into a generic opaque embedding, or if its validation overhead offers no benefit over a simpler versioned provider envelope, retain the simpler model and reject the additional bridge.

## WP-OR-022 — organisation proposal guard

Research question: can model-originated changes to process organisation be represented as auditable proposals while preserving constitution and independent authority?

Scope: model receipt, organisation epoch, constitution digest, target scope, configuration, benefit/uncertainty, joint trace, resource estimate, calibration epoch, rollback reference and expiry.

Acceptance:
- stale organisation epoch, mismatched constitution or calibration epoch, expired proposal, unresolved model receipt, unresolved joint trace, unresolved rollback, inadmissible configuration, or any resource-envelope violation is rejected;
- a passing proposal is admitted for supervisor review only;
- no proposal schema contains an authorization or execution command;
- advancing organisation epoch invalidates prior proposals;
- reference-only checks do not claim that a physical state has been authenticated.

Falsifier: if a simpler deterministic scheduler with equivalent constitution checking yields the same task/resource/recovery outcome without proposal overhead, use that scheduler.

## WP-OR-023 — calibration and command-authority separation

Research question: can one calibration evidence vocabulary be used across AIE, NIRA, SIN/GIE, OIS/SIE, ODE and connectivity without conflating evidence quality with permission to act?

Use CAL-C0 instrument traceability, CAL-C1 physical channel transfer, CAL-C2 time/geometry, CAL-C3 model uncertainty, CAL-C4 bounded user/task adaptation, CAL-C5 environmental revalidation. Keep CMD-C0–CMD-C3 in a separate namespace and do not invent definitions without the dedicated source contract.

Acceptance: schema records include lineage, units, instrument/config/device identity, validity, covariance/uncertainty, evidence class and invalidation triggers. A higher calibration level cannot repair a missing lower-level traceability chain.

## WP-OR-024 — thermal/organisation coupling

The current proposal guard checks scalar energy and peak-temperature estimates; it is not robust belief-space planning. Extend only after the RDC parent formalizes state-dependent process availability and persistent parameter uncertainty. The next proposal must be time-indexed over predicted thermal trajectory and covariance/credible bound, with reconfiguration/setup energy and cooling/idle intervals. Compare a bounded exhaustive oracle, Bellman solver and belief-space MPC under identical conditions.

## CI and evidence

The current v0.20 integration full-tree workflow initially failed during checkout because it attempted to fetch a missing synthetic PR merge ref. This is a CI-infrastructure failure before compile/tests, not a code/test failure. The workflow was changed to pin the PR head SHA. Re-run results must be recorded before marking v0.20 integrated. v0.21 test status remains pending until its own workflow completes.

No Lean verification, physical thermal measurement, optical bench measurement, neural recording or trained model result is claimed by this package.

## WP-OR-025 — calibration dependency graph and durable transition journal

**Research question:** can physical calibration records be versioned immutably, invalidated only where their actual dependency graph requires, and made auditable across process restart?

**Scope:** immutable CAL-C0–C5 records; current device/configuration fingerprints; parent dependencies; explicit invalidation triggers; validity intervals; evidence class; source hashes/units; deterministic DAG validation and canonical hash; CFR status transition events.

**Acceptance:**
1. Duplicate IDs, missing parents and dependency cycles are rejected.
2. A record is VALID only when its time interval is active, all required current fingerprints are present and match, no invalidation trigger is active, and all parents are VALID.
3. Missing fingerprints fail closed as UNVERIFIED.
4. A change invalidates only the directly affected records and their declared descendants.
5. Calibration events are appended to CFR with deterministic event ID, record/graph hashes, prior/current status, reasons and observed time.
6. Replay reconstructs latest state and repeated publishing does not duplicate transitions.
7. Event or journal hash corruption is detected.
8. Calibration status is never interpreted as command authorization.

**Falsifiers:** if explicit dependency invalidation adds no benefit over simpler configuration-version matching, or if event persistence cannot be made restart-idempotent without unacceptable latency/complexity, retain the simpler mechanism. A structurally valid record is not instrument traceability or physical-state attestation.

**Current verification:** submitted reference code/tests; Actions runner startup remains blocked, so no new test execution is claimed.

**Next:** property-based DAG/event tests, continuous environmental-domain predicates and SIE/CFR consumer integration.


## WP-OR-026 — consumer-specific calibration lineage and evidence policy

**Research question:** can each engine declare exactly which calibration lineage and evidence classes are admissible for a specific use, preventing one subsystem's calibration from being used as an unsafe proxy for another?

**Scope:** consumer identifier, target record, required CAL-C0–C5 levels, level-specific evidence allowlists, full explicit ancestry and status assessment. The policy is a typed schema object, not a command permission.

**Acceptance:**
1. The target record exists and is VALID.
2. Every ancestor in the explicit dependency lineage is VALID.
3. Every required calibration level appears in the lineage.
4. Every ancestor's evidence class is allowed for that ancestor's CAL level.
5. A missing evidence policy for a level is rejected; evidence for one level cannot stand in for another.
6. A model/user-pilot C3 result cannot replace C0 instrument traceability or C1 physical channel transfer.
7. The mapping codec rejects unknown fields/levels; no authorization or execution fields are present.
8. The decision returns exact lineage IDs and rejection reasons; `authorizes_execution` is always false.

**Policy seeds (not approved production requirements):** SIE overlay C0+C1+C2; IIPE/NIRA probability output C0+C1+C3 and C2 where cross-modal registration is required; AIE feature chain C0+C1 and C2 when cross-device synchronized; GIE/SIN C0+C1+C2 and C3 when probabilistic gesture state is used; ODE C0+C1+C2 plus C3 for learned perceptual calibration; connectivity/KSOI C0+C1+C2 and C3 for resource/latency estimators. C4/C5 are added only where the task and environmental qualification require them.

**Falsifier:** if consumer-specific requirements do not reduce invalid calibration use or improve failure diagnosis compared with a single strict profile, remove the extra policy complexity.

**Verification:** code, schema and regression tests submitted; no CI or local reproduction yet because the current GitHub Actions runner startup remains blocked.
