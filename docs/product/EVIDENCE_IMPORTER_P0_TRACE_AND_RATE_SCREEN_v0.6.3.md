# P0 Trace and Resource-Rate Evidence Importer v0.6.3

**Status:** source-controlled provenance plumbing and synthetic fixture only. It is not a measurement, product acceptance decision, scheduler, or safety function.

## Purpose

v0.6.2 introduced a P0 bench-run manifest and sustained-rate resource-admission report. v0.6.3 links those outputs to product acceptance-test records while preserving the verification gate's existing test status and evidence class. A manifest's existence does not make a planned test pass.

## Importer behavior

- Checks version/profile/source-commit shapes and SHA-256 artifact references; callers must validate JSON Schema before calling the library function.
- Computes canonical JSON SHA-256 for the parsed P0 manifest, configuration object and supplied resource-rate report.
- Attaches source/configuration hashes, manifest digest, procedure-linked raw data digests, calibration references and uncertainty references to explicit acceptance-test IDs.
- Maps product tests to P0-M00–P0-M09 and emits missing-procedure / incomplete-metrology issues.
- Uses an explicit procedure-to-instrument mapping. A run-level instrument list does not establish that every instrument participated in every measurement, so the importer does not attach all run instruments to all tests.
- Preserves test disposition and evidence class, and never authorizes production/safety release.

Canonical hashes use UTF-8 JSON with sorted keys, compact separators and `allow_nan=false`. They identify the canonical parsed object; raw measurement artifacts continue to use their literal byte-stream SHA-256 values from the P0 manifest. Hashes are integrity identifiers, not proof that artifacts are valid.

## Evidence qualification is conjunctive

Metadata can be marked complete for review only when the run is CLOSED with MEASURED_BENCH evidence, has independent review, documented valid instrument calibration, passing pre/post checks, clock mappings, valid procedure states, calibration lineage, raw hashes, uncertainty budgets, and acceptance/decision-rule references. The importer only annotates missing conditions; it never sets PASS. A reviewer must resolve the files and evaluate the results against an owner-approved threshold and decision rule.

The sustained-rate report is attached by digest only. A rate-envelope outcome does not prove deadlines, queue stability, WCET, thermal safety, or physical integration.

## Reproduction

```bash
python -m pytest -q tests/test_verification_evidence_importer.py
python experiments/v0.6/run_evidence_importer.py
```

The synthetic fixture is explicitly TEST_DESIGN_ONLY; expected gate result is OPEN, with ten proposed requirements and zero closed requirements. In a full clone of the shared v0.6.2 branch, the runner also validates the fixture against `hardware/schemas/p0_bench_trace_manifest.v0.6.2.schema.json`. The archived local v0.6.0 bundle does not contain all v0.6.2 schemas, so its result explicitly notes that schema-source gap and checks required top-level fields only.

## Limitations and next step

The importer does not dereference external URIs, verify raw bytes against every digest, validate calibration certificates, calculate uncertainty, authenticate approvers, or decide whether an acceptance requirement passed. The next increment should add a content-addressed artifact resolver and an explicit acceptance-decision record tied to a registered threshold and uncertainty decision rule. The next physical milestone remains a real P0 run on an artificial eye/pupil fixture with calibrated trigger/photodiode and instrumented per-rail/thermal traces.
