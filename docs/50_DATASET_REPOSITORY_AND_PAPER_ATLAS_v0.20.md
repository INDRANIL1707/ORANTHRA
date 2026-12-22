# ORANTHRA evidence atlas v0.20

The machine-readable catalog is datasets/catalog_v0.20.json. It records source/version, modality, task, cohort, license and caveat. It is a discovery register, not blanket permission to use data.

## Neural/speech priorities
- NEMAR nm001812 v1.0.2: 15 participants, 64-channel EEG, ~21 hours, five overt/imagined commands; CC BY 4.0. Current NEMAR BIDS conversion lacks trial events.tsv; recover upstream FIF annotations before label construction.
- NEMAR nm001794 v1.0.2: 31 participants, 14 channels at 128 Hz, envisioned digits/letters; CC BY 4.0.
- NEMAR nm000257 v1.0.3: six participants, three imagined short words, one session; NEMAR field is other-open, inspect exact terms before training/redistribution.
- NEMAR nm001437 v1.0.0: 20 participants, six-channel facial/submental sEMG, five sessions, 100 silent-articulation words; 2,048 Hz acquired and 512 Hz processed; CC BY 4.0. This is neuromotor silent articulation, not EEG imagined speech.
- NEMAR on007808: three participants, ~1.54 TB, 128-channel EEG and listening/covert listening/speech tasks; NEMAR v1.0.0 CC0. Selectively download.
- NEMAR nm001012 and VocalMind nm000251: single-participant invasive sEEG clinical references only.

## Somatic priorities
- Meta emg2pose: 193 participants, ~370 h, 2 kHz sEMG aligned to hand joint angles; dataset CC BY-NC-SA 4.0, so no commercial training absent separate permission.
- NinaPro: ten databases across sEMG, kinematics, inertial and force; pin/licence each DB individually.
- MUniverse nm000165/nm000155: HD-sEMG and motor-unit/force ground-truth references; current NEMAR records list CC0 BY 4.0.
- emgforge: MIT first-principles forward model for tissue/volume conductor/lead field/SFAP/MUAP/HD-sEMG; synthetic forward data are not human recordings.
- Sgambato A-mode ultrasound bracelet: paper and Zenodo example dataset need separate access/license checks.
- WULPUS A-mode ultrasound: reported low latency/energy hand tracking; general public raw dataset release not verified.
- Optomyography 2026: 50-channel wrist sensor and small feasibility study; raw participant data confidential, OSF supplements are not general training data.

## Gaze and world data
GazeBase: 322 participants, 12,334 recordings, 1 kHz EyeLink and 37-month longitudinal design; good for drift but not eyewear-camera transfer. ETH-XGaze (110 participants) is CC BY-NC-SA. GazeCapture (1,450+ users) is research-only. OpenEDS requires access terms. Ego4D and Ego-Exo4D require access agreements and do not imply commercial training rights.

## Optical repositories and data gap
SAWH (MIT repo) provides computational waveguide holography; Neural Holography (CC BY-NC) provides camera-in-loop optimization; Diffractsim supports scalar propagation; Meep is GPL-2.0 FDTD; RCWA is MIT-declared. There is no common public dataset spanning wearable FOV, 2D eyebox, MTF/PSF, wavefront, luminance, colour, transmission, power, thermal and manufacturing tolerance. Create ORA-OPTICAL-01 on a calibrated bench.

## Company/platform baselines
Meta's generic neuromotor interface is a strong population-scale sEMG baseline. Meta Wearables Device Access Toolkit exposes camera/microphone/audio/motion paths and a mock-device workflow. Android XR already supports gaze+pinch, hand poke/raycast, controllers and mouse. ORANTHRA must differentiate through task continuity, evidence provenance, authority and cross-surface orchestration—not a modality checklist.

## Synchronization
LSL/XDF supports clock-aware research acquisition and offline correction. Instrument/driver latency is not necessarily corrected. Use a common-event or hardware loopback experiment to characterize physical timing.

## Ingestion policy
Pin exact version; fetch license, access/consent and source paper; confirm intended use; checksum files; inspect channels/units/event timing; use participant/session/stimulus grouped splits; keep raw data and checkpoints out of Git. Unknown license blocks ingestion.
