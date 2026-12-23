# ORANTHRA Product Co-Design v0.6.2 — Research Increment

**Status:** proposal and work-package increment; not a validated hardware release.

## Added

- Cross-domain real-time workload model covering optical/display, camera/IMU, optional eye/neural acquisition, compute, rendering, connectivity, memory/DMA, power and thermal domains.
- Freshness and clock-coherence rules using source timestamps, uncertainty, reset epochs and Age of Information.
- Resource-specific admission model with explicit blocking/interference/headroom terms and strict limits on transferring uniprocessor schedulability results to heterogeneous systems.
- Thermal-corner execution envelope, bounded-queue policies, critical-service isolation and three declared operating modes.
- Typed JSON Schema for workload declarations and a P0 overload/fault experiment plan.
- Work packages WP-0617–WP-0622.

## Evidence status

This increment is literature-grounded design work. No scheduler implementation, formal schedulability proof, physical P0 experiment, benchmark or safety certification is claimed. Numerical constraints remain TBD pending owner-selected task, actual endpoint/SoC, calibrated instruments and measured operating corners.

## Validation handling

GitHub Actions checks are deferred while the private-account included compute allowance is exhausted. This commit is a research/documentation push, not a claim that CI passed. Re-run repository checks after allowance reset before treating the branch as validated.

## P0 bench traceability and metrology package

- Added hardware/docs/28_P0_BENCH_METROLOGY_AND_INSTRUMENTATION_PLAN_v0.6.2.md with instrument classes, trigger/timebase calibration, pre/post assurance, uncertainty propagation, dynamic and static measurement sequences, and run-closure rules.
- Added hardware/schemas/p0_bench_trace_manifest.v0.6.2.schema.json to bind instrument, configuration, timebase, calibration, raw artifact and uncertainty lineage.
- Added experiments/v0.6/p0_bench_measurement_plan.v0.6.2.json with P0-M00–P0-M09 as planned procedures, not executed results.
- Added WP-0623–WP-0625 for instrument/reference approval, immutable trace-manifest implementation and P0 repeatability campaign.
- No instrument is selected; no calibration is claimed; no physical data or safety certification is claimed.

## Sustained-rate reference admission model

- Added hardware/models/realtime_admission.py, a deterministic CPU reference screen that aggregates sustained native-unit resource demand and compares it with per-resource service envelopes after reserved headroom, fixed overhead and interference allowances.
- Added tests/test_realtime_admission.py with 22 focused regression cases for rate aggregation, headroom, overload, evidence downgrade, missing resources, unit mismatch, finite-number validation and multi-resource separation.
- Added hardware/docs/29_RESOURCE_RATE_ADMISSION_REFERENCE_MODEL_v0.6.2.md documenting the API, equations, result statuses and strict scope limits.
- Extended document 27 with the implementation boundary and test-evidence declaration.
- Appended WP-0626–WP-0628 for the reference screen, JSON-contract adapter and later burst/queue/precedence analysis.
- Local focused tests: 22 passed on Python 3.13.5; Python 3.10 grammar parsing passed. GitHub Actions and the repository-wide suite were not run. No deadline/WCET/SoC/thermal/safety result is claimed.

## Schema-backed contract adapter

- Added hardware/models/realtime_contract_adapter.py to map periodic, sporadic and event-triggered tasks into the additive sustained-rate reference screen.
- Added tests/test_realtime_contract_adapter.py; together with the reference-model suite, 37 focused local tests pass on Python 3.13.5, with Python 3.10 grammar parsing.
- Tightened realtime_workload_contract.v0.6.2.schema.json: event-triggered work requires event_source and min_interarrival_ns; task optionality is explicit; per-resource reserve, fixed overhead and interference allowances are required; windowed capacity requires window_ns; measured/analytical capacity and demand require artifact references.
- Thermal zones and unsupported domain/unit pairs are reported as unmodelled, producing PARTIAL_RATE_SCREEN rather than silent admission.
- Added WP-0629 for a separate spatial thermal-state and power-transient model. This adapter is not a scheduler or a deadline/safety proof.
