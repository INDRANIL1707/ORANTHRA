# ORANTHRA OS v0.26 — First Vertical Slice and Acceptance Plan

**Work package:** ORA-INT-026  
**Status:** proposed; owner review and endpoint selection still required.  
**Purpose:** prove one bounded human–world–compute task through the new OS and connectivity contracts.

## 1. Vertical slice

Candidate task: a user asks to continue a named workspace/document in a spatial work area on a second endpoint.

1. Voice or conventional input produces an AIE/CIE observation with source time, clock map and provenance.
2. OIS/SIE provides a target/frame hypothesis with calibration, covariance and validity.
3. Sensorium validates the independent event streams; it does not merge quality and semantic confidence.
4. IIPE proposes the interpreted instruction and alternatives, linked to source evidence.
5. KEI creates a finite kernel/task graph against a named Task Capsule and reality-state snapshot.
6. KSOI/ComputePlacementBroker proposes a local or nearby execution node using the workload contract and measured route/resource profile.
7. Interaction Compiler produces a semantic presentation plan; ODE admission checks optical state and independent interlock before world-locked presentation.
8. CFR evaluates any required action/commitment and issues a request-bound permit if policy requires it.
9. The provider adapter acknowledges execution; an independent state/scene observer verifies the presentation or task handoff.
10. CFR/Task Capsule records the receipt, verified outcome, current endpoint and recovery state.

The first software test may use deterministic playback and virtual providers. It must not be described as a real optical or BCI result.

## 2. Test stages

| Stage | Evidence class | Scope |
|---|---|---|
| S0 — Contract conformance | schema/logic tests | exact versions, type compatibility, malformed/stale rejection |
| S1 — Local runtime | local process tests | Sensorium → intent → placement proposal → command/receipt state |
| S2 — Two-endpoint replay | replay/simulation | endpoint handoff, clock reset, link loss, replay and recovery |
| S3 — Physical P0 | measured bench | one calibrated camera/IMU/spatial fixture and an artificial-eye optical target; no human near-eye exposure required |
| S4 — Human interaction pilot | measured user study | only after approved consent, device safety and data protocol |
| S5 — Model training | trained model + held-out test | participant/session split, calibration, false-activation and deployment evidence |

No stage automatically passes because a previous stage passed.

## 3. Mandatory interface tests

- D1: OCSF acquisition quality and OS semantic confidence remain separate fields and separate schema paths.
- D2: source clock, epoch, mapping ID, mapped event time, uncertainty and arrival time survive every adapter.
- D3: coordinate frame, units, transform, covariance and calibration references survive cross-provider transfer.
- D4: ODE semantic presentation request and optical-state report are separate; a failed admission never enables source output.
- D5: device/provider identity, data scope, replay/expiry, privacy, locality and authority are explicit.
- Control path: cancellation and critical receipts remain admitted under bulk data saturation; fairness bound is explicit.
- Compute: no local-only fallback to remote; no remote biometric processing without a permission reference; stale profiles/links are rejected.
- State: conflicting evidence is preserved; no last-writer-wins overwrite of intent, calibration, authority or outcome.
- Outcome: lost acknowledgement after possible effect remains UNKNOWN until reconciliation evidence arrives.

## 4. Quantitative measures to lock before physical testing

Define task-specific acceptance limits only after choosing the fixture, target and metrology reference:
- event-time offset, drift and uncertainty by source;
- spatial registration error with propagated uncertainty;
- pose age and calibration validity;
- end-to-end p50/p95/p99 input-to-intent and request-to-present latency;
- route throughput, energy per payload and loss/reorder rate;
- false activation/hour and correction burden;
- model coverage, risk, calibration and participant/session generalization;
- energy per accepted task, thermal rise and recovery time.

Do not invent universal values for all endpoint pairs or tasks. Report instrument uncertainty and task operating domain.

## 5. Recovery and adversarial cases

Required scenarios include clock reset, stale clock map, calibration invalidation, source dropout, conflicting modalities, target identity ambiguity, provider restart, duplicate event, payload digest mismatch, expired capability, route loss, remote consent revocation, queue saturation, cancellation storm, power/thermal throttling, model version mismatch, lost provider receipt and task handoff during an unresolved operation.

Each scenario must specify precondition, injected fault, expected state transition, user-visible outcome, recovery path, raw trace and test artifact hash.

## 6. Exit criteria

The next OS milestone can be called integrated only when:
- all five interface closures have executable contract vectors;
- source and event-time provenance survives an end-to-end replay;
- a two-endpoint task moves without losing task/intent identity;
- placement is explainable and respects privacy, latency and resource constraints;
- command authority cannot be bypassed by a model or provider adapter;
- the presentation system fails closed on invalid optical state;
- external side effects are reconciled, not guessed;
- tests are reproduced on a pinned environment and exact commit;
- an independent reviewer challenges the evidence and records unresolved defects.

A green unit-test suite is necessary but not sufficient for physical, security or human-use acceptance.
