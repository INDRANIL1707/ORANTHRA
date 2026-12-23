# Linking Bench Metrology and Resource Admission to Product Evidence

**Version:** v0.6.3 · **Status:** method proposal with synthetic software fixture. No physical P0 run or product claim is made.

## Abstract

A product verification matrix is useful only if it connects to the exact sources of evidence that it is meant to gate. ORANTHRA v0.6.2 introduced a P0 bench-run manifest and sustained-rate resource-admission report; v0.6.3 adds a provenance importer between these outputs and the requirements-to-test-to-evidence gate. The importer links canonical hashes, configuration state, instrument identities, calibration-lineage references and uncertainty references to explicit acceptance-test IDs. It deliberately does not assign PASS, promote evidence classes, or authorize release. A synthetic regression fixture demonstrates that incomplete or merely planned P0 records stay open, even when the JSON is well formed and the importer executes successfully.

## 1. Why the join is dangerous

Three questions must not collapse into one green check: did the software contract parse and run; is a result connected to the exact configuration, instruments, calibration records, raw data and uncertainty; and did the measurement meet an owner-approved requirement under the declared domain and decision rule? A hash binds an artifact but cannot establish its truth. A valid resource-rate report cannot establish deadline, queue, thermal or safety behavior. A procedure marked VALID means data was considered usable under procedure semantics; it does not necessarily mean a requirement passed.

## 2. Data path and canonical identity

`P0 manifest -> procedure/artifact resolution -> acceptance-test link -> verification matrix -> independent disposition`.

The importer calculates canonical JSON SHA-256 for the parsed manifest and configuration object using UTF-8, sorted keys, compact separators and rejection of non-finite values. It also calculates a canonical digest for supplied rate-admission output. Raw measurement artifacts use literal byte-stream SHA-256 recorded in the P0 manifest. The run record must name the digest convention.

A versioned test-to-procedure map specifies which procedure may contribute evidence. `OR-TST-CAPTURE-TO-PHOTON` maps to `P0-M06`; `OR-TST-OPTICAL-PUPIL-MAP` maps to `P0-M02`/`P0-M03`; `OR-TST-POWER-THERMAL-TRACE` maps to `P0-M07`. The map is provenance, not acceptance.

## 3. Evidence attachment without status promotion

For each mapped test, the adapter attaches source commit, configuration digest, manifest digest, procedure-linked raw hashes, calibration references and uncertainty references. Per-procedure instrument IDs are attached only with an explicit mapping; the run-level instrument register alone does not prove that every instrument served every measurand. Missing procedures, non-VALID procedures, calibration/uncertainty gaps, absent clock mappings, non-passing instrument checks and incomplete review state stay visible.

The adapter leaves test disposition, evidence class and requirement approval untouched. Rerunning it may enrich provenance links but cannot upgrade the product's reported evidence. A later result-disposition operation must be separately reviewed against the owner-approved threshold and decision rule.

## 4. Metadata qualification is not release

Metadata may be labelled complete for review only when the run is CLOSED with MEASURED_BENCH evidence, independently reviewed, backed by instruments with documented calibration and passing pre/post checks, contains valid clock mappings and procedure results, and links calibration lineage, raw hashes, uncertainty budgets, and acceptance/decision references. Even then, a certificate can be wrong, the instrument can be unfit, the uncertainty model can omit a dominant effect, and the decision rule can be inadequate. A measurement-science reviewer must resolve references and inspect fit for the measurand.

## 5. Resource admission remains separate

A sustained-rate model compares per-resource demand with a service envelope after reserve, fixed overhead and interference allowance. The importer can attach the exact report digest to `OR-TST-RESOURCE-ADMISSION`; it never converts rate feasibility into a deadline result. Burst traffic, precedence, queue residence, blocking, WCET, accelerator interference, thermal dynamics and physical interlocks remain outside that simple screen.

## 6. Falsification and limitations

The synthetic tests verify that import never mutates the source matrix, planned tests remain planned, evidence classes are preserved, missing mappings are visible, malformed hashes fail closed, and even a closed metadata-complete fixture cannot set PASS. The baseline is TEST_DESIGN_ONLY with placeholder references and no data; it is not a physical optical or electrical measurement. The gate stays OPEN with ten proposed requirements and zero closed requirements.

The importer does not dereference URIs, authenticate raw bytes against every digest, validate certificates, calculate uncertainty, authenticate approvers, or decide acceptance. The next increment needs a content-addressed artifact resolver and an explicit decision record tied to a registered threshold and uncertainty rule. The next physical vertical slice remains P0: one selected low-risk task, artificial eye/pupil fixture, hardware trigger, calibrated photodetector, common timebase, host-independent source-disable and per-rail/temperature instrumentation.

## References

- `hardware/docs/28_P0_BENCH_METROLOGY_AND_INSTRUMENTATION_PLAN_v0.6.2.md`.
- `docs/product/PRODUCT_VERIFICATION_TRACEABILITY_v0.6.3.md`.
- `hardware/docs/29_RESOURCE_RATE_ADMISSION_REFERENCE_MODEL_v0.6.2.md`.
- `hardware/models/verification_gate.py` and `hardware/models/verification_evidence_importer.py`.
