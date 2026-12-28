# ORANTHRA v0.28 — NIRA / IIPE Engineering Increment Status

**Document:** ORA-ENG-028  
**Branch:** \`research/v0.28.0-iipe-nira-live-stack\`  
**Base:** \`agentic/v0.27.0-spatial-interaction-runtime\`  
**Status:** Implementation increment prepared for review; execution and real-data validation remain open.  
**Authority posture:** Every learned output remains a hypothesis. No model in this increment can authorize or execute an OS operation.

## 1. Decisions carried into implementation

This increment implements the approved separation:

- **NIRA** owns task-specific physiological signal reconstruction from EEG or sEMG windows.
- **IIPE** owns interaction-state estimation and multimodal intent/target hypotheses.
- **RT-JEPA–WSM** remains a separate predictive world-state model. Its forecasts are not converted into measured state or intent authority.
- The compute puck is the intended location for resident local inference. The visor retains local acquisition, calibration/quality diagnostics and presentation responsibilities.
- OS authorization remains independent of every learned prediction.
- NIRA, IIPE and WSM training objectives and validation remain separate.
- The non-neural multimodal comparator is a first-class experimental arm, not an informal ablation.

## 2. Implemented source architecture

### 2.1 NIRA

Canonical source:
- \`src/oranthra/nira/model.py\`
- \`src/oranthra/nira/runtime.py\`

The model is configured for one declared modality/task at a time. Its first learned baseline is a causal dilated temporal encoder with a fixed ordered channel map, quality conditioning, an explicit channel mask and an explicit sample-validity embedding. It returns a signal-task distribution, a separate abstention score and an embedding.

The resident runtime binds each session to a calibration and preprocessing revision. It rejects incompatible modality/channel order/sample rate, uncertain or non-final event time, future/pre-session/expired/stale windows, replayed or out-of-order windows, invalid acquisition quality and non-finite signals. Results carry source clock, calibration, preprocessing and provenance references and are explicitly uncalibrated, shadow-only and non-authoritative.

The runtime accepts completed preprocessed windows. It does not yet provide a complete AFE/ADC driver, electrode/contact diagnostics, a validated raw BIDS-to-window adapter or sample-by-sample online decoding.

### 2.2 IIPE

Canonical source:
- \`src/oranthra/iipe/model.py\`
- \`src/oranthra/iipe/streaming.py\`
- \`src/oranthra/iipe/nira_adapter.py\`
- \`src/oranthra/iipe/hypothesis.py\`
- \`src/oranthra/iipe/pipeline.py\`

The trainable baseline is a causal event-sequence GRUCell with separate intent, target, interaction-state and abstention heads. Its inputs retain source identity, event type, evidence role, feature validity, quality and event-time features. \`NO_INTENT\` is not the same label as \`ABSTAIN\`.

The streaming service has bounded event queues, event-time watermarks, expiry/clock uncertainty checks, replay protection and transactional recurrent-state updates. A candidate ID is bound to one training sequence; event-level identity is retained even when a sensor window is invalid.

The NIRA-to-IIPE bridge requires an explicit versioned projection into the common IIPE feature space. It can only emit the \`neural_evidence\` role. The bridge does not convert a neural class label into command, target or activation evidence.

### 2.3 OS hypothesis boundary

Canonical source:
- \`src/oranthra/hypothesis_runtime.py\`
- \`src/oranthra/os_runtime.py\`

IIPE produces the canonical immutable \`os.intent-hypothesis.v1\` object. The OS stores it in a separate bounded, expiring hypothesis inbox. The hypothesis inbox is not the multimodal evidence registry and is not read by \`IntentArbiter\` or \`IntentCommandBridge\`.

A stored proposal remains \`unclassified\` and \`needs_disambiguation\` until independent command, target and direct activation evidence is collected and revalidated through the existing OS authority path. No capability, permit, provider effect or canonical world-state mutation is exposed by the hypothesis path.

### 2.4 Composition path

\`ORANTHRAInteractionPipeline\` composes resident NIRA services, explicit modality projectors, IIPE event inference and the OS proposal sink. It serializes per-session inference and lifecycle operations. Projector failures and IIPE ingress backpressure are retained for bounded retry; the event-time watermark cannot be committed past NIRA evidence still pending ingress.

The composition root does not call the command bridge. RT-JEPA–WSM remains a separate consumer/predictor path and is not fused into IIPE authorization.

## 3. Data and training workbenches

### 3.1 NIRA real-data workbench

- \`training/nira/bids_audit.py\` audits EEG/EMG file inventory, BIDS sidecars, channel tables and event tables for both single-session and session-nested paths.
- It distinguishes BIDS-valid negative event onset and \`n/a\` timing values from supervised label/timing readiness.
- Strict flags require channel metadata, supervised labels and timed labels when preparing a supervised corpus.
- \`training/nira/train.py\` is a separate, permission-gated one-modality trainer.
- NEMAR nm001812 and nm001437 are pinned candidate sources, not yet audited or trained in this branch.

The BIDS preflight is metadata-level only. It does not decode raw samples, verify physical scaling/reference, compare marker timestamps against acquisition triggers or determine that a custom event label means a valid ORANTHRA interaction command.

### 3.2 IIPE and paired baselines

- \`training/iipe/pack_sequences.py\` converts annotated adapter events into a causal NPZ pack while retaining candidate identity, clock mappings, calibration/provenance, annotation references and per-feature masks.
- \`training/iipe/split_audit.py\` checks participant-disjoint or forward-session splits.
- \`training/iipe/train.py\` trains the causal IIPE baseline with a permission-reviewed source manifest and run provenance.
- \`training/iipe/ablate_sources.py\` constructs a non-neural dataset by removing only declared NIRA sources, keeping the same candidate set and split manifest and recomputing event-time deltas.
- \`training/iipe/compare_paired_runs.py\` refuses unmatched runs and computes diagnostic deltas only when dataset permissions, split, model configuration, vocabularies, code, seed, environment, sequence counts and labelled test-event counts match.

The ablation tool does not copy labels from a removed neural event onto a remaining non-neural event. If the non-neural arm loses usable labels, the label coverage report exposes the gap and the paired comparison gate rejects unmatched test coverage.

## 4. Current verification state

**No real-data model training or human evaluation has been completed in this increment.**

The branch contains model/trainer source and regression tests. The branch-specific GitHub Actions workflow is currently manual-dispatch only because the previous two automatic runs terminated before the first workflow step and produced no retrievable runner logs. No successful test run is claimed. The suite should be executed on a runner with available capacity before merge or deployment.

No participant recordings, trained weights, measured hardware latency, power figures, false-activation rates or PPA claims are included.

## 5. Dataset gates that remain open

### NEMAR nm001812 EEG

The current v1.0.2 record describes a fixed five-command overt/imagined speech task, 15 participants and 64-channel EEG. Its root listing is not a run-level event audit. Every subject/session/run must be inspected for the actual event table, marker source and alignment to the raw BrainVision/FIF trigger trace. If trial labels cannot be recovered and aligned, supervised trial decoding remains blocked. Trial order must not be used to manufacture labels.

### NEMAR nm001437 sEMG

The current v1.0.0 release describes six-channel facial/submental silent articulation with multiple sessions and BIDS-EMG annotations. Each session must be inspected for event coverage, channel metadata, units and upstream preprocessing. Silent articulation is a somatic/neuromotor task and must not be presented as EEG imagined-speech decoding.

### ORANTHRA-controlled interaction data

\`ORA-INTERACTION-01\` still requires ethics review, adult participant consent for the first feasibility pilot, synchronization validation, event annotation/adjudication, no-intent exposure, withdrawal/deletion handling and purpose-specific training rights. The dataset protocol is not an approval to collect.

## 6. Parameters intentionally left open

The following are not frozen by this increment:

1. **NIRA signal representation:** window duration, stride, overlap, filter family/order, reference montage, units conversion, artifact thresholds, channel quality gates and per-user calibration budget.
2. **NIRA model family:** CSP/LDA or covariance/Riemannian baselines where task-appropriate, compact CNN/EEGNet, causal TCN/GRU and modality-specific sEMG feature/temporal baselines must be compared before selecting the production encoder.
3. **NIRA output vocabulary:** exact task classes, temporal label semantics, null/no-control intervals and signal-only versus context-conditioned output must be fixed by each dataset/task protocol.
4. **NIRA-to-IIPE projector:** architecture, output dimension, normalization, objective, training data and calibration are open. Identity projection is only a shape-compatible reference path, not a production claim.
5. **IIPE event ontology:** source/event vocabularies, evidence roles, feature schemas, candidate lifecycle, state-transition supervision and annotation policy require a frozen version after the first data audit.
6. **IIPE architecture:** the GRUCell is a reproducible reference baseline. Causal TCN and causal Transformer/state-space challengers require matched-data, matched-budget comparison.
7. **Timing budgets:** event-age, source-clock uncertainty, inter-modal skew, batching, queue capacity and end-to-end latency limits are provisional service guardrails, not product-qualified thresholds.
8. **Calibration and risk policy:** thresholds, abstention coverage, acceptable false activation per hour, confidence intervals and risk-coverage targets must be pre-registered from task risk and user study evidence.
9. **Compute-puck durability:** models are resident for local inference and session state is process-resident in this implementation. A durable encrypted checkpoint/state store, crash-recovery protocol and key-management policy remain to be engineered before claiming cross-restart persistence.
10. **Human evaluation:** participant cohort, power analysis, counterbalancing, task battery, usability/comfort endpoints and minimum worthwhile incremental EEG effect remain open pending ethics review and pilot variance.
11. **WSM interface:** exact measured-state snapshots, prediction horizons, residual scoring and synchronization with the interaction timeline remain independently specified by the RT-JEPA–WSM programme. WSM forecasts must remain counterfactual/predictive evidence.

The numeric defaults in reference service constructors are scaffolding for tests and replay. They are not approved product latency or safety thresholds.

## 7. Next release gates

1. Complete file-level and event-level audit for nm001812 and nm001437, including raw marker alignment and permission records.
2. Implement dataset-specific BIDS-to-window adapters with physical units, sample indices, preprocessing hashes and event provenance.
3. Produce conventional EEG and sEMG baselines with participant-disjoint and future-session split reports.
4. Freeze ORA-INTERACTION-01 task/annotation/synchronization protocol and begin a reviewed adult feasibility pilot.
5. Produce real IIPE sequence packs with one candidate per sequence, matched no-intent periods and adjudicated labels.
6. Train full multimodal and non-neural-only IIPE runs with identical splits/configuration/seed; retain complete run manifests.
7. Run calibrated selective-prediction and false-activation/hour studies on held-out participants/sessions.
8. Execute streaming fault injection, durable puck-state recovery, visor/puck disconnect and end-to-end latency/power characterization.
9. Integrate the independently validated predictive ledger with RT-JEPA–WSM without merging its predictions into intent or authority evidence.

## 8. Release rule

This increment is an executable architecture and experiment scaffold. It is not a validated BCI, a general-purpose neural decoder, a qualified real-time system or a deployable autonomous interaction controller. Promotion requires passing source/data rights, measurement, leakage, baseline, calibration, safety-boundary, runtime and human-evaluation gates.


## 9. NEMAR sEMG conversion increment

The v0.28 branch now includes a deterministic converter for nm001437 v1.0.0 at training/nira/prepare_nemar_semg.py. It extracts only the 100 already-labelled, non-overlapping 4-second trial windows from each of the 100 BDF session recordings. It preserves sample indices, original events, participant/session/word identity and a reproducible split manifest. It converts MNE's SI Volt representation to the BIDS µV unit, does not filter or resample, and records input-file, code, split, config and output hashes.

The converter's NO_CONTROL class remains reserved but unobserved (class ID 0); observed classes are IDs 1–100. All abstention labels are -1. The model masks the unobserved class from its output distribution and the trainer rejects labels outside the declared observed-class support.

## 10. Interaction-eligibility enforcement

A task-only NIRA checkpoint cannot enter the IIPE neural-evidence path. Eligibility is false by default, is recorded in the checkpoint/model config, and is checked by both NIRAIIPEFeatureAdapter and ORANTHRAInteractionPipeline.

Setting the flag to true is still insufficient by itself. The trainer requires a preprocessing record with a reviewed interaction annotation protocol, a real count and duration of NO_CONTROL exposure, and both abstention outcomes. It reconciles the manifest's no-control sample count and exposure duration against the union of the actual class-0 sample intervals by recording, so overlapping windows are not counted twice. It also reconciles the abstention counts and requires NO_CONTROL plus both abstention labels in each of train, validation and test.

This is a data eligibility prerequisite only. It is not a risk-calibration or safety qualification.

## 11. Local environment / acquisition boundary

The current tool environment has MNE 1.11.0 and CPU PyTorch available, but outbound DNS/network resolution for GitHub and data.nemar.org is unavailable. The exact NEMAR BDF objects were therefore not downloaded, and the converter was not run against real participant data. Regression tests and a manual-dispatch conformance workflow are present, but their passing status remains unverified.
