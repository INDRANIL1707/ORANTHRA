# ORANTHRA research data registry

The machine-readable source is datasets/catalog_v0.20.json. It contains candidate dataset IDs, versions, modalities, cohorts, tasks, access and license caveats. It is a discovery register, not blanket permission.

## First P0 experiments

1. NEMAR nm001812: overt-to-imagined fixed-command baseline. Recover event timing from upstream FIF because the current BIDS conversion lacks per-trial events.tsv.
2. NEMAR nm001794: envisioned symbols, participant-held-out decoding.
3. NEMAR nm000257: short-word imagery baseline; inspect other-open terms.
4. NEMAR nm001437: facial/submental sEMG silent articulation and cross-session drift.
5. emg2pose/NinaPro: sEMG-to-pose and motor baseline; dataset license separate from code.

## Ingestion procedure

Fetch exact version, data card, BIDS sidecars, paper, access and license. Confirm intended purpose (review, research, model training, redistribution or commercial training). Inspect channel map, units, sample rate, event annotations and provenance. Define participant/session/task/stimulus grouped splits before windowing. Preserve null intervals and report FAR/hour. Checksum files. Keep participant raw data and model checkpoints outside Git.

## ORANTHRA data to create

ORA-NEURAL-01: calibrated receiver/montage/AFE and repeated sessions.  
ORA-SOMATIC-01: sEMG+IMU plus one complementary sensor and continuous kinematic ground truth.  
ORA-OPTICAL-01: physical bench captures over RGB/field/eyebox/pupil/alignment with MTF/PSF, wavefront, photometry, power and thermal.  
ORA-SPATIAL-01: calibrated camera/IMU/gaze/scene with transforms and ground truth.  
ORA-INTERACTION-01: matched tasks across visual/audio/haptic/conventional/adaptive policies.  
ORA-RUNTIME-01: multi-device handoff, clock, transport and recovery traces.

Every participant collection requires consent, ethics where applicable, retention/deletion rules, bystander handling, access controls and purpose-specific commercial rights review.

## Critical licence rules

Code, model weights and datasets may have different terms. CC BY-NC and CC BY-NC-SA are not default commercial-training licences. Unknown terms block ingestion. A public paper or repo does not automatically grant commercial training rights.
