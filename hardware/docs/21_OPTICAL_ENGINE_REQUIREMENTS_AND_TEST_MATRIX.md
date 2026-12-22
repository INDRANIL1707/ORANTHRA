# Optical engine requirements and verification matrix — v0.5.0

**Status:** engineering test plan; no optical prescription or safety classification released.

## Physical chain under test

Emitter/illumination → collimation and pupil formation → input coupler → waveguide/combiner → extraction/corrective optic → exit pupil/eyebox → eye model. The source driver, thermal path, optical surfaces, mechanical datum stack and calibration fixture are part of the system boundary. A rendered image does not validate the transfer chain.

## Variables and equations

- Angular pixel density: `PPD_x = horizontal_pixels / horizontal_FOV_deg`; separately report vertical PPD, pixel structure and MTF effects. Average PPD is not a complete legibility metric.
- Luminance transfer: measure `L_eye(theta_x, theta_y, lambda, pupil, temperature)` at a defined eye plane and geometry. Do not multiply nominal source nits by an assumed scalar efficiency and call it eye luminance.
- Eye-box coverage: map luminance, colour, distortion and resolution over a grid across the specified eye-box area and pupil positions; report minimum/median/maximum and uniformity.
- Optical efficiency: state numerator, denominator, wavelength/angular domain and aperture. `nits/lumen` and dimensionless optical efficiency are different quantities.
- Thermal coupling: measure `Delta T = T_local - T_ambient` at source, driver, near-eye boundary and substrate under steady-state and transients.
- Registration: track sensor-to-display transforms with an explicit coordinate frame, calibration epoch and covariance; RMS alignment alone does not bound latency-induced motion error.

## Architecture branches kept open

| Branch | Potential strengths | Principal costs / failure modes | Discriminating evidence |
|---|---|---|---|
| Birdbath/freeform combiner | Fast prototype, inspectable optical path | Volume, reflections/transmission trade-off, stray light, packaging | Low-complexity task demo; do not infer final glasses suitability |
| Reflective waveguide | Potential compactness, avoids some diffractive colour effects | Surface stack, field/image quality and manufacturing constraints | Measured MTF, eyebox, efficiency and tolerance response |
| Surface-relief diffractive waveguide | Thin form factor, planar integration | Chromatic nonuniformity, rainbow/ghost artifacts, angular spectrum, process yield | RGB angular sweep and eyebox colour maps |
| Volume holographic grating | Spectral/angular design flexibility | Bandwidth, material stability, temperature, replication repeatability | Wavelength-dependent transfer, thermal test, multiple units |
| Video passthrough | Occlusion and camera/display compositing | Camera/display latency, exposure mismatch, pose calibration, power | Photon-to-photon latency and spatial-registration test |
| Retinal/scanning projection | Compact virtual-image possibilities | Source safety, scan-fault behavior, speckle and alignment | Independent safety analysis and fault-safe source shutdown; not a shortcut prototype |

## Minimum bench test sequence

| ID | Test | Stimulus/instrumentation | Required record |
|---|---|---|---|
| OPT-01 | Source stability | Reference current/power steps, calibrated photodiode/power meter | Output vs command, warm-up drift, ripple, temperature, reference ID |
| OPT-02 | Spectrum/colour | Spectroradiometer across source modes and thermal states | SPD/chromaticity, colour error, uncertainty, aperture |
| OPT-03 | Angular field / resolution | Calibrated target and angular stage/camera at pupil plane | H/V FOV, local PPD map, MTF vs field |
| OPT-04 | Eyebox map | XYZ pupil-stage grid plus radiometric sensor | Spatial luminance/colour/MTF map and blocked regions |
| OPT-05 | Registration | Calibrated fiducials and independent tracking/display transforms | Residual distribution, transform covariance and datum stack |
| OPT-06 | Photon-to-photon latency | Common event measured by high-speed photodiode/camera | p50/p95/p99/max, scanout semantics and clock uncertainty |
| OPT-07 | Stray/ghost/rainbow | White/black/colour patterns across angle and pupil | Artifact intensity/angle and detection threshold |
| OPT-08 | Thermal drift | Controlled duty-cycle/temperature run | Source, optics, frame and eye-plane changes vs time/temp |
| OPT-09 | Motion/latency | Angular motion fixture with controlled delay injection | Registration error vs angular velocity and pipeline delay |
| OPT-10 | Fault response | Tracking loss, thermal surrogate, watchdog/reset | Disable latency, safe state, logging and restart policy |
| OPT-11 | Tolerance stack | Perturb source/combiner/pupil transforms by known increments | Sensitivities/covariance and assembly-yield model |
| OPT-12 | Repeatability/ageing | Reassembly, cycles and measured operating hours | Drift, recalibration interval and reject criteria |

## Safety and freeze conditions

Do not select an emission limit from a marketing specification. Identify actual source spectrum, pupil access, scan behavior, intended use and jurisdiction; obtain qualified safety review for applicable IEC/risk standards. This document does not assign a safety class. The virtual CAD/render pipeline is not a diffraction-accurate waveguide solver; wave-optics modeling and calibrated physical measurements are separate tiers.

## Owner decisions

Product topology; optical source; FOV/eyebox/eye relief; brightness/contrast/transmission; mass/power/thermal envelope; appropriate ray/wave solver; measurement lab and instrument budget; qualified safety reviewer.