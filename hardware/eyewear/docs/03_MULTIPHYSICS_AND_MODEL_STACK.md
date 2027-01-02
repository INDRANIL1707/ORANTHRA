# ORANTHRA Eyewear — Multi-Physics and Model Stack

## 1. Co-design state
The physical product is coupled across optical, mechanical, thermal, electrical, RF, temporal and human-factors domains. No single simulator answers all questions. Use a hierarchy with explicit exchange variables and evidence classes.

## 2. Physics/model tiers
- Analytical screens: FOV/PPD, étendue, pupil-capture diagnostic, grating momentum screen, timing-to-space and thermal RC.
- Geometric optics: source relay, freeform prescription, pupil mapping, distortion and tolerances.
- Wave optics: scalar angular-spectrum/Fourier propagation for appropriate fields.
- Periodic-vector electromagnetics: RCWA/FMM for grating/metasurface unit cells with convergence, polarization, material dispersion and diffraction-order accounting.
- Full-wave electromagnetics: FDTD where finite geometry/vector field behavior justifies the computational cost.
- System ODE model: source + modulator + relay + guide + pupil expansion + eye-box + eye pose; sweep wavelength, field, polarization, temperature and pupil.
- Thermo-mechanical: transient thermal network, then FEM/CFD and structural modal/deflection models with real boundary conditions.
- Electronics: driver/PMIC/AFE/camera/display SI/PI and analog/RF interference.
- Integrated HIL: real optics, sensors, timing, controller, safety and runtime.

## 3. Model families
1. Physics forward models predict physical response given parameters and boundary conditions.
2. Perception models map camera/IMU/audio/biosignal data into measurements/features with quality and uncertainty.
3. World/state models maintain time-indexed scene, motion, task and latent dynamics.
4. Interaction models produce typed evidence and intent hypotheses; they may abstain.
5. Predictive/planning models estimate candidate state evolution and consequences.
6. Robustness search models generate bounded stress cases for learned systems.
7. Control and safety logic is deterministic and separately reviewed; learned models do not own it.

NIRA, IIPE, SIE, ODE, OIS, WSM/RT-JEPA lineage and OS CommandAuthority are separate responsibilities connected through contracts. One confidence scalar must not collapse measurement quality, uncertainty, intent, user commitment, authorization and physical actuation.

## 4. Current Python reference models
The local package includes:
- pixels/degree and rectangular solid-angle screens;
- simplified étendue and uniform pupil-capture diagnostics;
- 1D grating tangential-momentum / TIR-region screen;
- equal-output sequential extraction with segment survival;
- single-node and multi-node transient thermal RC networks;
- thermal curvature and shallow beam-sag estimates;
- small-deflection Euler–Bernoulli cantilever response;
- deformation and timing-to-eye-plane registration screen;
- Jacobian covariance propagation retaining cross terms;
- typed semantic presentation assessment against provider capability, time validity and local interlock state;
- deterministic OIS/world-model perturbation scenario manifests.

The models are analytical / reduced-order. They are not ray-tracing, RCWA, FDTD, FEM/CFD, an optical prescription, measured hardware or safety qualification.

## 5. Coupling equations
Thermal curvature screen: kappa ≈ alpha * DeltaT_gradient / section_thickness.
Shallow-arc sag: delta ≈ kappa * L² / 8; end rotation ≈ kappa * L / 2.
Cantilever tip deflection: delta = F * L³ / (3 * E * I), with I = b * t³ / 12.
First-order eye-plane angular registration: theta ≈ lateral_shift / eye_relief + frame_rotation.
Timing-induced shift: delta_x ≈ v * delta_t; delta_theta ≈ omega * delta_t.
First-order covariance: Sigma_y = J * Sigma_x * Jᵀ. Preserve correlation terms.

These are sensitivity screens only. A real frame has joints, hinges, constraints, curvature, anisotropy, fit/contact forces and local thermal sources. Correlate against measured material properties and thermal/geometry tests before using for design freeze.

## 6. Surrogate/AI boundary
A learned surrogate may interpolate within a validated simulation/measurement domain and return uncertainty or OOD rejection. It cannot replace the source physics or physical acceptance. Inverse optimization must show Pareto frontiers and hard constraints; it cannot set raw source drive or override safety. Training on synthetic-only data is not a measured product result.