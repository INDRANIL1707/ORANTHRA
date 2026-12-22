# ORANTHRA v0.5 Hardware Experiment Protocol

**Status:** proposed protocol. No human data or physical optical/neural/network bench campaign is claimed by this document.

## Evidence tiers

1. Analytic estimate — equations and assumptions.
2. Synthetic fixture — deterministic generated input, useful for schemas/negative tests only.
3. Simulated — pinned solver/backend and scenario.
4. Measured bench — identified physical hardware, instruments, calibration lineage and raw-data hash.
5. Measured user study — appropriate consent, protocol, privacy and governance.
6. Independently replicated — another operator/run reproduces the frozen procedure.

Never upgrade evidence class by rewriting a report. CAD/rendering is not ray-optical validation; robot simulation is not neural AFE calibration; model inference is not execution permission.

## Calibration taxonomy

- `CAL-C0`: instrument/reference traceability.
- `CAL-C1`: physical channel transfer (gain, offset, noise, frequency response, optical/electrical transfer).
- `CAL-C2`: cross-system time/geometry/registration.
- `CAL-C3`: model probability/uncertainty calibration on held-out data.
- `CAL-C4`: user/task adaptation.
- `CAL-C5`: environmental revalidation/invalidation.

Command authority uses the separate namespace `CMD-C0..CMD-C3`. Store raw parent hashes, device/firmware/config/geometry IDs, units, methods, validity range, coefficients/covariance, uncertainty components and invalidation triggers.

## First vertical slice

Choose one measurable spatial interaction task. Compare conventional controls with a candidate low-burden somatic path (e.g. sEMG/IMU); add EEG only if the task hypothesis justifies it. Record raw sample/capture clocks, calibration IDs, quality flags, model/version/input hashes, uncertainty and final output/receipt. Synchronize a virtual scene with task traces and a physical reference where possible.

### Required tests

- AFE/ADC gain, offset, noise versus source impedance, anti-alias, channel crosstalk and saturation recovery.
- Clock drift/epoch/reset and sensor-to-display registration uncertainty.
- Stream rates, DMA/FIFO overflow, backpressure and payload congestion while control is pending.
- Optical FOV, eye-box spatial map, luminance/spectrum/colour/MTF/distortion, thermal drift and source-disable behavior for the selected optical path.
- Dataset lineage, duplicated IDs, synthetic-as-measured rejection, grouped split leakage and locked external-test policy.
- Model/host/link outage, stale events, calibration invalidation and lost acknowledgements after possible side effects.

## Metrics and preregistration

Before running, freeze hardware/firmware/geometry hashes, task, success/failure definitions, baseline, instrument calibration, units, time/coordinate transforms, dataset split unit, sample size/seeds where relevant, latency boundary, statistics, exclusions and kill criteria. Record p50/p95/p99/max for relevant latency paths, false activations/hour for interactive decoders, task outcome/error/correction, abstention, data loss, energy/power and thermal conditions. Averages alone do not support hard real-time claims.

## Release gate

The architecture white paper may be published now as a clearly labelled design proposal. A methods paper requires calibrated instrumented data and reproducibility; a performance/results paper requires locked test data, matched strong baselines, uncertainty and independent reproduction. Product/component lock requires the L1/L2 gate in the architecture decision register.
