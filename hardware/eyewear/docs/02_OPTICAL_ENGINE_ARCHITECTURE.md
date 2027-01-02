# ORANTHRA ODE / OIS Optical Engine Architecture

**Status:** candidate architecture and measurement contract; no optical prescription, selected supplier, laser class or physical performance claim.

## 1. Functional decomposition
The image source, image modulator and beam-steering/coupling optics are distinct functions, even where a vendor integrates them into one package. ORANTHRA uses this source-agnostic ODE chain:

1. Source / illumination: Micro-OLED, microLED, LCoS illumination, or a research PIC source.
2. Source driver and spectral/power stabilization.
3. Image modulation: emissive raster, LCoS/SLM, scanning or holographic phase/amplitude modulation.
4. Conditioning: collimation, pupil formation, relay/freeform optics, polarization and beam shaping.
5. Optional steering or phase control, with deterministic limits.
6. In-coupler / injection optic.
7. Guide substrate / geometric folding / TIR propagation.
8. Extraction and 1D or 2D exit-pupil expansion.
9. Out-coupler / combiner and eye-box.
10. Eye pupil and retina; metrology camera/photometer observes the same measurement plane.

The physical image path is not “emitter + metasurface + waveguide”. Every stage contributes losses, aberrations, field limits, tolerance and heat.

## 2. Candidate branches
Keep parallel branches until a task and common eye-plane measurement protocol decide:
- Micro-OLED + relay + inspectable combiner/guide: practical non-laser reference path.
- MicroLED + relay + guide: high-radiance path; manufacturing/yield/interconnect and thermal integration are binding questions.
- LCoS/SLM + illumination + relay + guide: separates image modulation from light source; polarization and illumination management are required.
- Geometric/reflective array guide: potentially broadband and suitable for 1D/2D pupil expansion; edge stray light, ghosts, assembly precision and yield matter.
- Surface-relief grating guide: planar/thin, but wavelength/angle response, polarization, stray orders, rainbow artifacts and process tolerance matter.
- PVG input + SRG outcoupler: separate injection efficiency from pupil uniformity.
- VHG/stacked holographic: spectral selectivity and broadband coupling; material ageing and angular bandwidth require measurement.
- Metasurface/metagrating: phase, dispersion, polarization or coupling control; efficiency and manufacturing tolerances need proof.
- Freeform projector + 1D geometric guide: optical relay and asymmetric pupil matching are co-designed.
- Scanned/laser/PIC and OPA branches: advanced research only; scan-fault and source-exposure safety is independent.

First wearable breadboard is non-laser. Any laser or retinal-image branch requires an architecture-specific safety case and qualified review.

## 3. ODE measurements
Every metric declares measurand, coordinate system, measurement plane, aperture, spectrum, polarization, field angle, pupil coordinate, ambient, thermal condition, instrument calibration, uncertainty and raw-file hash:
- Horizontal/vertical/diagonal FOV.
- Local pixels per degree and MTF across field; raster addressability is not perceived resolution.
- Luminance/spectral radiance at eye plane, not source-panel “nits”.
- Optical efficiency with explicit numerator/denominator and collection aperture.
- 2D eye-box coverage/uniformity over x/y/z and eye pose.
- World transmission, ambient contrast, color error, distortion.
- Ghost/stray light, parasitic orders, rainbow artifacts and polarization response.
- Eye relief, exit pupil, focus behavior, pupil swim, motion-to-photon and photon-to-photon latency.
- Source power, total optical/system power, thermal drift, alignment repeatability and manufacturing variation.

Never compare nits, nits/lm, transmission and system optical efficiency without matching their definitions and conditions.

## 4. OIS architecture
Inward eye cameras, illumination and filters must be optimized with lens position, sensor pixel pitch, eyelid/eyelash occlusion, corneal glints, prescription reflections, sunlight, exposure and frame slip. Outward cameras and IMU have independent intrinsics, extrinsics, clock and calibration epochs. OIS emits calibrated observations with quality, covariance, capture time, frame ID and expiry; it does not decide what the user intends.

## 5. P0 physical optical experiment
Use a rigid non-laser source/relay/combiner breadboard, calibrated radiometer/spectrometer, pupil-position stage, angular stage, MTF targets, common trigger, high-speed camera/photodiode, temperature sensors, current/voltage measurement and independent source-disable. Map FOV and eye-box on a grid; measure spectral/luminance/transmission/MTF/ghost/stray light; repeat after reassembly and temperature perturbation. Preserve failed and negative runs.

## 6. Literature-informed design position
Research retains geometric-array, hybrid PVG/SRG, achromatic metasurface, stacked VHG, freeform+1D geometric, microLED/CMOS and PIC+LCoS paths. The publications demonstrate individual subsystems under different protocols, not one complete product. See docs/07_RESEARCH_REVIEW.md and the DOI-linked source register.

## 7. Evidence boundary
Analytic and ray screens are early filtering. RCWA/FMM is appropriate for periodic grating structures under its assumptions; FDTD is for finite/vector electromagnetic behavior where computationally justified; ray/freeform prescription and system-level pupil/eye models are separate tools. Calibrated physical measurements are still required. A 3D render is not diffraction physics, MTF evidence, eye-safety assessment or a manufacturable prescription.