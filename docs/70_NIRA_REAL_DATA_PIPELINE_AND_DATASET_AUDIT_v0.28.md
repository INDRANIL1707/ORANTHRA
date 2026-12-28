# ORANTHRA — NIRA Real-Data Pipeline and Dataset Audit v0.28

**Document:** ORA-NIRA-028  
**Status:** Data engineering specification; acquisition and training not yet executed  
**Extends:** NEU-01, BCI-02, NIRA/IIPE training programme v0.26  
**Scope:** EEG and somatic datasets, BIDS/EEG-BIDS ingestion, event/label integrity, split design and first NIRA baselines.

## 1. Governing rule

NIRA development begins with data semantics and measurement provenance, not model selection. A dataset is usable for a specific experiment only when its exact release, task, event labels, modality, channel map, physical units, preprocessing lineage, participant/session structure and licence/permission have been inspected.

A public dataset is not blanket permission for every downstream purpose. The dataset release terms, consent scope, provenance, and relevant third-party constraints must be checked for research, training, publication, redistribution and any commercial use. Unknown or conflicting terms block ingestion.

EEG, EOG, sEMG, gaze, IMU and voice remain different modalities. Do not relabel an sEMG silent-articulation benchmark as imagined-speech EEG. Do not assume that a dataset with the word “speech” contains the neural target labels needed for open-vocabulary decoding.

## 2. Dataset priority and verified release facts

### 2.1 EEG — NEMAR nm001812 v1.0.2

NEMAR's current record describes 64-channel scalp EEG from 15 adult participants performing overt and imagined speech interaction with a simulated robot. The command set is restricted to five commands (left, right, up, pick and push), and the recording collection is reported at approximately 21 hours. The release is v1.0.2, CC BY 4.0, with DOI 10.82901/nemar.nm001812. The current NEMAR record was published on 22 December 2026. NEMAR's landing record reports 15 participants, 64-channel 10-10 EEG and approximately 9.46 GB for the release. The version-pinned tree is `https://data.nemar.org/nm001812/v1.0.2/`; its root index exposes the 15 subject directories, but the subject/run event-file inventory has not yet been resolved.

**Use:** a candidate fixed-vocabulary overt-to-imagined EEG decoding benchmark. It is not open-vocabulary thought decoding, and 15 participants are insufficient to establish population-scale generalization.

**Important event-label gate:** the root directory listing exposes participant folders but does not by itself prove the presence or absence of per-run events.tsv files. The existing ORANTHRA dataset atlas records that the current BIDS conversion lacks per-trial events.tsv and calls for recovery of upstream FIF/BrainVision marker annotations. The exact v1.0.2 subject/run file tree and annotation files must be inspected before this caveat is removed. If events are not recoverable and aligned, the release is blocked for supervised trial classification; cue order must not be used to synthesize labels.

**Initial experiments:** event-integrity audit; overt/imagined domain comparison; subject-disjoint baseline; session-aware adaptation only where actual session structure supports it; artifact controls using EOG/EMG/IMU if available. Preserve original event onsets, durations and marker provenance.

### 2.2 sEMG — NEMAR nm001437 v1.0.0

NEMAR's current record describes six-channel facial and submental sEMG from 20 adult participants silently articulating 100 English words across five sessions. It reports 10,000 four-second trials. Signals were acquired at 2,048 Hz and released after upstream filtering and downsampling to 512 Hz. The release includes BIDS-EMG event annotations with fields including word index, English/Korean word and trial type. The release is CC BY 4.0, DOI 10.82901/nemar.nm001437, published 14 December 2026.

The current NEMAR page reports a 353 MB release, 20 participants and five sessions per participant. The BIDS root contains an `events.json` event-sidecar definition, but that is not proof that every recording has a corresponding run-level `events.tsv`; inspect each participant/session tree. NEMAR reports upstream 20–210 Hz band-pass filtering and mains-notch processing before conversion. These are inherited preprocessing choices, not settings ORANTHRA may silently attribute to a raw acquisition. Store the original acquisition and preprocessing lineage in the dataset manifest.

**Use:** first candidate real-data somatic silent-articulation baseline and cross-session drift study. It is not EEG and is not evidence of imagined speech decoding.

**Initial experiments:** six-channel signal-only classification/sequence reconstruction; session-held-out evaluation; participant-held-out evaluation; no-speech/null intervals if the release supports them (otherwise collect separately); calibration duration and don/doff repeatability remain ORANTHRA collection gaps.

### 2.3 EEG motor imagery — NEMAR nm000151 v1.0.2

NEMAR lists a CC0-1.0 motor-imagery dataset with 32-channel EEG and four sessions. It is a secondary candidate for motor-imagery paradigm comparison. Inspect exact tasks, participants, event annotations, source paper and current version before using it. Do not conflate its labels with interaction intent.

### 2.4 Restricted or non-commercial candidates

- NEMAR nm000257 v1.0.3: a small imagined-word dataset whose terms are listed as other-open; exact licence and allowed purpose must be verified before any training.
- emg2pose: useful sEMG/kinematic research reference, but its dataset terms are CC BY-NC-SA 4.0. It is not a default commercial-training dataset. Do not use in a commercial model pipeline without separate permission.
- NinaPro: database-specific protocols and terms. Pin each database release separately; never use a blanket NinaPro licence assumption.
- Invasive sEEG/ECoG/intracortical datasets: clinical/invasive reference only. They must not be represented as evidence of non-invasive wearable transfer.

## 3. Required dataset release manifest

Every local dataset copy gets a manifest stored beside the data, not in Git if it contains sensitive metadata. The manifest must include:

- dataset ID, exact version, DOI/URL, retrieval timestamp and source commit/checksum where available;
- license identifier and a copy/reference of the exact terms;
- purpose permissions: access, research, model training, publication, redistribution, commercial R&D and commercial distribution;
- source publication and citation;
- participant/session/run inventory using pseudonymous source identifiers;
- modality, channel names/order, reference, units, sample rate, physical scale, recording type and device;
- original acquisition versus upstream-preprocessed status;
- event source, event fields, onset/duration semantics, clock basis and annotation provenance;
- excluded files/trials and reasons;
- preprocessing graph with tool versions, filter coefficients or exact design, resampling, units and timing transforms;
- split-manifest hash and conversion-code hash;
- raw dataset file hashes and immutable original-data reference.

Never store participant names, contact information, raw consent forms, access tokens or raw data in the repository.

## 4. BIDS and NEMAR ingestion sequence

1. Pin an exact release, never use an unversioned latest URL for a reproducible run.
2. Inspect dataset_description.json, LICENSE, participants.tsv, README, CHANGES and source publication.
3. Enumerate every participant/session/run directory. Root-level listings are insufficient for event availability.
4. Match each EEG/EMG recording to its channels.tsv, sidecar JSON and events.tsv where present.
5. Verify channel names/order, units, reference, sample frequency and digital-to-physical scaling.
6. Validate each event row: onset and duration are finite, trial type is known, and event time maps to the recording sample range.
7. Compare event timing with original BrainVision/FIF/BDF/trigger annotations where available. Resolve offsets and sampling conversion explicitly.
8. Preserve continuous recording and event tables. Do not infer events from trial order when marker evidence is missing.
9. Build participant/session/task/stimulus split manifests before epoch/window extraction.
10. Run duplicate, label-count, invalid-duration, overlap, missing-channel, clipping and sample-gap audits.
11. Compute checksums and record the exact conversion/preprocessing code commit.
12. Only then generate model-ready windows.

### 4.1 Version-pinned NEMAR access

Use the NEMAR CLI or its version-pinned HTTPS tree; do not train from an unpinned `latest` reference.

For an initial EEG audit, fetch one participant first:

```bash
nemar dataset download nm001812 --subjects sub-01
```

The NEMAR CLI also supports filtering by sessions, tasks, runs, datatypes, include and exclude paths. For the smaller facial/submental sEMG release:

```bash
nemar dataset download nm001437 --subjects sub-01
```

The canonical BIDS source remains the dataset tree. The NEMAR Zarr index is an alternative for signal access, not a substitute for BIDS sidecars. Its reader contract requires opening the Zarr store as format 3, reading the level-0 full-rate signal, and converting digital values using per-channel `scale` and `offset`; physical units are recorded in the group's channel attributes. Resolve the store from the dataset's Zarr `index.json`; do not hardcode bucket paths or use a display-only view array for inference.

Before switching to Zarr, compare the store's embedded source commit with the BIDS metadata/sidecars being used. The index and source commit are part of the run provenance. The NEMAR documentation explicitly states that the Zarr copy is a signal-serving representation and that BIDS metadata, sessions, scans, channels, electrodes and event sidecars remain authoritative.

The NEMAR v1.0.2 EEG root index is currently visible at `https://data.nemar.org/nm001812/v1.0.2/?format=json`; the sEMG v1.0.0 root index is at `https://data.nemar.org/nm001437/v1.0.0/?format=json`. These roots enumerate subject directories only. Do not infer per-run event availability from a root index.

## 5. Separate NIRA model tracks

### EEG track

First baselines:
- band-limited regularized linear classifier and CSP/LDA for relevant motor-imagery tasks;
- Riemannian covariance baseline where task and montage permit;
- EEGNet or another compact temporal-spatial CNN as the first learned baseline;
- causal TCN/GRU challenger after baseline and split correctness.

A model must be matched to the target label. P300, SSVEP, motor imagery and imagined-speech tasks have different stimulus and physiological assumptions. Do not put their labels into a single universal command vocabulary without a task-conditioned formulation and adequate examples.

### sEMG track

First baselines:
- rectified/envelope features plus regularized classifier;
- time-domain feature classifier (for example MAV, RMS, waveform length and zero crossings) with exact filter lineage;
- compact temporal CNN/TCN;
- CTC/sequence decoder only if event timing and labels support frame- or sequence-level targets.

Keep the six-channel facial/submental corpus separate from wrist/forearm hand-gesture datasets. A later shared somatic encoder is a transfer-learning hypothesis, not an initial assumption.

### Cross-modal NIRA experiments

Only after independent modality baselines:
- align EEG and sEMG only when the same participant/task data actually co-occur;
- compare separate models, late fusion and quality-gated fusion;
- use explicit missing-modality masks;
- add EOG/IMU as artifact covariates where measured;
- test time/label shuffles and artifact-only controls;
- retain a modality only if it adds held-out value at matched false-activation and calibration constraints.

## 6. Split and evaluation regimes

Maintain two distinct claims:

**Population generalization:** participants are disjoint across train, validation and test. All sessions, trials and windows belonging to a participant remain in one partition.

**Personalized future-session performance:** the same participant may appear across partitions, but session IDs must be disjoint and session order must be forward in time: training sessions precede validation sessions, which precede test sessions. The enrollment/calibration budget must be declared; evaluation sessions cannot tune the model after inspection.

Additionally group repeated stimuli or prompt variants when testing stimulus generalization. Windowing happens after sequence-level split assignment. No overlapping windows may cross partitions.

Report per-participant and per-session outcomes; an aggregate mean can conceal a model that works for only a subset of users.

## 7. NIRA outputs and IIPE adapter

NIRA must emit typed, expiry-bounded evidence with:
- task/decoder ID and class vocabulary;
- label/hypothesis and alternatives;
- signal-only versus context-conditioned provenance;
- source sample range and capture-time interval;
- source channel and calibration revision;
- structured quality/artifact flags and missing-data mask;
- calibrated uncertainty and NONE/ABSTAIN;
- checkpoint and preprocessing version.

The IIPE adapter must preserve the neural modality/source identity. NIRA confidence is not an intent probability unless a calibration study demonstrates that interpretation. The neural event cannot substitute for command, target, activation, consent or authorization roles required by the OS contract.

## 8. ORA-NEURAL-01: new hardware/data gap

Public EEG/EMG releases rarely provide the receiver diagnostics required to co-design a wearable acquisition chain. ORA-NEURAL-01 is therefore required and must record:

- raw ADC samples and immutable sample counters;
- electrode material, geometry, placement, pressure and don/doff repeatability;
- reference/bias topology and contact/impedance readings;
- AFE part/revision, gain, bandwidth, anti-alias response, input-referred noise PSD/RMS, CMRR and offset range;
- ADC range, measured effective performance, channel skew, saturation and recovery;
- common-event markers and clock-domain mapping;
- display, camera, radio and processor activity state for EMI coexistence;
- posture, movement and environmental conditions;
- consented task labels and explicit no-control intervals.

Begin with electrical simulation, electrode simulator and precision source-impedance tests. Human recording begins only after electrical safety, battery isolation, protocol review, consent and local retention/deletion procedures are approved.

## 9. Data gates and kill conditions

Block a dataset or task if:
- license, consent or purpose permission is unknown;
- event annotations cannot be traced to source markers;
- sample units/scaling or channel map are ambiguous;
- target labels are created from model predictions or unverified cue order;
- participant/session leakage is detected;
- raw data is silently transformed or dropped;
- performance gains disappear under artifact controls;
- false activation is unacceptable at useful coverage.

A dataset that cannot support the proposed label is still useful for descriptive signal analysis, but must not be used to claim supervised intent decoding.

## 10. Current status

This specification identifies candidate public releases and the file-level checks required. It does not assert that the datasets have been downloaded, that events have been fully audited, that NIRA weights exist, or that a human study has been conducted.

First execution is the dataset file/event audit. For nm001812, resolve the per-run event-file question before supervised training. For nm001437, validate every session's BIDS event mapping and preprocessing lineage before sequence training.


## 11. v0.28 executable NIRA model path

The branch now includes:
- \`training/nira/model.py\`: separate EEG or sEMG causal window encoder with a fixed ordered channel configuration, explicit channel/sample masks, quality conditioning, temporal dilations, task classification and a separate abstention head;
- \`training/nira/train.py\`: permission-gated trainer for preprocessed NPZ windows, participant-disjoint or forward-session split audit, checkpoint and training-run provenance;
- \`training/nira/bids_audit.py\`: metadata/event-file inventory;
- \`tests/test_nira_model.py\` and \`tests/test_nira_training_data.py\`: proposed regression coverage.

The model expects preprocessed fixed-duration windows with one modality per training run. It does not read BIDS raw recordings itself, establish event truth, fit preprocessing on the test split, or measure false activations per hour. A dataset-specific BIDS-to-window adapter remains an open implementation item until the exact channel sidecars, recording formats, event annotations and marker alignment have been verified.

The first model is a compact causal temporal challenger. Conventional task-appropriate baselines (CSP/LDA, covariance/Riemannian, rectified/time-domain EMG features) remain mandatory comparators; the neural network is not assumed superior.

No run of these new tests or trainer is claimed. This branch currently contains source and test definitions only.


## 12. Compute-puck resident inference and IIPE ingress

The canonical inference implementation is \`src/oranthra/nira/runtime.py\`. One instance is configured for one modality and one checkpoint; EEG and sEMG must not be mixed into the same service instance. The model remains resident on the configured compute device, while each user/session binds to one calibration revision.

The service accepts a completed window only after the acquisition adapter has produced a versioned channel map, sample clock mapping, preprocessing revision, quality vector and protected provenance reference. It refuses expired, stale, future/not-yet-final, out-of-order, replayed, invalid, mismatched-modality, mismatched-montage, mismatched-sample-rate, mismatched-preprocessing or mismatched-calibration windows.

Its result is an uncalibrated signal-decoding assessment with a task-class distribution, abstention score and embedding. It is marked shadow-only and has no authority. It does not directly emit ORANTHRA command events.

The NIRA-to-IIPE bridge in \`src/oranthra/iipe/nira_adapter.py\` accepts a separately versioned feature projection and emits only a typed \`neural_evidence\` event. Projection dimensionality and missingness are explicit. NIRA evidence cannot satisfy IIPE's required command, target or direct activation roles by itself.

The first runtime tests are defined in:
- \`tests/test_nira_runtime.py\`
- \`tests/test_nira_iipe_adapter.py\`

These are test definitions, not verified passing results until a functioning repository runner completes them.


## 15. Explicit annotation-column selection

The metadata preflight does not infer that every non-core BIDS event column is a supervised label. Columns such as \`stim_file\`, \`response_time\`, \`HED\` or arbitrary metadata may be useful context, but their presence alone does not establish the task target.

For strict supervised readiness, select the reviewed annotation column or columns explicitly:

\`\`\`bash
python -m training.nira.bids_audit /secure/data/dataset \\
  --require-events --require-channels \\
  --label-column trial_type \\
  --require-supervised-labels --require-timed-labels \\
  --output /secure/audit/bids-report.json
\`\`\`

For a corpus whose target is stored in \`word\`, use \`--label-column word\`; repeated flags allow more than one reviewed annotation column. The report still lists the other candidate columns, but they are not treated as labels. This is a file-level annotation-selection contract only: each selected value must subsequently be checked against the source publication, task protocol and hardware marker stream before any model target is created.
