# ORANTHRA Wearable Data, Model and Robustness Stack

## 1. Dataset adapter contract
A dataset is a virtual sensor, not just a training file. Each replay adapter preserves source identity, modality, sample/event index, capture time, clock ID/epoch, uncertainty, calibration, frame/units, channel/sample rate, quality and provenance. Missing metadata remains UNKNOWN/UNVERIFIED. Splits must match the generalization claim: subject, session/day, device, placement, scene or time block.

## 2. Candidate datasets
- Project Aria VRS: synchronized world/eye camera, IMU, audio and derived perception streams where present. Retain sensor-specific timestamp and calibration semantics.
- Project Aria Gen2 Neural Band VRS: where recording contains it, EMG subsamples and inertial data; this is peripheral neuromotor sensing, not cortical EEG.
- OpenEDS 2019/2020: eye-region segmentation and temporal evaluation; access and conditions are dataset-specific.
- GazeCapture/iTracker: mobile front-camera gaze baseline and out-of-domain comparison, not near-eye optical calibration.
- Ego4D: egocentric world/activity context; not calibrated ODE bench data.
- ORANTHRA internal ODE coupons: required for true waveguide/eye-box/luminance/MTF/thermal/ghost measurements.
- ORANTHRA internal OIS pilot: consented eye/world/IMU streams with fit, calibration and clock metadata.

## 3. Model families
ODE physics forward model; OIS eye segmentation/gaze and world-camera perception; VIO/SLAM; NIRA modality-specific neural/somatic reconstruction; IIPE multimodal interaction hypotheses; WSM/RT-JEPA world-state prediction; compute placement; optical surrogate/inverse optimizer; deterministic controller and interlock. Each learned output has model/checkpoint hash, preprocessing hash, source events, temporal horizon, calibration, uncertainty, quality, abstention and expiry. Model confidence is not authority.

## 4. IGAS identification
The located IGAS is “Imagination-Guided Automated Attack Search for World Models”, arXiv:2612.12801 (8 Dec 2026). It uses architecture-aware perturbation targets, imagined candidate screening and evaluation in real environments. ORANTHRA can adapt the search pattern for OIS/world-state/IIPE: bound physically meaningful changes (illumination, partial occlusion, blur, frame dropout, time jitter, calibration drift, scene shift), screen cases, deterministically replay survivors and promote high-risk conditions to higher-fidelity simulation/bench/HIL. IGAS is not an optical solver or waveguide model.

## 5. PyGAS identification
The located Berkeley/GASNet PyGAS documentation describes a Python extension built around SPMD and Partitioned Global Address Space. It is a historical parallel/distributed-memory interface, not a current photonics, waveguide or CAD model. Do not add it to ODE because of name similarity. Any alternate PyGAS must be identified by exact repository or paper before adoption.

## 6. Model evaluation
Use matched conventional-input baselines; held-out people/sessions/devices/placements/scenes as appropriate; calibration and OOD tests; task completion, false activation/hour, abstention, error, latency distribution, energy/task and recovery metrics. Synthetic scenario generation is a test specification until an actual model is evaluated.