# ORANTHRA Spatial Eyewear — Product Requirements Seed v0.6.0

**Status:** proposed requirement-seeding document. The owner has not yet selected a first application or approved numerical product requirements. All numbers in `PRODUCT_PROFILES_v0.6.json` are scenario inputs, not requirements.

## Recommended first build

Build P0, a calibrated bench reference mule, followed by a P1 host-assisted monocular engineering mule with deterministic local control and external host/neckband/bench-battery option. Keep full binocular as a subsequent trade study. This avoids simultaneously trying to close optical topology, binocular registration, neural acquisition, on-frame compute, battery mass and thermal rejection.

Start with conventional input + IMU. Add one low-burden somatic modality (e.g., sEMG) only if it shows task benefit; EEG is optional until there is a task-based rationale. Eye cameras are optional until gaze-contingent interaction proves their value against privacy, illumination, power and data costs.

## Requirement classes

- **R — approved requirement:** owner-approved and tied to acceptance test. None of the profile values are approved R values.
- **H — hypothesis:** candidate target that can be revised after evidence.
- **A — assumption:** analytical input with range/sensitivity.
- **M — measurement:** captured from identified equipment, with calibration, uncertainty and raw hash.
- **S — source claim:** vendor or paper value with conditions and attribution.

Do not silently relabel H/A/S as M or R.

## First owner decisions

| ID | Domain | Decision needed | Acceptance evidence |
|---|---|---|---|
| SYS-REQ-001 | Use case | First task and environment? | Written task/failure definition and baseline |
| SYS-REQ-002 | Form factor | Bench, host-assisted monocular, binocular or hybrid? | Fit/mass/comfort target and service concept |
| OPT-REQ-001 | Optics | FOV, eye relief, usable 2D eye box? | Pupil scan, MTF/distortion/contrast |
| OPT-REQ-002 | Photometry | Eye-plane luminance, transmission, spectral and ambient conditions? | Calibrated photometry/spectroradiometry |
| SENS-REQ-001 | World sensing | Stereo, mono or depth sensing? | Matched accuracy/latency/power test |
| SENS-REQ-002 | BCI/somatic | Does sEMG, EEG or other input improve a task over conventional control? | Cross-session/user evaluation, false activations and abstention |
| CLK-REQ-001 | Time | Maximum time/registration error under motion? | Calibrated clock map and motion-to-photon test |
| LAT-REQ-001 | Latency | Which path and percentile must meet target? | Hardware-triggered p50/p95/p99/max test |
| CONN-REQ-001 | Connectivity | Which endpoints, physical reach and workload flows? | Exact endpoint datasheets, link and fault tests |
| PWR-REQ-001 | Power | Average/peak/idle/boot and rail transients? | Per-rail time-series measurement |
| BAT-REQ-001 | Battery | Runtime, ageing, cold, recharge and fault needs? | Measured duty cycle and pack characterization |
| MASS-REQ-001 | Mass/fit | Complete as-worn mass, centroid and comfort? | Physical ledger and human-factors assessment |
| THM-REQ-001 | Thermal | Allowed temperatures at skin proxies, optics, battery? | Instrumented transient/steady/ambient tests |
| SAFE-REQ-001 | Safe state | Required behavior on model/host/link/clock/sensor faults? | Fault injection with model/OS absent |
| DATA-REQ-001 | Governance | What is collected, stored, retention, consent and purpose? | Auditable data-governance decision |
| MODEL-REQ-001 | Model | Which inference stays on device, latency, power and fallback? | Exact model hash, held-out task and sustained measurements |

## Lock-in rule

Freeze L0 semantic contracts first: units, frames, clock epochs/uncertainty, IDs/hashes, calibration lineage, command envelope, authority and fault semantics. Freeze L1 numeric budgets only after the first proof task and correlated virtual/bench trace close. Freeze L2 physical components only after calibrated repeated measurements and uncertainty/tolerance analysis.
