# System Co-Design and Measurement of Adaptive Near-Eye Optical Engines

**Status:** architecture/research draft; physical results required before submission.

## Abstract

Near-eye displays are governed by coupled optical constraints, not a single headline field-of-view target. We propose a normalized trade study across transparent waveguide, computational holography, retinal/Maxwellian projection, multifocal/varifocal and hybrid foveated systems. The design vector includes FOV, 2D eyebox, exit pupil, eye relief, luminance, efficiency, MTF/PSF across field and pupil, distortion, colour, world transmission, focus, power, thermal, mass, thickness and manufacturing tolerance. We also define an adaptive optical controller coupled to gaze/pupil and task state, with independent calibration and safety boundaries. The contribution candidate is a reproducible complete-system measurement methodology; results require optical simulation and physical bench data.

## 1. Architectures

OX-WG: transparent DOE/HOE/metasurface/volume-holographic waveguide. OX-HOLO: SLM/LCoS and computational holography. OX-RP: retinal/Maxwellian projection with pupil management. OX-MF: multi-plane/varifocal optics. OX-HYB: peripheral microLED/microOLED plus gaze-conditioned foveal path. Source selection is coupled to driver, power and full optical stack.

## 2. Constraints

Étendue G=n²AΩ. Wider FOV and larger eyebox require phase-space management, not simply more source power. Measure FOV, eyebox, exit pupil, eye relief, MTF/PSF, wavefront error, distortion, colour/crosstalk, luminance, world transmission, stray light, focal range, mass, thickness, power, thermal, alignment, calibration and safety.

## 3. Controller

Runtime issues PresentationIR: content, target frame, depth, priority, deadline, interruption policy and scene constraints. OX returns OpticalPlan and emits OpticalControlIR only after calibration and safety checks. Telemetry returns actual image quality and calibration. Learned propagation models are tested on held-out pupil positions/devices against calibrated numerical models.

## 4. Research anchors and experiments

2026 interwoven metasurface waveguide reports a 30° FOV, 8×8 mm eyebox and 1.5 mm stack. SAWH combines waveguide and learned partially coherent propagation. End-to-end holographic near-eye work jointly optimizes hologram, eyepiece and positions while trading FOV against exit pupil. Retinal-projection and multifocal work investigate pupil and focal-state control. Values must be verified against primary papers and supplements; they are literature results, not ORANTHRA measurements.

Experiments: RCWA/FDTD spot checks; normalized five-family trade study; camera-in-loop pupil grid; alignment perturbation; foveation under gaze latency/dropout; approved comfort study; measured optical/compute/thermal co-budget. Simulation alone is not product qualification.
