# RDC/INT interface conformance and reproducible substrate research — v0.18.0

## Scope
This increment contributes interface-conformance checks, a canonical experiment manifest/ledger, and a seeded discrete-event virtual-bus simulator. It does not validate an intelligence claim or model physical device timing without calibration.

## Interface contracts
A contract pins contract/schema IDs, ABI major/minor policy, required capabilities, allowed clock domains, payload size and timestamp uncertainty budgets. Messages carry source/target IDs, event identity/sequence, timestamp provenance, payload bytes and SHA-256. Validation has explicit outcomes for contract drift, ABI mismatch, missing capabilities, clock violations, oversize payload or digest mismatch.

## Reproducible research records
Experiment manifests pin a hypothesis, method version, source commit, dataset digest, permission reference/purpose, RNG seeds, metrics, environment and preregistration reference. A ledger accepts only runs matching the manifest hash, code revision, dataset, requested seed and exact metric set. Its export/hash is deterministic. This is metadata discipline—not proof that permissions are valid or results scientifically true.

## Virtual bus simulation
The seeded simulator maps clock domains with explicit offset and uncertainty, applies deterministic bounded jitter, models service time and queue capacity, and returns backpressure/oversize/clock errors explicitly. p50/p95/p99 are simulation outputs in nanoseconds, not hardware measurements. Comparing with production telemetry requires calibrated inputs from independent traces.

## Validation and limits
Tests cover ABI/capability/clock/payload checks, experiment provenance and deterministic exports, seeded repeatability, queue capacity and invalid time. The notebook uses synthetic inputs only. No model performance or general-intelligence metric is reported.

## Next engineering step
Bind contracts to versioned schemas from actual HCI/IIPE/CFR message types, export signed conformance ledgers, validate permission references against the project data inventory, and calibrate the simulator using captured traces. Keep independent hypotheses, datasets and metric protocols separate.
