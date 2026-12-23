# ORANTHRA Product Verification Traceability and Evidence Gate v0.6.3

**Status:** executable traceability contract and open baseline. This is not product acceptance, optical safety approval, medical validation, or release authorization.

## Purpose

v0.6.2 provides the product profiles/budgets, P0 bench trace manifest, cross-domain workload/resource contract, and sustained-rate admission screen. Those are necessary but answer different questions. A valid schema does not establish an instrument calibration chain; a planned test is not a result; an average-rate screen does not prove deadlines; and a source file does not establish physical behavior.

v0.6.3 links each candidate product requirement to stable acceptance-test IDs, allowed evidence classes, source/configuration hashes and raw/result artifact hashes. It is a product assurance index, not a truth oracle.

## Gate outcomes

- `OPEN`: requirements unapproved or tests are planned/not run/inconclusive, evidence is missing/unqualified, or tests are unmapped.
- `BLOCKED_FAILED_TEST`: at least one linked acceptance test is explicitly recorded as failed.
- `READY_FOR_INDEPENDENT_REVIEW`: every active requirement is approved and all linked tests have permitted classes and required provenance. This state does not authorize product, medical, optical-safety or production release.

`production_or_safety_release_authorized` is unconditionally false. The reviewer still resolves artifact references, reviews methods and decides whether the evidence supports each claim.

## Evidence rules

Requirement status is `PROPOSED`, `APPROVED`, `DEFERRED`, or `RETIRED`. Test status is `PLANNED`, `NOT_RUN`, `PASS`, `FAIL`, or `INCONCLUSIVE`. Evidence class is claim-specific: `TEST_DESIGN_ONLY`, `SYNTHETIC`, `SIMULATED`, `MEASURED_BENCH`, `MEASURED_USER_STUDY`, or `INDEPENDENTLY_REPLICATED`.

A measured result must link instruments, calibration lineage, uncertainty, source commit, configuration hash and artifact hashes. User studies also link consent/ethics/data-governance provenance. Independent replication has a separate reviewer/replication record. Presence of a reference does not prove it is true; independent review is still required.

## Baseline

The current machine-readable baseline includes ten candidate requirement groups: source/data provenance; clock epochs and cross-stream joins; optics and eyebox; capture-to-photon latency; per-rail power/thermal; independent source disable; resource admission; lost-ack reconciliation; datum/thermal invalidation; AFE/ADC capture integrity.

All ten requirements remain `PROPOSED` and all ten tests remain `PLANNED`. The expected evaluator output is `OPEN`, zero closed requirements, and no production/safety authorization. This is intentional and accurately reflects that the selected task, numerical requirements, instrument chain and P0 measurement campaign are not yet approved/executed.

## Reproduction

```bash
python -m pytest -q tests/test_verification_gate.py
python experiments/v0.6/run_verification_gate.py
```

The script checks schema and metadata behavior. It does not run optical/electrical/neural/thermal/FPGA/EMC tests or claim that GitHub Actions executed. See `papers/v0.6/06_PRODUCT_VERIFICATION_AND_RELEASE_EVIDENCE_GATES.md` for the method and limitations.


## P0 source linkage supplement

The new `hardware/models/verification_evidence_importer.py` attaches canonical manifest/configuration hashes, procedure-linked raw data hashes, calibration and uncertainty references. Per-procedure instrument IDs are attached only when an explicit mapping connects a procedure to an instrument in the P0 run register. A linked rate-admission report stays a separate report digest. Test state and evidence class are never changed by import; the synthetic fixture must keep the gate OPEN.
