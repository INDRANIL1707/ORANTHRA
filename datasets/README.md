# ORANTHRA research data registry

The machine-readable source is datasets/catalog_v0.20.json. It contains candidate dataset IDs, versions, modalities, cohorts, tasks, access and license caveats. It is a discovery register, not blanket permission.

## v0.28 controlled collection and audit

- [ORA-INTERACTION-01 protocol](ORA_INTERACTION_01_PROTOCOL_v0.1.md) defines task arms, labels, synchronization, annotation, consent and split policy.
- [NIRA real-data audit](../docs/70_NIRA_REAL_DATA_PIPELINE_AND_DATASET_AUDIT_v0.28.md) records current release facts and exact file/event preflight requirements.
- The executable BIDS preflight is [training/nira/bids_audit.py](../training/nira/bids_audit.py). It reports metadata/event availability; it does not establish legal permission or validate trigger timing.

## First P0 experiments

1. NEMAR nm001812 v1.0.2: overt-to-imagined fixed-command EEG candidate; 15 participants, 64 EEG channels, approximately 9.46 GB, CC BY 4.0, published 22 December 2026. Use the pinned tree at https://data.nemar.org/nm001812/v1.0.2/ and subset retrieval such as nemar dataset download nm001812 --subjects sub-01. Inspect every subject/run for events.tsv; root index only shows subject directories. Keep the existing caveat about upstream FIF/BrainVision marker recovery until actual run-level event alignment is established.
2. NEMAR nm001794: envisioned symbols, participant-held-out decoding.
3. NEMAR nm000257: short-word imagery baseline; inspect other-open terms.
4. NEMAR nm001437 v1.0.0: 20 participants, six-channel facial/submental sEMG, five sessions each, 10,000 four-second trials, 512 Hz release, approximately 353 MB, CC BY 4.0. Use the pinned tree at https://data.nemar.org/nm001437/v1.0.0/ and inspect each session's events.tsv and channels.tsv before converting windows.
5. emg2pose/NinaPro: sEMG-to-pose and motor baseline; dataset license separate from code.

## NEMAR access and streaming signals

NEMAR provides version-pinned HTTPS trees and a CLI that can retrieve selected subjects, sessions, tasks, runs and datatypes. Do not use an unpinned `latest` route for a reproducible training run. The CLI skips large stimuli/derivatives trees by default.

A NEMAR Zarr `index.json` can provide windowed signal access without downloading the complete signal file. Resolve the Zarr store from that index, open as Zarr v3, read the level-0 full-rate signal and apply its per-channel digital-to-physical scale and offset. The Zarr copy is a signal-serving representation: BIDS channel metadata, events, sessions and provenance remain authoritative. Verify the embedded NEMAR source commit against the sidecar tree used by the run.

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
