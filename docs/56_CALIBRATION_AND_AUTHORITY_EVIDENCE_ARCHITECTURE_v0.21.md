# Calibration, evidence and command-authority architecture v0.21

**Status:** proposed L0 interface and verification vocabulary; no calibration has been performed on ORANTHRA hardware.

## Principle

Calibration is a typed lineage of reference traceability, physical channel transfer, clock/geometry registration, model uncertainty, bounded user adaptation and environmental revalidation. It is not a single confidence score and not a command-permission level. A higher calibration level cannot repair a missing lower-level traceability chain.

Use the shared taxonomy from the ORANTHRA Hardware R&D v0.5 baseline:

| Level | Meaning | Example evidence | Invalidates or supersedes |
|---|---|---|---|
| CAL-C0 | reference instrument and traceability | calibration certificates, reference procedures, environmental metadata | certificate expiry, reference damage, traceability lapse |
| CAL-C1 | physical channel transfer | AFE gain/offset/noise/bandwidth, microphone transfer, optical transfer, sensor linearity | board/AFE/source/transducer/geometry/firmware change |
| CAL-C2 | cross-system time and geometry | clock offset/drift/covariance, sample-counter relation, camera/IMU/eye/display extrinsics | clock reset, remount, camera/display move, re-donning, epoch discontinuity |
| CAL-C3 | model uncertainty/probability | held-out reliability, selective risk, false activations, uncertainty coverage | model/preprocess/label/split change or distribution shift |
| CAL-C4 | user/task adaptation | bounded per-user decoder/policy calibration with consent and rollback | user change, task/vocabulary change, adaptation expiry or drift |
| CAL-C5 | environmental revalidation | temperature, humidity, ambient light, EMI, sweat, vibration and ageing envelope | operation outside qualified domain or declared drift trigger |

The exact order does not imply that all systems use every level. Records identify both level and calibration kind.

## Command authority is a separate namespace

The hardware workstream reserves CMD-C0–CMD-C3 for command-authority assurance. They must not be reused as calibration levels or inferred from CAL-C0–C5. The definitions of the individual CMD levels must be taken from the dedicated command-to-hardware contract before they are implemented; this document deliberately does not invent them.

## Common calibration record

Every immutable record identifies calibration ID/kind/level; instrument IDs and traceability; device, serial, board, firmware, config and geometry hashes; measurand and SI units; validity domain; method and procedure version; coefficients; covariance; uncertainty components and correlations; raw parent hashes; created/verified times; reviewer role; status; expiry; invalidation triggers; and supersession links.

For a locally differentiable transfer y=f(x), first-order uncertainty propagation is:

\[
u_y^2 = J_f \Sigma_x J_f^T.\]

Retain correlation/covariance terms. Root-sum-square of independent variances is invalid when inputs are correlated. Use Monte Carlo or interval methods where nonlinearities, clipping, thresholding or non-Gaussian tails make the local approximation unreliable. Report the regime in which a linearization is valid.

## Engine-specific calibration chains

- **AIE:** acoustic calibrator/reference source → microphone frequency/sensitivity/phase → ADC sample clock and channel alignment → VAD/ASR probability and null calibration → bounded speaker/task adaptation → ambient noise, wind, occlusion, temperature and mounting revalidation.
- **NIRA/BCI:** electrical calibrator and impedance standards → electrode/AFE gain/noise/CMRR/anti-alias/ADC transfer → per-channel clock/sample index and montage geometry → held-out decoder probability, sequence error and false-activation/hour calibration → consented per-user/task adaptation → re-donning, sweat, skin/contact, motion, temperature, charging and EMI revalidation.
- **SIN/GIE:** force/motion references → sEMG/IMU/strain/ultrasound/optical sensor transfer → sensor-to-limb/world transform and clock alignment → gesture/somatic state confidence and null calibration → per-user baseline/gesture adaptation → strap tension, remount, fatigue, sweat, vibration and temperature revalidation.
- **OIS/SIE:** calibrated eye/geometry targets → camera/lens/pupil/gaze transfer and IMU/camera channel response → eye-camera-display-world transform plus covariance and time skew → gaze/pose uncertainty calibration → bounded user and task calibration → remounting, ambient illumination, temperature, movement and drift revalidation.
- **ODE:** photometric/radiometric references → source/driver/waveguide transmission, spectral response, pupil uniformity and transfer → exit-pupil/eyebox/display-to-eye geometry → perceptual/image-quality model calibration → user IPD/eye-relief and task configuration → ambient light, temperature, alignment, ageing and contamination revalidation.
- **Connectivity/KSOI:** time-reference and link instruments → PHY/queue/throughput/latency/jitter/packet-error measurement → multi-device clock/epoch association → deadline/resource-estimator calibration → workload profile → congestion, topology, thermal and firmware revalidation.

## Evidence classes and records

Keep evidence class distinct from verification state: analytic estimate, synthetic fixture, simulated result, imported/public data, measured bench, measured user/pilot, derived result and independently replicated result. A schema-valid record is not automatically a traceable measurement. A test passing on generated samples validates software plumbing only.

Every calibration/experiment bundle links its source data digest, raw-to-derived transform chain, code commit, environment/tool versions, device/firmware/configuration, instrument certificates, acceptance tolerance, covariance, exclusions and exact reproduction command.

## Acceptance gate

L0 may freeze only after the owner approves field names, units, frame and time conventions, record identity, evidence vocabulary and authority separation. L1 channel budgets remain open until a single task and form factor are approved. L2 hardware parts and physical topology remain open until the virtual model is correlated with calibrated bench measurements.
