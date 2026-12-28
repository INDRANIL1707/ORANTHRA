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

The exact v1.0.2 BIDS tree has been inspected at GitHub source commit 33cc5cd7b1f604136c3c0c3b15f9310180927810. It contains 15 continuous BrainVision EEG recordings, one per participant, totalling approximately 21.06 hours. The representative sidecar declares 500 Hz, 64 EEG channels plus 3 MISC auxiliary channels and RecordingType=continuous. The 64 EEG channels are in µV; the three auxiliary direction channels are MISC with units n/a. The release is v1.0.2, dataset type raw, CC BY 4.0, DOI 10.82901/nemar.nm001812. The upstream source is Zenodo DOI 10.5281/zenodo.15516012.

**Event status is no longer uncertain:** the dataset README explicitly states that the BIDS release contains no per-trial events.tsv files. The inspected participant .vmrk files contain only the BrainVision marker-file header / marker section header and zero MkN= entries. There are no per-trial command, overt/imagined condition or stimulus onsets in the current BIDS tree. The .vhdr and .eeg objects in the Git repository are Git-annex pointers; a local Git checkout must materialize the Annex objects before signal decoding. The full release is approximately 9.46 GB (32 files).

**Use:** retain this as a fixed-vocabulary overt-to-imagined EEG research candidate, but the current BIDS conversion is not a supervised trial-classification dataset. Its five task commands are left/right/up/pick/push. Do not use participant trial order or the nominal task description to generate timing or labels.

**Hard gate:** recover the original participant FIF annotations from upstream Zenodo DOI 10.5281/zenodo.15516012 (the release README identifies these as the source of event timestamps), map event onsets to the exact continuous recording sample clock, resolve any cropping/offset and sampling-rate conventions, and independently verify every recovered event against the source annotation content. The BrainVision .vmrk marker file is not a fallback source. Until this is done, supervised NIRA EEG training on nm001812 is blocked. Continuous self-supervised representation learning is a distinct possible experiment, subject to a separate purpose-permission review and appropriate held-out participant design.

**Initial experiments after event recovery:** compare overt and imagined conditions, subject-disjoint fixed-command decoding, and artifact-controlled EEG-only versus EEG-plus-available-auxiliary baselines. The published BIDS recording declares no EOG or EMG channels; do not assume EOG/EMG artifact controls are available in this release.

### 2.2 sEMG — NEMAR nm001437 v1.0.0

The exact v1.0.0 BIDS-EMG tree has been inspected at GitHub source commit f60372b8c84561da16a72afd4cf9c7805e838218. It contains 100 BDF session recordings: 20 participants × 5 sessions. Each session sidecar declares six surface-EMG channels, 512 Hz, 400 seconds and RecordingType=discontinuous. Each of the 100 session events.tsv files contains 100 labelled 4-second trials, with trial_type, word_index, english_word and korean_word. The release therefore contains 10,000 target-word trials. The exact release is v1.0.0, DatasetType=derivative, CC BY 4.0, DOI 10.82901/nemar.nm001437; upstream data are Figshare DOI 10.6084/m9.figshare.33335820.v2 and the associated preprint is DOI 10.21203/rs.3.rs-10426456/v1.

**Preprocessing lineage is explicit:** signals were acquired with BioSemi ActiveTwo at 2,048 Hz, referenced to the nasal sidewall, then upstream authors applied a second-order Butterworth notch and 20–210 Hz second-order Butterworth band-pass, downsampled to 512 Hz, and segmented into 4-second / 2,048-sample trials before BIDS conversion. The BIDS release did not apply another filter or resampling stage. The channel table states µV units and EMG1…EMG6 order. The release is approximately 352 MB.

**Use:** first real-data sEMG silent-articulation word-classification benchmark and cross-session / participant-generalization study. It is not EEG imagined speech and does not demonstrate direct neural decoding. It is already a derivative: ORANTHRA must not apply the upstream notch, 20–210 Hz filter or 2048→512 Hz downsampling a second time.

**Hard scope limitation:** the release contains target-word windows, not continuous free-running no-control exposure. It cannot establish false activations per hour, continuous command onset detection, or a valid NO_CONTROL class from the current event table. Keep class-zero NO_CONTROL unobserved rather than synthesizing negative windows. It is suitable for a separate 100-word silent-articulation classification experiment after local signal objects are materialized, units and physical scaling are verified, signal QC is performed, and the exact research/model-training purpose permissions are reviewed.

**Initial experiments:** session-held-out classification, participant-held-out classification, channel ablation and calibration-budget analysis. Report this as somatic silent-articulation classification, not as thought decoding.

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


## 16. Executable pinned-release audit

The canonical source profiles are stored in datasets/nemar_source_profiles_v0.28.json. They pin the BIDS release versions, source Git commit, NEMAR source hash, dataset type, modality, sample-rate/channel expectations and task-specific event constraints.

Run the profile audit only after materializing the dataset locally:

    python -m training.nira.audit_nemar_release /secure/data/nm001812 --dataset-id nm001812 --output /secure/audit/nm001812-release-audit.json

    python -m training.nira.audit_nemar_release /secure/data/nm001437 --dataset-id nm001437 --output /secure/audit/nm001437-release-audit.json

This verifies release metadata, participant/session/recording counts, typed channel inventories, sample rates, event coverage and timing, BrainVision marker-file inventory, and whether signal files are actual materialized objects or Git-annex pointer stubs. It computes checksums only for files actually present and materialized. It does not decode raw BDF/EEG samples, validate digital-to-physical conversion, verify the EMG hardware reference in the measured signal, or establish dataset purpose permissions.

Expected result:
- nm001812: metadata profile should match, but supervised trial training remains blocked until original FIF event annotations are recovered and aligned. Its empty .vmrk files are an observed source limitation, not a failed download.
- nm001437: metadata/event profile can pass when all 100 BDF signal objects are materialized; the training gate remains conditional on sample-level signal QA and purpose-specific permission review.

The BIDS preflight channel invariant is modality-specific: EEGChannelCount must equal the number of EEG rows, while the total rows in channels.tsv must equal the sum of the channel-type counts declared in the sidecar. Thus 64 EEG + 3 MISC is valid and must not be rejected as 67 EEG channels.

### Physical-unit rule for MNE ingestion

MNE stores and returns electrophysiology data in SI units (Volts for EEG/EMG). When an adapter reads these datasets with MNE's normal SI representation, conversion to the BIDS µV values expected by the current NIRA window model must be explicit: signal_uV = raw.get_data(picks=ordered_channels) * 1e6. Preserve the original units in the conversion manifest and test the scale against known sidecar/source metadata; never use an unexplained gain constant.

For nm001437, MNE returns the already released 512 Hz BDF data in Volts. Convert units only; do not re-filter or resample. For nm001812, the continuous EEG data are likewise scaled into µV only after recovering the actual Git-annex object and confirming its referenced BrainVision header/marker files. A unit conversion is not a substitute for reconstructing missing trial annotations.

## 17. Provenance source pins

- NEMAR EEG release source tree: https://github.com/nemarDatasets/nm001812/tree/33cc5cd7b1f604136c3c0c3b15f9310180927810
- NEMAR sEMG release source tree: https://github.com/nemarDatasets/nm001437/tree/f60372b8c84561da16a72afd4cf9c7805e838218
- EEG upstream FIF annotations: https://doi.org/10.5281/zenodo.15516012
- sEMG upstream source: https://doi.org/10.6084/m9.figshare.33335820.v2
- MNE internal SI-unit representation: https://mne.tools/stable/documentation/implementation.html#internal-representation-units


## 18. sEMG conversion and interaction-eligibility gate

The first executable conversion path is implemented in training/nira/prepare_nemar_semg.py. It consumes only the pinned nm001437 v1.0.0 derivative after release-profile validation and emits the exact 100 × 100 trial windows, sample-level source intervals, session/participant split manifest, ordered quality schema, model config and preprocessing provenance.

The converter does not apply another filter or resample. It reads the six ordered BDF channels through MNE, which stores EEG/EMG in Volts, and explicitly scales to the BIDS microvolt unit. The conversion manifest records the scale factor, source file checksums, channel/event sidecar hashes, split hash, output hash, config hash and source-code hash.

### Observed class support

The model vocabulary reserves class 0 for NO_CONTROL, but nm001437 contains only 100 target-word trials. Consequently:
- observed class IDs are 1–100;
- class 0 is not observed and is masked out of NIRA inference;
- every abstention label is -1 (unannotated);
- interaction_evidence_eligible is false;
- the source has zero no-control windows and zero no-control exposure.

The class mask is part of the model and checkpoint. The trainer rejects labels that refer to an unobserved class. The IIPE adapter rejects any NIRA assessment whose checkpoint is not marked interaction-eligible, and the compute-puck composition root rejects such a model at construction time. The segmented sEMG word classifier therefore cannot become a live command sensor merely because its embedding shape matches IIPE.

### Conditions for a future interaction-eligible NIRA model

An interaction-eligible configuration must observe NO_CONTROL class 0 and provide:
1. a reviewed task/annotation protocol reference;
2. a positive count of sample-accurate NO_CONTROL signal samples;
3. positive duration of null exposure in seconds;
4. both abstain=0 and abstain=1 annotations;
5. NO_CONTROL and both abstention outcomes represented in train, validation and test.

The trainer verifies the no-control exposure using the **union of sample intervals by recording reference**, so overlapping windows do not inflate exposure. It reconciles the interval union with the preprocessing manifest's null sample count and seconds, and reconciles abstention label counts with the actual NPZ. A boolean flag by itself is not enough.

This is still a minimum data-eligibility gate, not a false-activation qualification. A production HCI model additionally requires a pre-registered no-intent exposure protocol, held-out user/session evaluation, calibration, confidence intervals and a task-risk-specific false-activation budget.

### sEMG dataset use

Install the pinned NEMAR download client and MNE reader, then retrieve the exact public version:

\`\`\`bash
python -m pip install "nemar-py[datalad]" "mne==1.13.2"
nemar-py download nm001437 --tag v1.0.0 -o /secure/data/nm001437
\`\`\`

The NEMAR client supports exact version tags and BIDS subject/session filters; for the full profile audit, retrieve the complete raw BIDS file set so the expected 100 BDF files and every event table can be verified. The download guide and version-tag workflow are documented by NEMAR at https://docs.nemar.org/cli/guides/downloading/ and https://github.com/nemarOrg/nemar-py.

The source-profile audit and conversion commands are documented in training/nira/README.md. The current v0.28 branch contains these commands and tests, but no local NEMAR BDF download, sample-level signal QC or real-data training run has yet been performed.
