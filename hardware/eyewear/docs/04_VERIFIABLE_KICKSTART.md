# ORANTHRA Eyewear / Optical Kickstart — Verifiable Work Programme

**Kickstart means a repeatable engineering work programme, not a kickoff event.**

## 1. Stage gates
- L0 semantic/evidence interfaces: units, frames, clock/event contracts, evidence classes, calibration, local source-disable and authority boundaries.
- L1 numeric budgets: FOV, eye-box, eye relief, MTF, eye-plane luminance, transmission, latency, power, mass and thermal only after a chosen task and calibrated, repeatable P0 trace.
- L2 physical freeze: source/modulator, substrate/coupler, optical prescription, PCB, material, supplier and manufacturing geometry only after L1, uncertainty/tolerance, DFM/DFT, reliability and safety review.

## 2. P0 bench sequence
1. Choose one task (e.g. world-registered reticle/text on a known target under controlled head motion).
2. Fix frame, eye and measurement-plane coordinates, pupil grid, source modes and acceptance measurands.
3. Approve and calibrate radiometer/spectrometer, power meter, pupil stage, angular stage, photodiode/high-speed camera, temperature sensors and clock/trigger.
4. Assemble a rigid, non-laser source/relay/combiner or guide-coupon rig with external power/compute and independent source-disable.
5. Measure source spectrum, output, current, power and warm-up/thermal drift.
6. Measure eye-plane luminance/spectrum, FOV, MTF, 2D eye-box, transmission, color, distortion and ghost/stray light.
7. Inject clock, tracking, monitor, watchdog and thermal surrogate faults; independently record safe-off response.
8. Reassemble the optical module and repeat calibration/measurement.
9. Correlate model output with measured values and uncertainty; preserve negative results.
10. Select the P1 candidate only from task-level Pareto and safety evidence.

## 2A. EW-002 candidate proof task — world-registered reticle under controlled visor motion

**Status:** authored proposal for product/optical owner review; not an approved product requirement and not a measured result.

**Task:** present a monochrome, high-contrast reticle at a known anchor in a calibrated world/target frame. A rigid reference fixture applies repeatable yaw, pitch, roll and translation while independent metrology measures fixture pose and apparent reticle direction at an artificial-eye measurement plane. This is a metrology pattern, not a user-interface demo. Use a non-laser bench setup with external power/compute; no human subject, near-eye exposure or laser source is involved.

**Why this task first:** it makes optical presentation, world geometry, pose capture, event-time alignment, local presentation timing, eye-plane image quality and independent optical measurement falsifiable in one narrow vertical slice. It does not require neural decoding, gaze-based intent inference, binocular rendering or a final frame/battery design. Eye-facing OIS calibration remains separate; gaze does not choose or authorize the reticle anchor.

**Frames:** define `W` as fixed target/world, `F` as the eyewear-visor fixture, `E` as the artificial-eye/pupil measurement frame and `M` as independent metrology. `T_A_from_B` maps coordinates in `B` into `A`. Record handedness, SI units, datum realization, calibration ID, covariance, validity domain and clock epoch. Nominal CAD is not a measured transform.

**Stimulus:** static angular reticle/grid at the centre and task-relevant field locations; controlled single-axis rotations followed by combined-axis motion; translation-only and rotation-only cases to expose coupling; predeclared motion rates/dwell times; then remove/reinstall the optical module and repeat. Pose ranges, grid density and rates must be selected from the proof-task envelope and instrument capability before the first run, not frozen by this proposal.

**Primary measurands:** angular registration error `epsilon_theta = arccos(clip(u_ref · u_meas, -1, 1))` in degrees with pose/angle uncertainty; valid field-cell and artificial-pupil-grid coverage against owner-approved image-quality limits; eye-plane luminance/spectrum with aperture/plane/source-mode metadata and uniformity `L_min/L_mean`; MTF versus field and pupil; distortion and ghost/stray-light maps; Michelson contrast `(L_max-L_min)/(L_max+L_min)`; trigger-to-photon response with p50/p95/p99/max, jitter, dropped/late frames and clock-map uncertainty; independent optical safe-off decay under watchdog/monitor/thermal-surrogate fault injection.

**Comparator and acceptance:** compare a static optical-path baseline with open-loop pose playback and sensor-driven local presentation using identical target, source mode, pupil/field sampling, instrument calibration and timing definitions. Report measured versus predicted residuals; the model is not ground truth. No universal FOV, eye-box, MTF, luminance, registration or latency threshold is assigned here. The owner must approve task-derived limits and an uncertainty budget before measurement. Close only with repeated calibrated `MEASURED_BENCH` evidence, immutable raw artifacts and independent review. Missing calibration/data, uncertainty overlap, stale clock epoch or non-repeatable assembly remains OPEN/INDETERMINATE, never PASS.

**Exclusions:** no consumer comfort conclusion, prescription, eye-safety certification, topology/vendor freeze, binocular requirement or claim that current concept CAD meets the task.

## 3. Work packages
| ID | Work | Deliverable | Acceptance |
|---|---|---|---|
| EW-001 | NEXUS source provenance | source/hash register | no imported validation is silently presented as current |
| EW-002 | task requirements | task and measurands | requirement has physical measurement plane and rationale |
| EW-003 | ODE/OIS interface | schemas, frames, time and calibration ICD | malformed frames/units/epochs rejected |
| EW-004 | non-laser breadboard | source/relay/coupler fixture | local independent source-disable verified |
| EW-005 | eye-plane radiometry | spectrum/luminance map | instrument calibration and uncertainty recorded |
| EW-006 | image quality | FOV/MTF/eye-box/transmission maps | repeated pupil grid and reassembly |
| EW-007 | coupon trade study | geometric/SRG/PVG/VHG/metasurface comparison | matched conditions and metrics |
| EW-008 | OIS calibration | inward/outward camera and IMU calibration | remount/thermal invalidation behaves correctly |
| EW-009 | capture-to-photon | hardware-triggered time trace | quantiles and clock uncertainty |
| EW-010 | thermal-to-registration | measured temperature and frame transform | model correlated on hold-out thermal/load cases |
| EW-011 | power/resource | rail and task energy profile | sustained measured load, not TDP estimate |
| EW-012 | OS vertical slice | request → capability → safe local display → outcome | model cannot bypass authority or interlock |
| EW-013 | fault injection | watchdog/monitor/tracking/time/temp tests | safe-off, fault latch and recovery evidence |
| EW-014 | tolerance/service | datum stack, DFM/DFT, assembly/service | repeated assemblies within owner-approved limits |
| EW-015 | P1 monocular mule | integrated host-assisted prototype | matched task baseline and HIL trace |
| EW-016 | P2 binocular gate | reviewed binocular architecture | optical, comfort, power, thermal, mass, safety and reliability gates close |

## 4. P1 and P2
P1 is a host-assisted monocular mule with local deterministic pose/display control. Heavy inference and battery may remain external until measured system budgets support placement in frame. P2 binocular spatial work starts only after P0/P1 measurements and human-factor gates close.

## 5. Stop / pivot criteria
- Eye-box/FOV/contrast not reached: change source/relay/coupler geometry; do not just raise source power.
- Reassembly/thermal drift exceeds calibration capability: redesign datums/stiffness first.
- Eye tracking does not materially improve task/pupil performance: retain passive eye-box and remove dynamic steering complexity.
- Foveation consumes more sensing/processing energy or causes instability: retain uniform rendering.
- On-frame compute violates mass/thermal: move heavy compute outward; preserve local stabilization and source-off.
- EEG does not add conditional task information beyond conventional/gaze/sEMG: keep it optional, not a product dependency.

## 6. Evidence states
Evidence: ANALYTIC, SYNTHETIC, SIMULATED, PUBLIC_IMPORTED, MEASURED_BENCH, MEASURED_USER, DERIVED, INDEPENDENTLY_REPRODUCED. Verification: PROPOSED, OPEN, RUNNING, PASS, FAIL, INDETERMINATE, NOT_EXECUTED, INFRASTRUCTURE_BLOCKED. Missing evidence is never PASS.