# Product Verification and Release Evidence Gates for ORANTHRA Spatial Eyewear

**Version:** v0.6.3 · **Status:** method proposal and open traceability baseline. No product-level requirement, physical test, or release has been approved by this manuscript.

## Abstract

ORANTHRA's hardware product design spans near-eye optics, frame metrology, cameras and inertial sensing, optional somatic/neural acquisition, real-time compute, power/thermal, connectivity and deterministic action authority. v0.6.2 introduced a P0 metrology and run-trace plan, a typed workload/resource contract, and a sustained-rate admission reference model. This paper closes a different system-engineering gap: turning those artifacts into a claim-controlled requirements-to-test-to-evidence graph. The proposed evaluator rejects unapproved requirements, planned tests represented as results, unaccepted evidence classes, missing configuration/data hashes and incomplete calibration/instrument/uncertainty references. Its strongest outcome is only `READY_FOR_INDEPENDENT_REVIEW`; the code never declares a product safe or production-ready. The current matrix intentionally remains open with ten proposed requirements and ten planned tests.

## 1. The assurance problem is cross-domain

A product-level result cannot be inferred by adding successful subsystem demonstrations. Optical output may be well characterized at the centre pupil while being unstable at the field edge; camera and IMU each operate correctly but their clocks drift; the scheduler's rate screen admits average load while queues or a GPU stall violate freshness; a frame reassembly invalidates the optical transform; a command side effect occurs despite a lost final acknowledgement; an EEG/sEMG model appears accurate because train/test windows share a session; or a power estimate ignores the image duty and thermal corner. Each is a seam between otherwise plausible subsystem results.

The assurance object is therefore a linked trace: requirement `R_i` → acceptance test `T_j` → evidence `E_k` → claim `C_l`. Here `R` is an owner-approved requirement, `T` is a bounded acceptance test, `E` is immutable evidence with provenance and measurement uncertainty where applicable, and `C` is the claim that a reviewer is being asked to accept. One test can support multiple requirements, but the links must be explicit. A result is valid only inside the declared profile/configuration/operating domain.

## 2. Keep three independent closure dimensions

1. **Requirement closure:** the target is approved, owned and testable; its threshold, domain and failure behavior are explicit.
2. **Test/evidence closure:** the linked test was executed, not just planned, with a result state, exact source/configuration, raw artifact hashes and evidence class.
3. **Domain adequacy:** the chosen evidence class and measurement method are appropriate for the particular claim; measured data has instrument/calibration/uncertainty lineage; user data has governance; independent replication has a separate record.

A JSON Schema checks structural conformance. The Python evaluator checks traceability and evidence metadata semantics. Neither checks that a photometer is properly calibrated, that a recorded file is genuine, that an optical source is safe, or that a numerical claim follows from the raw data. A separate reviewer must resolve artifacts, audit instrument suitability and recalculate the result.

## 3. Evidence classes are claim-specific, not a universal ladder

`TEST_DESIGN_ONLY`, `SYNTHETIC`, `SIMULATED`, `MEASURED_BENCH`, `MEASURED_USER_STUDY`, and `INDEPENDENTLY_REPLICATED` describe different kinds of evidence. They cannot be promoted by changing a field. Synthetic evidence can be appropriate for schema and fault-contract regressions; it cannot close an eyebox/photometry or human interaction claim. Bench measurements may establish device behavior only within the recorded configuration and environment; they do not establish population performance. Independent replication demands its own report and access to the underlying data.

The evaluator checks an allowlist on each requirement instead of comparing labels by a single scalar rank. Measured bench records require instrument references, calibration lineage, an uncertainty record and content hashes. User studies require governance/consent provenance. Independent replication requires a separately recorded reviewer/replication reference. A `TEST_DESIGN_ONLY` record never closes a requirement even if mislabeled in an allowlist.

## 4. Product requirement matrix

The v0.6.3 baseline represents ten candidate requirements:

- `SYS-DATA-001`: source/configuration/data provenance.
- `TIME-001`: clock epochs and time-coherent joins.
- `OPT-001`: optical field/eyebox characterization.
- `LAT-001`: hardware trigger/capture-to-photon distribution.
- `PWR-001`: per-rail load tied to duty cycle and temperature.
- `SAFE-001`: independent source-disable behavior.
- `RT-001`: resource admission and reserved critical service.
- `CMD-001`: lost-acknowledgement reconciliation.
- `MECH-001`: datum/thermal calibration invalidation.
- `NEU-001`: AFE/ADC acquisition integrity before user-performance claims.

Each has a stable acceptance-test ID and allowed evidence class. The file intentionally marks every requirement `PROPOSED` and every test `PLANNED`. This is not an empty result hidden in prose; it is a machine-readable baseline which should stay open until actual owner approvals and evidence arrive.

## 5. Gate algorithm

The standard-library evaluator applies these rules:

1. Enforce schema version and unique requirement/test IDs.
2. Resolve all acceptance-test references and list unmapped tests.
3. Keep `PROPOSED`/`DEFERRED` requirements open; `APPROVED` requires an approval reference and owner role.
4. Treat `FAIL` as a blocker, `PLANNED`/`NOT_RUN` as no result, and `INCONCLUSIVE` as open.
5. For `PASS`, validate source commit, configuration SHA-256 and raw/result artifact hashes.
6. Check the evidence class against that requirement's allowlist.
7. Require instrument/calibration/uncertainty references for measured evidence; governance for measured user evidence; independent-review provenance for independent replication.
8. Emit `READY_FOR_INDEPENDENT_REVIEW` only when every active requirement is approved and all its tests meet these conditions. Otherwise emit `OPEN` or `BLOCKED_FAILED_TEST`.

The result contains `production_or_safety_release_authorized: false` unconditionally. Even the top state does not replace a human release decision.

## 6. Integration with the current hardware stack

This matrix complements rather than replaces the existing contracts:

- Product profiles and budget model state assumptions and derived conflicts.
- The cross-domain workload schema states dependencies, freshness, queues, resources and degradation policy.
- The rate-admission screen performs a long-run resource service-envelope comparison, not WCET or deadline analysis.
- The P0 trace-manifest schema records run identity, configuration, instruments, timebase, procedures, artifacts and review state.
- The metrology spine links frame/eye/camera/IMU transforms, clock mappings, uncertainty, environmental validity and calibration invalidation.

The next automation should import the exact P0 trace-manifest and admission-report outputs into the verification matrix by content hash and source revision. Import must fail closed on absent calibration, uncertainty, unresolved references or `TEST_DESIGN_ONLY`; it must never infer a physical evidence label from file existence.

## 7. P0 proof sequence and falsifiers

Use one preregistered, low-risk task with conventional input as the baseline. Record a physical trigger, sensor capture, calibrated timestamp/geometry state, deterministic command decision, source/display action, independent optical measurement and final command receipt on one trace. Run controls for stale source data, clock reset, buffer overrun, host loss, OS/model absence, thermal excursion/reassembly and lost acknowledgement. Preserve failures and full configuration hashes.

The verification gate is useful only if it catches real traceability defects. Falsifiers include: a duplicated or unreferenced test being silently accepted; a synthetic record closing a physical optics requirement; a changed configuration reusing stale calibration; or `READY_FOR_INDEPENDENT_REVIEW` being emitted with a missing raw hash, uncertainty record or owner approval. Regression tests target these cases.

## 8. Limitations and release status

The v0.6.3 evaluator is metadata validation, not an evidence truth oracle. It does not execute tests, open artifact hashes, authenticate approvers, validate signatures, assess instrument calibration certificates, calculate optical transfer, prove schedulability, or certify hardware safety. Its intended use is to force those dependencies into the visible product engineering workflow.

No physical optics, camera, link, AFE/ADC, power/thermal, EMC, firmware, FPGA, human-subject or safety result is asserted. The current output is an open verification matrix. The subsequent milestone is a real P0 run with a complete trace manifest, not a paper-only closure.

## References

- ORANTHRA v0.6.2 cross-domain resource and workload contract, `hardware/docs/27_CROSS_DOMAIN_REALTIME_SCHEDULING_v0.6.2.md`.
- ORANTHRA P0 bench metrology and instrumentation plan, `hardware/docs/28_P0_BENCH_METROLOGY_AND_INSTRUMENTATION_PLAN_v0.6.2.md`.
- ORANTHRA sustained-rate admission model, `hardware/docs/29_RESOURCE_RATE_ADMISSION_REFERENCE_MODEL_v0.6.2.md`.
- ORANTHRA metrology- and thermal-aware co-design, `hardware/docs/26_METROLOGY_THERMAL_COCODESIGN_v0.6.1.md`.
