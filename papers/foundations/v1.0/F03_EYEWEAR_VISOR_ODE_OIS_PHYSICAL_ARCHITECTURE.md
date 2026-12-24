# F03 — The ORANTHRA Eyewear Visor: ODE/OIS Physical Architecture and Multi-Physics Co-Design

**Series:** ORANTHRA Foundational Architecture Papers  
**Version:** 1.0-draft  
**Date:** 24 December 2026  
**Status:** physical architecture proposal; not a released prescription, fabricated product or safety qualification.

## Abstract

The ORANTHRA eyewear visor is the primary human-facing optical/spatial endpoint of a distributed human–world–compute platform. Its physical architecture cannot be reduced to a display module embedded in a glasses frame: the frame is a metrology structure that couples optical output, eye measurement, world sensing, mechanical fit, power, thermal behavior, timing and calibration. This paper specifies two distinct optical systems. The Optical Display Engine (ODE) generates and transports light from source and image modulation through relay, in-coupling, waveguide/pupil expansion and eye-box to the eye plane. The Optical Interaction Sensing system (OIS) measures the inward eye state and outward world state, emitting calibrated observations with time, frame, covariance and validity. They share physical datums, temperature, pose and calibration dependencies but have different measurands, failure modes and software authorities. The visor is Node A in a four-domain deployment model; body acquisition, compute reservoir and external ecosystem remain separate nodes. A local deterministic sensor-to-pose-to-late-latch-to-scanout path must continue to operate safely when remote intelligence is delayed or absent. We define subsystem contracts, candidate optical branches, multi-physics model hierarchy, calibration dependencies, P0 proof task and staged P0/P1/P2 product progression. The candidate optical directions remain open until a common eye-plane measurement protocol and calibrated bench data discriminate them. The paper makes no claim of an ORANTHRA optical performance result, eye-safety qualification or fabrication readiness.

## 1. Physical product boundary

The eyewear visor is **Node A**, not the whole ORANTHRA system. The distributed physical domains are:

| Node | Domain | Principal responsibility |
|---|---|---|
| A | Eyewear visor | ODE output, OIS capture, local timing/pose, deterministic presentation path, watchdog and independent source-disable |
| B | Body-worn modules | EEG/EOG/sEMG or other modality-specific acquisition, AFE/ADC, clock, quality, secure identity, buffering and haptics |
| C | Compute reservoir | NIRA/IIPE/KEI/WSM inference, world/task state, memory, application runtime and orchestration |
| D | External ecosystem | PCs, phones, workstations, displays, machines, robots and permissioned service providers |

Nodes are deployment domains, not a mandatory four-device bundle. Some compute may migrate between domains only if measured workload, latency, bandwidth, power, thermal, privacy and failure contracts remain satisfied.

### 1.1 Node A mechanical structure

The visor frame is not merely a carrier. It is the shared metrology reference for:

- optical guide/combiner and source alignment;
- camera-to-eye and camera-to-frame extrinsics;
- eye-facing illumination and sensor positions;
- world-camera and IMU alignment;
- hinge state, temple flex and connector routing;
- nose-pad, bridge and prescription lens repeatability;
- source/driver, radio and compute thermal paths;
- calibration targets, service features and module identity.

A change in fit, hinge angle, remounting, lens prescription, temperature or frame deformation may invalidate some—but not necessarily all—calibrations. The dependency graph must name which transforms depend on which mechanical or optical datum.

## 2. Separate optical engines

### 2.1 ODE — outgoing optical presentation

ODE begins at the electrical source/driver boundary and ends at the measured eye-plane output. Its functional chain is:

1. Source/illumination: micro-OLED, microLED, LCoS illumination or a research photonic source.
2. Driver and spectral/power stabilization.
3. Image modulation: emissive raster, LCoS/SLM, scanning or holographic phase/amplitude modulation.
4. Optical conditioning: collimation, pupil formation, relay/freeform optics, polarization conditioning and beam shaping.
5. Optional deterministic steering or phase control within qualified limits.
6. In-coupler/injection structure.
7. Guide substrate and propagation: geometric folding, total internal reflection or another defined transport mechanism.
8. Extraction and one- or two-dimensional exit-pupil expansion.
9. Out-coupler/combiner and eye-box formation.
10. Eye pupil/eye plane and associated optical metrology.

Source, image modulator, beam steering and guide are distinct functions even where a supplier packages them together. Every stage adds optical loss, aberration, tolerance, ghost paths, stray light, power or heat.

### 2.2 OIS — Optical Interaction Sensing: inward eye and outward world measurement

OIS (Optical Interaction Sensing) is an input/measurement system. It includes:

- eye-facing camera(s), illumination, filters, baffles and mounts;
- pupil, iris, eyelid and corneal-feature estimators;
- gaze ray/vector and covariance;
- blink, occlusion, LOST and UNOBSERVABLE states;
- outward mono/stereo cameras, optional depth/proximity and ambient sensors;
- IMU and the frame/world transform chain;
- exposure timing, native counters, clock and calibration identity.

OIS emits calibrated observations. It does not infer global intent, grant authority or decide whether the user has committed to an operation. A gaze target can be a referent hypothesis, not consent.

### 2.3 Shared dependencies do not imply shared responsibility

ODE and OIS share:
- mechanical datums and the eye/visor pose relationship;
- thermal and flex state;
- common time/epoch registry;
- calibration dependency graph;
- fit/IPD/nose-pad and remounting state.

They do not share a single performance metric. ODE is evaluated by the optical image and its physical quality. OIS is evaluated by the quality, uncertainty and validity of eye/world measurements. ODE cannot certify OIS gaze accuracy; OIS gaze confidence cannot repair invalid ODE optics.

## 3. ODE architecture candidates

Do not select a waveguide family from a headline FOV, source brightness or rendering image alone. Retain competing candidates through a common source-to-eye-plane measurement protocol.

| Candidate | Functional arrangement | Important trade-offs/questions |
|---|---|---|
| Micro-OLED + relay + inspectable combiner/guide | emissive panel, relay/freeform and a measurable combiner | practical non-laser reference path; radiance, thermal load, source volume, transmission and pupil matching |
| MicroLED + relay + guide | high-radiance emissive source integrated with relay and guide | efficiency, manufacturing yield, driver/interconnect, thermal density and lifetime |
| LCoS/SLM + illumination + relay + guide | separate source and image modulator | polarization, illumination uniformity, speckle/coherence where applicable, optical volume and power |
| Geometric/reflective array guide | reflective or geometrically folded pupil expansion | potentially broadband; ghosts, edge stray light, assembly precision, thickness and yield |
| Surface-relief grating (SRG) guide | diffractive in-coupler/guide/out-coupler | wavelength/angle response, polarization, parasitic orders, rainbow artifacts and process tolerance |
| PVG input with SRG out-coupler | separate input coupling and output extraction | independent efficiency and pupil uniformity optimization; spectral and polarization dependence |
| Volume holographic/stacked VHG | volume gratings and possibly stacked layers | spectral selectivity, angular bandwidth, material ageing and alignment |
| Metasurface/metagrating guide | spatially varying phase/dispersion/coupling structures | degrees of freedom, efficiency, polarization, dispersion, fabrication tolerance and area scaling |
| Freeform projector with geometric guide | non-rotational relay plus guide transport | asymmetric pupil matching, source packaging and tolerance stack |
| Scanned/PIC/OPA branch | scanning or integrated photonic generation/steering | advanced research only; scan-fault handling and independent source-exposure safety case |

The initial wearable breadboard should use a non-laser source unless a separate architecture-specific laser/retinal-projection safety case is reviewed and accepted. Laser/PIC/OPA routes are not assumed to be the first manufacturable solution.

### 3.1 Current external research anchor

Yun et al. report a dual-layer interwoven metasurface waveguide prototype with a 30° field of view, 8 × 8 mm² two-dimensional eyebox and a 1.5 mm stack, with reported average luminance efficiency of 1,938 nits lm⁻¹ and a maximum of 4,225 nits lm⁻¹. This is a published external prototype and literature anchor, not an ORANTHRA measurement or a complete product prescription. Its protocol, spectral conditions, pupil coordinates, source and measurement definitions must be examined before direct comparison.

The result illustrates that spatially varying metasurface structures can introduce multiple grating vectors and additional light-routing degrees of freedom. It does not remove the need to account for étendue, pupil expansion, polarization, stray orders, materials, efficiency, color, tolerance, thermal and assembly.

## 4. ODE measurands and optical budget

Every optical number requires a declared measurand, coordinate system, measurement plane, aperture, spectrum, polarization, field angle, pupil coordinate, ambient, thermal condition, calibration and uncertainty.

The measurement set includes:

- horizontal, vertical and diagonal FOV;
- local pixels per degree and field-dependent MTF/PSF;
- luminance and spectral radiance at the eye plane, not panel marketing brightness;
- optical efficiency with explicit numerator, denominator and collection aperture;
- two-dimensional eye-box coverage and uniformity over x/y/z and eye pose;
- world transmission, ambient contrast, color error and distortion;
- ghost images, stray light, parasitic diffraction orders and rainbow artifacts;
- eye relief, exit pupil, focus behavior, pupil swim and motion-to-photon latency;
- electrical source power, total optical/system power and thermal drift;
- assembly, remounting and manufacturing variation.

The optical phase-space constraint is summarized by étendue:

\[
G=n^2 A\Omega,
\]

where \(n\) is refractive index, \(A\) is an area measure and \(\Omega\) is a solid angle under the chosen convention. A wider FOV and larger eyebox require redistribution of optical phase space; simply increasing source power cannot remove all constraints. Any numerical budget must state the precise entrance/exit planes and included losses.

Do not compare panel nits, eye-plane radiance, nits/lm, optical transmission and system efficiency unless their measurement definitions and conditions match.

## 5. OIS observability and calibration

### 5.1 Eye-state observability

Eye-camera image change may be caused by eye rotation, frame translation, frame rotation, slip, eyelid occlusion, illumination change, pupil change or remounting. Let \(x\) denote relevant physical state and \(y=h(x)+n\) observed image features. Near an operating point:

\[
\Delta y \approx J\Delta x+n,\qquad J=\frac{\partial h}{\partial x}.
\]

For measurement covariance \(R\), the local information matrix is:

\[
F=J^\top R^{-1}J.
\]

Small eigenvalues or nearly collinear columns of the noise-whitened Jacobian indicate combinations of physical state that are weakly observable. The correct response may be another camera/feature, additional frame/fit sensing, a calibration routine, an uncertainty increase or an UNOBSERVABLE status. More model capacity does not create missing measurement information.

Recent SIGGRAPH Asia 2026 work makes this observability issue concrete. Sun et al. jointly co-design a nanophotonic metasurface, sensor sampling and reconstruction network to separate eye rotation from eyewear slippage optically. Their fabricated benchtop prototype was evaluated with 20 subjects and motorized slippage stages; the authors report 1.17° mean gaze error under axial slippage versus 2.02° for a hyperbolic-lens baseline, and 0.52 mm versus 0.95 mm slippage MAE. These are external research results, not ORANTHRA performance. They show that the optical measurement function itself can encode information that a downstream network otherwise cannot recover reliably.

Zheng et al. report a complementary task-driven optical sensing prototype: a microlens/mask encoder, a 4×4 phototransistor array and a lightweight decoder, with a reported 3.4 ms sensing-to-inference latency. The paper is a useful OIS architecture comparator because it trades full-image acquisition for a compact task-specific optical measurement. Its latency definition and task/accuracy envelope differ from other gaze systems; it must not be compared as a direct apples-to-apples speed claim without the full protocol.

### 5.2 Calibration graph

Calibration records include:
- source/destination frames and units;
- intrinsics/distortion and camera model;
- eye/visor/frame/world transforms;
- IMU alignment and bias/scale;
- source/guide/combiner/eye-plane datums;
- time offset, drift and residual uncertainty;
- thermal and mechanical validity ranges;
- software/firmware/configuration version;
- parent calibration IDs and invalidation triggers.

A calibration dependency graph allows selective invalidation. For example, a remount may invalidate eye-to-frame alignment without invalidating an independent camera intrinsic calibration. A thermal excursion may invalidate guide-to-eye or frame-to-camera transforms only if its measured or modeled sensitivity crosses the approved condition.

## 6. Local deterministic path and safety boundary

Node A retains the following local critical path:

**camera/IMU capture → native time and epoch → calibration validity → image/pose processing → short-horizon pose and covariance → late-latch/compositor → display timing/scanout → optical output.**

It must not block on remote inference, a phone connection, long-horizon reasoning or model availability. Heavy perception and planning may live on Node C when measured budgets permit.

The local path may consume typed presentation semantics from the Interaction Compiler/KEI, but the display provider checks:
- request identity/version and expiry;
- target frame and anchor mode;
- report freshness and optical quality;
- current calibration;
- pose timestamp, epoch, frame and covariance/error bound;
- scanout deadline and declared fallback;
- interlock state.

The HAA-0.3 presentation-admission reference is deterministic software. It does not enable a source, write low-level driver registers, prove scanout feasibility or measure optical quality. The physical source-enable and safe-off path must use an independently reviewed interlock/watchdog. Learned models cannot issue raw source current, scan waveform or arbitrary optical phase.

## 7. Multi-physics model hierarchy

No single simulator is sufficient. The proposed co-design ladder is:

1. **Analytical screens:** FOV/PPD, étendue, pupil capture, grating momentum/TIR region, timing-to-space and lumped thermal models.
2. **Geometric optics:** source relay, freeform prescription, pupil mapping, distortion, tolerances and eye model.
3. **Wave optics:** Fourier/angular-spectrum propagation where the field assumptions justify it.
4. **Periodic vector electromagnetics:** RCWA/FMM for periodic gratings/metasurface cells with convergence, polarization, material dispersion and diffraction-order accounting.
5. **Finite full-wave electromagnetics:** FDTD where finite/vector field behavior justifies its computational cost.
6. **System optical model:** source, modulator, relay, guide, pupil expansion, eye-box and eye pose across wavelength, field, polarization and temperature.
7. **Thermo-mechanical:** transient thermal network followed by FEM/CFD, structural deflection, contact and modal analysis with realistic boundary conditions.
8. **Electronics:** display driver, PMIC, AFE, camera, RF and high-speed signal/power integrity.
9. **Hardware-in-the-loop:** actual optics, sensors, clocks, controller, source gate and runtime.

Current visor branch records include analytical/reduced-order models for pixels-per-degree, étendue, pupil-capture diagnostics, grating momentum, thermal RC, beam sag, timing-to-eye-plane registration and Jacobian covariance. Those models are sensitivity screens. They are not RCWA/FDTD, a full optical prescription, a calibrated digital twin or a safety qualification. A Blender scene is geometry/visualization, not diffraction physics.

A learned surrogate may interpolate only inside a validated domain and must report uncertainty/out-of-domain status. It cannot replace physical optics or safety interlocks.

## 8. P0/P1/P2 engineering progression

### P0 — calibrated non-human bench

Use a rigid, inspectable, non-laser source/relay/combiner breadboard; calibrated radiometer/spectrometer; angular and pupil-position stages; MTF targets; common trigger; photodiode/high-speed camera; current/voltage and temperature measurement; independent source-disable; and an artificial pupil/eye-plane fixture.

Map FOV and eye-box on a declared grid. Measure spectral/luminance/transmission/MTF/ghost/stray-light metrics. Repeat after reassembly and thermal perturbation. Preserve raw data, failed runs and instrument assurance records.

### P1 — host-assisted monocular engineering mule

Integrate one optical channel, one selected OIS path and local deterministic pose/display timing. Heavy models, battery and compute can remain external. Test fit, cable/flex, thermal drift, latency, calibration invalidation, source gating and serviceability.

### P2 — binocular spatial system

Proceed only after P0/P1 optical, spatial, power, thermal, mass, comfort, reliability, safety and manufacturability gates are closed. Binocular design introduces inter-eye alignment, differential calibration, binocular disparity, occlusion and increased power/thermal burden.

This is a risk-reduction sequence, not a specification freeze or approval to operate near a human eye.

## 9. P0 integrated proof candidate

The first system-level task is a world-registered reticle over a controlled target while a rigid headform/device fixture follows a measured angular or six-degree-of-freedom trajectory, viewed through an artificial eye/pupil fixture.

- C0: fixed head-/screen-locked reticle baseline.
- C1: world-registered reticle using camera/IMU pose and local late-latching.
- C2: injected stale pose, clock reset, calibration invalidation, optical-state fault and interlock condition.

Metrics include target-relative angular registration error, capture-to-photon distribution, pose age, event-time uncertainty, dropout, invalidation correctness, power/thermal state and reassembly drift. Numeric thresholds and sample counts remain owner-approved dependencies. Virtual/executable proof and direct physical bench proof are separate levels; the current decomposition is provisional until the original user-defined formulation is recovered and confirmed.

## 10. Open engineering questions

1. Which ODE branch wins under a common eye-plane protocol rather than incomparable vendor metrics?
2. Which source/guide/material stack is compatible with yield, transmission, prescription integration and thermal limits?
3. Which OIS feature set can distinguish eye rotation from frame slip across fit, lighting and remounting?
4. What minimum Node A compute is required for stable local pose and late-latch?
5. What should be local hardware interlock versus deterministic software admission?
6. Which calibration edges invalidate after temperature, hinge cycle, impact or remounting?
7. What optical/thermal/power constraints bind first at P0 and P1?
8. What measurable performance advantage, if any, does an adaptive optical controller provide over a static or simpler controller?

## 11. Limitations and current maturity

The eyewear PR #34 is an open draft and not merged. Its local package reports Python tests, schema checks, executed notebooks and an OpenSCAD geometry check; those are authoring/model evidence, not direct optical performance. The local package records a watertight conceptual mesh and imported STEP assembly checks; neither is a fit-validated or fabrication-ready prescription. No executed RCWA/FDTD, full optical ray prescription, Blender physics/thermal run, FEM/CFD, HIL, P0 physical measurement, human study or eye-safety qualification is claimed in the reviewed state.

The first wearable breadboard should use non-laser optics. Any laser/retinal branch requires a separate optical-safety case and qualified independent review.

## References and source anchors

1. Yun, J.-G. et al. “Metasurface waveguides for all-day augmented reality glasses.” Nature 659, 640–646 (2026). DOI: https://doi.org/10.1038/s41586-026-11277-x. Published 11 November 2026.
2. Sun, J. et al. “Efficient Nano-Optical Eye Tracking for Smart Glasses.” SIGGRAPH Asia 2026. Official project/results page: https://princeton-computational-imaging.github.io/NanoEyeTracking/.
3. Zheng, Y. et al. “Low Latency Gaze Tracking via Latent Optical Sensing.” SIGGRAPH Asia 2026. arXiv:2605.17990. https://arxiv.org/abs/2605.17990.
4. ORANTHRA, hardware/eyewear/docs/01_EYEWEAR_VISOR_PHYSICAL_ARCHITECTURE.md.
5. ORANTHRA, hardware/eyewear/docs/02_OPTICAL_ENGINE_ARCHITECTURE.md.
6. ORANTHRA, hardware/eyewear/docs/03_MULTIPHYSICS_AND_MODEL_STACK.md.
7. ORANTHRA, hardware/eyewear/docs/08_EVIDENCE_AND_TOOLCHAIN.md.
8. ORANTHRA, hardware/eyewear/docs/09_EYEWEAR_VISOR_SENSOR_MODEL_RUNTIME.md.
9. ORANTHRA, hardware/eyewear/docs/10_OPTICAL_RESEARCH_DECISION_MATRIX.md and docs/11_SENSORIUM_ODE_CONTRACT_MAPPING.md on the visor branch.
10. ORANTHRA, hardware/HAA-0.3/docs/interfaces/OPTICAL_PRESENTATION_ADMISSION_REFERENCE.md and docs/verification/P0_WORLD_REGISTERED_INTERACTION_PROOF_v0.7.md on the HAA-0.3 branch.
