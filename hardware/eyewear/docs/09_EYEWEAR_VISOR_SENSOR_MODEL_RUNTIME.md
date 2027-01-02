# ORANTHRA Eyewear Visor — Sensor, Model and Runtime Co-Design

**Boundary:** the ORANTHRA eyewear visor is Node A, the physical optical/spatial endpoint. It is not a standalone AI assistant and does not own the complete OS or all intelligence computation.

## Product boundary

The engineering objective is not to maximize sensor count. It is to build a wearable whose observations are informative, calibrated, synchronized and trustworthy while mass, power, heat, comfort, privacy, repairability and cost remain bounded. The product is a distributed environment:

- Node A: eyewear transducers, OIS, ODE, IMU, local pose/display timing, local source interlock.
- Node B: EEG/EOG/sEMG or other body-worn acquisition, AFE/ADC, clock, contact/quality, secure identity and local buffering.
- Node C: compute reservoir for NIRA/IIPE/WSM, memory, model serving, planning and orchestration.
- Node D: PCs, phones, machines, robots, displays and external capabilities.

## Reference sensor architecture

Project Aria Gen 2 is useful as a public research-device reference, not a target BOM. Its official specification lists four CV cameras, RGB, two 400x400 IR eye cameras with eight IR LEDs per eye, seven spatial microphones, two IMUs, barometer, magnetometer, GNSS, ambient light/UV, PPG and contact microphone. Gaze is reported up to 90 Hz; IMU operation is typically 800 Hz and supports up to 1600 Hz. Every modality still has its own measurement function, clock, calibration and energy cost.

A crucial timing warning: Project Aria's WebRTC video timestamp can be host receive time because RTP does not carry the device capture timestamp. Offset conversion does not reverse network delay. The VRS recording format preserves true device capture timestamps. ORANTHRA must preserve this distinction in data ingestion and replay.

Sources:
- https://facebookresearch.github.io/projectaria_tools/gen2/technical-specs/device/hardware
- https://facebookresearch.github.io/projectaria_tools/gen2/ark/companion-app/recording

## Node A sensor domains

### World-facing
RGB/CV cameras, optional depth/proximity, IMU and ambient sensors. Contracts preserve intrinsics/distortion, exposure start/mid/end, rolling-shutter readout, frame counter, clock/epoch, capture time, crop/binning, gain/exposure, calibration ID, IMU axes, bias/scale, temperature and sample interval.

### Eye-facing OIS
Illumination, lens/filter, baffle, camera, mount datum, eye/CPF frame, calibration, feature estimator and validity monitor. Output can include pupil/iris/eyelid/corneal features, gaze ray, pupil diameter, blink/occlusion state, per-eye transform, covariance, capture time and quality. A LOST or UNOBSERVABLE state must be representable; never invent a confident gaze vector.

Model eye rotation versus frame translation/rotation/slippage, eyelid/eyelash occlusion, sunlight and saturation, lens/prescription reflections, pupil size, fit/IPD/nose-pad seating, remounting, frame deformation, pixel pitch and exposure.

### Audio / gesture / neural
Microphones, contact microphones, speakers, controls, IMU, EEG, EOG and sEMG are different physical channels. EEG/EOG/sEMG require different analog front-end and signal semantics. High-impedance biosignal acquisition should not share noisy return paths with switching display power, radio or high-speed digital merely to save one module.

## Model responsibilities and placement

| Model/engine | Typical placement | Output | Must not do |
|---|---|---|---|
| OIS perception | Node A fast path where budget permits; Node C refinement | calibrated gaze/eye features, quality, covariance and capture time | infer intent or authorize an action |
| World perception/VIO | local pose on A; richer scene on C | pose/map, frame, clock, covariance and tracking state | treat world pose as intent |
| NIRA | acquisition on B; inference B/C | modality-specific neural/somatic evidence and uncertainty | claim arbitrary thought decoding |
| IIPE | C by default; bounded fast subset only if measured | interaction hypotheses incl. NONE/ABSTAIN | issue raw actuator commands |
| WSM/RT-JEPA lineage | C/D; compact component on A only after profiling | predicted state distribution, horizon and provenance | replace measurements or policy |
| Prometheus/Athena and domain model portfolio | C/D through model-serving/capability interfaces | typed semantic result and evidence refs | act as hardware, sensor or OS kernel |
| Optical surrogate/inverse design | engineering workstation/cloud | candidate parameters, domain and uncertainty | replace physics or set raw source drive |
| CommandAuthority/interlock | deterministic OS/local hardware path | allow/limit/defer/suppress/safe-off and trace | be learned or bypassed |

## Runtime contracts

Every observation retains event/device/sensor IDs, modality, raw payload reference, native capture time, clock domain/epoch, sample/frame sequence, exposure semantics, arrival time separately, clock-map and uncertainty, calibration/frame/units, quality flags, provenance and firmware/software revision.

Every inference carries model/checkpoint hash, preprocessing hash, source events, time window, clock/calibration epoch, data lineage/license, confidence calibration, OOD/abstention and expiry. Acquisition quality, measurement uncertainty, model confidence, intent confidence, user commitment and permission are distinct state variables.

## Optical observability

A frame-mounted eye camera can confuse eye rotation with frame slip when the image changes are locally similar. Let x be physical state and y measured image features: delta-y ≈ J delta-x + noise, with J = dh/dx. If two columns of J are near-collinear after noise weighting, those states are poorly distinguishable. The local information matrix is F = JᵀR⁻¹J. Small eigenvalues reveal weakly observable state combinations at the chosen operating point.

The local package includes a synthetic Jacobian screen and notebook 06. It is not an eye-tracker model or a reproduction of published nanophotonic optics. Sun et al., SIGGRAPH Asia 2026, report 0.75° 3D gaze error at 480 MMACs and a 20-subject fabricated prototype; their project page reports 1.17° axial-slip error versus 2.02° for a hyperbolic-lens comparator. These are external paper results, not ORANTHRA measurements:
- https://cdl.ethz.ch/publications/efficient-nano-optical-eye-trackingfor-smart-glasses/
- https://princeton-computational-imaging.github.io/NanoEyeTracking/

## P0 tests

1. Controlled eye rotation and frame slip independently; compare pupil-center, glint/feature, stereo/multi-camera and optical-encoding alternatives.
2. Capture-time integrity against a hardware timing target; test VRS capture time versus network receive time.
3. Remount/temperature/hinge/calibration invalidation.
4. Held-out subject/session/fit/device/lighting validation.
5. Cross-modal interaction utility with gaze, voice, sEMG, movement, scene and context baselines.
6. Energy, false activation/hour, abstention, p50/p95/p99, calibration error and user effort.

No model is a universal intent oracle. Physical measurement design comes before adding model capacity.