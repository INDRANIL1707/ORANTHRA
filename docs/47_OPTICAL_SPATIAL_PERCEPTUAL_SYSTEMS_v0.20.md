# Optical, spatial and perceptual systems v0.20.0

## Position

The full NEXUS optical programme continues under ORANTHRA. Eyewear remains a high-information endpoint and early consumer product path, but optical engineering is one peer subsystem in the reciprocal interaction environment.

Separate optical presentation, optical/ocular sensing, spatial perception and perceptual interaction. The optical engine converts a semantic presentation plan into a measured optical field while managing pupil/view geometry and reporting calibration and image-quality state.

## Competing optical families

| ID | Architecture | Candidate stack | Main unresolved question |
|---|---|---|---|
| OX-WG | transparent waveguide | microdisplay or laser/SLM, collimation, DOE/HOE/metasurface/volume-holographic couplers | FOV/2D eyebox/RGB uniformity/transmission/efficiency together |
| OX-HOLO | computational holography | SLM/LCoS, coherent or partially coherent source, CGH and eyepiece | physically accurate propagation and learned calibration at real-time latency |
| OX-RP | retinal/Maxwellian projection | controlled source, scan/phase, pupil tracking and safety | depth-of-field and compactness versus tracking/safety dependence |
| OX-MF | multi-plane/varifocal | switchable focal states, freeform/metasurface/holographic lens | depth/comfort benefit versus thickness, switching and calibration |
| OX-HYB | hybrid/foveated | peripheral microLED/microOLED plus foveal high-resolution path | gaze-conditioned power saving without visible discontinuity or lag |

Source choice—microLED, microOLED, LCoS, SLM, laser/PIC—is evaluated with drivers and full optical stack. A component is not a complete architecture.

## OX modules

OX-01 presentation planner; OX-02 source/image generator; OX-03 wavefront/projection; OX-04 transport/combiner; OX-05 pupil/focus manager; OX-06 safety/calibration; OX-07 metrology/telemetry.

The controller may consume gaze/pupil state, but tracking failure must not cause unsafe output or a broken interface. Learned models cannot directly drive safety-critical laser current or scan parameters.

## Constraints

Measure FOV, 2D eyebox, exit pupil, eye relief, luminance at eye, source radiance, efficiency, MTF/PSF across field and eyebox, wavefront error, distortion, colour/crosstalk, world transmission/haze, stray light, depth/focal states, mass, thickness, prescription envelope, alignment, power, thermal, calibration time, safety and manufacturing yield.

Étendue G=n²AΩ is a hard phase-space constraint. Compare full Pareto vectors, not FOV alone.

## Research anchors

The 2026 interwoven metasurface waveguide paper reports 30° FOV, 8×8 mm eyebox and 1.5 mm stack. SAWH combines a waveguide with a learned partially coherent propagation model and computational holography. End-to-end holographic near-eye work jointly optimizes hologram, eyepiece and component placement, with distinct configurations trading FOV against exit pupil. Retinal-projection and multifocal-plane research investigate pupil control and focal state but retain tracking, crosstalk, safety and manufacturing constraints.

All numeric results must be checked in the original paper and supplement before quantitative comparison. They are literature-reported, not ORANTHRA measurements.

## Spatial layer

Publish coordinate frames, covariance, calibration version, gaze-ray origin/direction/uncertainty, pupil state, world-lock/relocalization, depth/occlusion and event-time uncertainty. Reference transforms do not imply live VIO/SLAM drivers or a physical calibration rig.

## Data and code

There is no common dataset spanning FOV, eyebox, exit pupil, MTF/PSF, wavefront, luminance, colour, transmission, power, thermal and manufacturing tolerance for complete wearable optics. Build ORA-OPTICAL-01 on a calibrated bench.

Public repos: SAWH (MIT repo; verify bundled dependencies/data), Neural Holography (CC BY-NC; commercial license needed), Diffractsim, Meep (GPL-2.0), RCWA (MIT declared). OX experiments: grating screening with RCWA/FDTD, normalized architecture trade study, camera-in-loop pupil grid, alignment perturbation, foveated/gaze dropout, human comfort after ethics approval and measured optical/compute thermal budget.

Advance only if image-quality/eyebox/efficiency meet a stated use case, power/thermal close, calibration variation is tolerable, independent safety review exists and a reproducible bench dataset is captured.
