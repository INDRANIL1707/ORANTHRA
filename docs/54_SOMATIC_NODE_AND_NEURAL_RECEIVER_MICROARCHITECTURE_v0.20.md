# Somatic node, neural receiver and active-transduction microarchitecture v0.20

## Purpose
Define the body-facing micro-systems without freezing one consumer hardware design. Separate the neural receiver from the multi-physics Somatic Interface Node (SIN), then connect through shared timing and evidence contracts.

First prototype: wrist/forearm SIN with sEMG+IMU baseline and optional haptic output. Expand to FMG/strain, A-mode ultrasound and optomyography only through measured ablations. EEG/BCI is a separate receiver module because montage, signal levels, analogue front-end and calibration differ.

## Somatic node topology

~~~text
sEMG electrodes / IMU / optional strain / ultrasound / optical-myo
 -> source-specific AFE or transducer interface
 -> ADC or digital sensor interface
 -> MCU + hardware sample counter + local bounded ring buffer
 -> calibration / quality / active-transduction / watchdog / power state
 -> BLE control/status and haptics
 -> Wi-Fi/USB high-rate data path
 -> nearby compute / ORANTHRA runtime
~~~

Do not concatenate heterogeneous raw channels as if their physics were equivalent.

## Transducer comparison

| Modality | Physical measurement | Useful task | Principal risk | Role |
|---|---|---|---|---|
| sEMG | muscle electrical potential | gesture, movement, silent articulation | contact, crosstalk, fatigue, motion | baseline |
| IMU | acceleration/angular velocity | movement reference, artifact covariate | bias, drift, mounting | baseline |
| FMG/strain | pressure/tissue deformation | grip, force, posture | strap tension, re-donning | first add-on |
| MMG | muscle mechanical vibration | complementary motor evidence | weak amplitude, vibration | research |
| A-mode ultrasound | acoustic tissue reflection | muscle morphology/kinematics | coupling, placement, power | second stage |
| Optomyography | optical tissue response | motion/muscle state | skin/ambient/geometry | second stage |
| EEG | scalp voltage differences | neural state, restricted imagery | SNR, montage, artifacts, AFE | separate neural receiver |

A new modality remains only if it improves held-out user/session performance or robustness enough to justify extra power, calibration, maintenance, cost and privacy.

## Neural receiver chain

~~~text
electrode montage -> electrode/tissue interface -> high-Z low-noise differential AFE
 -> reference/common-mode network -> band/anti-alias filter -> programmable gain/protection
 -> ADC/sample clock -> channel map/time/calibration -> local buffer -> NIRA encoder
~~~

Measure at the electrode input plane: input-referred noise density, input impedance, CMRR versus frequency and impedance imbalance, gain/filter response/phase delay, anti-alias transfer, ADC resolution/range/ENOB, clipping/recovery, crosstalk, electrode offset/contact impedance, clock drift/jitter and radio/charger interference.

Use a calibrated differential signal source, programmable source impedance, common-mode injection, electrode impedance fixture, isolated supply and loopback timing event before human recordings. Do not quote a generic noise floor without bandwidth, electrode impedance, gain and method.

## Firmware state machine

OFF → BOOT → CALIBRATE → ACQUIRE. Quality/clock failure enters DEGRADED; optional sensor activation enters ACTIVE-TRANSDUCTION; no task demand enters IDLE; watchdog/thermal/hardware fault enters FAULT. Every transition records reason, firmware, calibration and monotonic time. Missing samples are explicit, never fabricated as zeros.

## Power and connectivity

MCU owns timing, buffer, sensor diagnostics, power state, haptic limits and watchdog. R1 nearby phone/neck/pocket node owns NIRA/IIPE and task services. BLE is for pairing, control/status and haptic commands; Wi-Fi/USB for high-rate research streams. LSL/XDF are lab capture tools, not the complete product protocol. Data/control/event-time/trust paths remain distinct.

## Active transduction

Expected energy is E_i = activation energy + power × active duration. Activate an optional sensor only when uncertainty exceeds threshold, expected information gain is positive and deadline/energy/privacy/quality budgets are met. The v0.20 reference policy in src/oranthra/sensing.py is a deterministic heuristic; information gain is an estimate, not measured mutual information. Compare with always-on and primary-only baselines.

## Human factors and tests
Test multiple arm sizes, re-donning, rotation/slip, sweat, posture, movement, thermal contact, haptic leakage into EMG/IMU, connector wear and cleaning. Build SIN-BENCH-01 electrical receiver characterization; SIN-HUMAN-01 sEMG+IMU with kinematics and null periods; SIN-ADDON-01 one complementary sensor at a time; NRS-BENCH-01 EEG AFE; NRS-HUMAN-01 only after bench qualification and approved protocol.

v0.20 contains requirements and software reference policy, not a custom board or participant recording corpus.
