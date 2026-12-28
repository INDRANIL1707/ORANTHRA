# ORA-INTERACTION-01 — ORANTHRA Multimodal Interaction Dataset Protocol v0.1

**Protocol ID:** ORA-INT-DATA-001  
**Status:** Proposed protocol for ethics, engineering and annotation review  
**Purpose:** Create the first ORANTHRA-controlled corpus for IIPE training and evaluation.  
**No participant data are contained in this document.**

## 1. Research objective

Collect synchronized, provenance-preserving interaction sequences that make it possible to train and evaluate an interaction intelligence model. The corpus must label what the participant explicitly intended and what the system actually did, not infer private mental states.

Primary research question:

Does a causal multimodal interaction model improve task completion, interaction efficiency and correction burden over strong conventional and non-neural baselines, while maintaining a pre-registered false-activation rate and user control?

Secondary questions:
- Which modalities add measurable information under realistic movement and device conditions?
- How does event-time alignment uncertainty affect intent inference?
- How does performance change across sessions and users?
- Does user-specific adaptation improve performance enough to justify calibration and privacy costs?
- When should the model abstain or ask for clarification?

## 2. Participant and ethics posture

The first engineering feasibility pilot is intended for consenting adults, with the final sample size determined by protocol review and a power analysis based on pilot variance and the pre-registered effect of interest. A small pilot is not a population-generalization study.

Before any human recording:
- obtain the appropriate institutional ethics review/approval;
- use written informed consent and a plain-language data notice;
- define withdrawal, deletion and derivative/checkpoint handling;
- define purpose-specific data and model-training permissions;
- minimize collection of raw audio/video and bystander data;
- provide a non-biometric participation alternative;
- document safety, cleaning, skin-contact and comfort procedures;
- establish encryption, access logging and retention limits;
- do not collect or infer clinical diagnoses, emotion, personality or unrelated sensitive attributes.

No raw neural, ocular, audio, facial-video or other biometric data may be committed to Git. Use pseudonymous participant IDs and keep the identity key separately under the approved data controller.

## 3. Experimental conditions

Use counterbalanced, task-matched conditions. Exact task order and exposure are locked in the protocol before collection.

| Arm | Inputs available | Purpose |
|---|---|---|
| A | Conventional pointer/touch/keyboard | Strong usability baseline |
| B | Gaze and spatial target only | Attention/target baseline |
| C | Gaze + explicit gesture / sEMG | Non-neural wearable interaction |
| D | Voice + gaze/context | Natural language command baseline |
| E | Non-neural multimodal combination | Primary BCI comparison baseline |
| F | Same as E plus EEG-derived evidence | Estimate incremental EEG value |

An additional EOG-only diagnostic arm may be used where appropriate, but EOG is not camera gaze and must be labelled separately.

Do not make participants use visually fatiguing flicker stimulation as a core ORANTHRA interaction paradigm. Any P300/SSVEP comparison should be a separate, specifically reviewed experimental condition.

## 4. Task battery

The first battery should cover interaction primitives before complex open-ended workflows:

1. **Target selection:** identify a named/visually cued window, object or control; distinguish looking from selecting.
2. **Command interpretation:** open, switch, minimize, move, dismiss, search, inspect and navigate among a small declared set of reversible actions.
3. **Disambiguation:** present two plausible targets or commands and record whether the user clarifies, cancels or waits.
4. **Correction:** detect and record explicit user correction after a wrong or incomplete interpretation.
5. **Interruption/resumption:** pause a task, attend to another application/device, then resume without losing the declared task context.
6. **Cross-surface continuity:** move a task between visor, compute puck and a permitted external display; record handoff intent and verified result.
7. **No-intent exposure:** neutral observation, reading, looking around, unrelated speech, facial movement, natural hand movement and waiting periods where no operation is intended.
8. **Error recovery:** deliberately introduce stale targets, occlusion, link degradation or application state change and measure whether the system asks, defers or safely abstains.

Keep irreversible actions, real purchases, security-sensitive access and physical machinery out of the first study. Use simulated or sandboxed applications with no consequential external effect.

## 5. Ground truth and annotation ontology

Ground truth comes from the task script, explicit participant action/response and independently logged application/device state. It must not be generated by IIPE predictions.

Annotate the following separately:

- task_id and task phase;
- participant/session/sequence IDs;
- target attention onset/offset (intervals when exact onset is uncertain);
- stable target identity and coordinate frame/calibration epoch;
- command onset/offset and explicit command label;
- activation evidence onset/offset and channel;
- no-intent intervals;
- correction, cancellation, rejection and disambiguation events;
- interaction-state transitions;
- operation request, authorization result and execution receipt;
- independently verified outcome and verification source;
- sensor quality, dropout, clock uncertainty and artifact intervals;
- annotator identity/version and adjudication status.

Do not annotate attention as intent. Do not infer a command from gaze dwell. Do not infer consent from neural activation. Do not treat a button press or application effect as successful intent if the participant later reports it was accidental; preserve both the event and correction.

### 5.1 Label definitions

| Label | Definition |
|---|---|
| NO_INTENT | Protocol evidence shows no operation was being requested |
| INTENT_CANDIDATE | A plausible task/action hypothesis is supported but not committed |
| COMMAND | Explicit command evidence identifies an operation or goal |
| TARGET | Stable target is identified in a calibrated frame |
| ACTIVATION | Direct explicit activation input, with source provenance |
| DISAMBIGUATE | More than one incompatible action/target remains |
| ABSTAIN | Evidence is insufficient, invalid, stale or conflicting |
| CORRECTION | Participant explicitly repairs or rejects an interpretation |
| CANCEL | Participant explicitly cancels the active candidate/request |
| EXECUTED | A permitted action was dispatched and has an execution receipt |
| VERIFIED_OUTCOME | Independent observation confirms the expected effect |
| UNKNOWN_OUTCOME | The command was dispatched but the effect cannot yet be reconciled |

NO_INTENT and ABSTAIN are different labels. Invalid sensor windows are quality/fault records; they must not automatically be labelled NO_INTENT.

## 6. Synchronization and recording requirements

Every source records:
- device and stream identity;
- monotonic capture timestamp and clock-domain ID;
- clock epoch and calibration map;
- timestamp uncertainty;
- sequence number and gap markers;
- sensor-specific calibration and configuration;
- source-native sample index or frame counter;
- arrival timestamp separately from capture timestamp.

Use common hardware triggers or a calibrated common-event/loopback experiment where possible. If only software synchronization is available, estimate offset and drift and preserve the uncertainty. LSL/XDF may be used for research stream organization, but instrument/driver latency still needs characterization.

Do not resample physiological data solely to align packet arrival times. Keep raw sample clocks and event-time transforms.

## 7. Data products

Keep three linked but distinct datasets:

1. **Raw acquisition store:** source-native recordings, protected and access-controlled.
2. **Evidence/event store:** time-aligned events, quality, provenance, calibration and annotations.
3. **Model-ready sequence store:** fixed-dimensional adapter features, explicit masks, labels and split assignments.

The model-ready store must carry references and hashes to its raw source and preprocessing graph. It must not silently omit windows with poor signal quality; exclusions require a reason code.

## 8. Split policy

Publish at least two split manifests:

- **Population-generalization split:** participant-disjoint train/validation/test.
- **Personalization/future-session split:** participant may recur, but sessions are strictly time-ordered and disjoint; adaptation data and its permitted budget are declared.

A third stimulus-generalization split may hold out target objects, phrases or scenario templates where repeated stimuli could be memorized.

Split before windowing. Overlapping windows from a sequence never cross splits. Annotators and model developers do not inspect final test results during model selection.

## 9. Study analysis

Primary comparison: Arm F versus Arm E at matched task, participant, split, tuning budget and false-activation constraint.

Report:
- task success and completion time;
- false activation/hour during NO_INTENT exposure, with confidence intervals and exposure duration;
- event-level intent/target precision, recall and macro-F1;
- abstention coverage and risk-coverage;
- calibration (NLL, Brier, reliability plots, ECE);
- correction, interruption and recovery burden;
- cross-session retention;
- workload and comfort;
- energy, latency and data volume by modality.

Do not declare EEG useful because a point estimate improves. The pre-registered uncertainty interval must support the practical minimum effect, and the gain must survive EOG/EMG/IMU/artifact, time-shuffle and label-shuffle controls.

## 10. Data governance and release

Before collection, define the data controller, approved storage region, encryption, least-privilege access, retention, withdrawal handling and breach procedure. Raw records stay out of Git. Model checkpoints inherit dataset permission lineage and must not be distributed beyond the permission scope.

For any public or commercial model claim, audit the rights of every source corpus and the participant collection agreement. A dataset's public availability does not itself grant every model-distribution right.

## 11. Protocol exit criteria

ORA-INTERACTION-01 may be called collection-ready only after:
- ethics approval/waiver and data governance are documented;
- device clocks and event markers have a validated synchronization report;
- task scripts and randomized/counterbalanced order are frozen;
- annotation manual and label adjudication are tested on pilot sequences;
- data deletion/withdrawal and raw-data access have been tested;
- the split strategy and primary outcome analysis are pre-registered.

A recorded pilot is not product validation. A successful model benchmark is not authorization to deploy unsupervised actions.
