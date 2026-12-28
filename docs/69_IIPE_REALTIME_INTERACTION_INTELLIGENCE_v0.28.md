# ORANTHRA — IIPE Real-Time Interaction Intelligence Architecture v0.28

**Document:** ORA-IIPE-028  
**Status:** Proposed executable reference architecture and training specification  
**Extends:** HAA-0.2, OS v0.27, NIRA/IIPE training programme v0.26, RT-JEPA–WSM streaming runtime  
**Evidence boundary:** Architecture and software design only. No real-user performance, trained participant model, or hardware timing is claimed.

## 1. Mission and architectural decision

ORANTHRA requires a continuously available interaction intelligence system that interprets human activity and intent across multiple sensors, applications, spatial targets and connected devices. The system must remain useful when any one sensor is absent, degraded, unavailable, or intentionally disabled.

The architecture separates three learned functions:

1. **NIRA — Neural and Somatic Information Reconstruction:** reconstruct task-relevant state or information from EEG, EOG, sEMG and other physiological measurements. NIRA owns signal-conditioned decoding and reconstruction, not global interaction interpretation.
2. **IIPE — Interaction Interpretation and Prediction Engine:** estimate the evolving interaction state and generate evidence-grounded intent hypotheses from NIRA outputs, gaze/spatial evidence, voice, gesture, conventional input, application state and task history. IIPE is the central interaction intelligence model.
3. **RT-JEPA–WSM — Real-Time World-State Model:** estimate and predict task-relevant world/system evolution under candidate actions. It predicts possible outcomes; it does not decide what the user intended or authorize an action.

These models are not interchangeable and should not share one undifferentiated objective. Their interfaces are typed, versioned and independently evaluated.

## 2. Runtime responsibilities and non-responsibilities

| Component | Owns | Must not own |
|---|---|---|
| NAE | Electrode/transducer, AFE, ADC, sample clock, integrity, lead/contact diagnostics | Semantic intent, user consent or action authority |
| NIRA | Signal quality interpretation, physiological representations, task-specific reconstruction, null/abstain | Gaze target identity, global task meaning, OS permits |
| OIS/SIE | Eye/scene geometry, gaze ray, spatial target and calibration evidence | Command commitment or operation authorization |
| AIE | Audio/speech evidence and time-aligned linguistic features | Neural evidence or action authority |
| GIE/CIE | Gesture and conventional-input evidence | Long-horizon user intent |
| IIPE | Interaction-state estimation, evidence fusion, conflict, candidate intent, disambiguation and abstention | Canonical measured world truth, capabilities, permissions or execution |
| RT-JEPA–WSM | Causal state representation, action-conditioned predictions and residuals | User-intent authority or canonical-world mutation |
| KEI | Persistent goal/task graph and bounded task/kernel composition | Physical evidence or CFR authority |
| Interaction Compiler | Select among presentation/interaction proposals | Commit or execute consequential OS operations |
| OS Intent Arbiter | Deterministic evidence/freshness/role assessment | Model training or physical sensing |
| CFR / trusted action boundary | Capability, consequence, policy, confirmation, permit and receipt verification | Model confidence as sole authority |

A model prediction, an inferred interaction state, a direct input event, a verified provider receipt and an authorization permit are distinct objects.

## 3. Four independently scheduled runtime lanes

### 3.1 Deterministic spatial/presentation lane

Capture and local tracking on the visor feed pose estimation, late-latched composition, display scheduling and optical presentation. This lane remains local and continues in a degraded but safe form if the compute puck, wireless link, IIPE or WSM is unavailable. No learned interaction model may block the capture-to-photon path.

### 3.2 Evidence reconstruction lane

Raw streams remain in their source-specific acquisition domains. NAE validates EEG/EOG/sEMG capture. Gaze, audio, gesture, camera and application adapters produce their own quality-bearing evidence. NIRA emits a task-conditioned physiological hypothesis only when its signal and calibration gates permit it. Source data are not flattened into a single unlabelled tensor.

### 3.3 Interaction-intelligence lane

IIPE consumes time-aligned, quality-bearing evidence packets and updates a persistent causal interaction state. It emits ranked hypotheses, alternatives, conflicts and explicit no-intent/abstention states. It may request clarification or ask the Interaction Compiler to prepare a reversible preview. It may not execute.

### 3.4 Predictive and action lanes

RT-JEPA–WSM reads a versioned canonical snapshot and causal evidence history; it writes forecasts only to the predictive ledger. Candidate action sequences are counterfactual until a separately verified execution event exists. The OS intent arbiter and CFR independently process a command request, consequences, confirmation and authority. Only verified outcomes update canonical state.

## 4. Interaction state representation

IIPE must represent a sequence of interaction episodes rather than classify isolated sensor windows. An episode contains:

- a task context and current application/device topology;
- event-time ordered observations, including source clock and uncertainty;
- modality-specific quality, validity, calibration and provenance;
- candidate targets bound to spatial frame and calibration epoch;
- command evidence and activation evidence as distinct roles;
- user corrections, cancellations and explicit disambiguation responses;
- action proposals, authorization outcomes and independently verified receipts;
- no-intent intervals and ambiguous/incomplete episodes.

The latent state is an internal model state, not a direct measurement of attention, intention or emotion. Its labels must come from the experimental protocol and explicit user/task evidence. Do not label inferred mental states from facial expression, gaze dwell, EEG power or model predictions.

A useful interaction-state vocabulary for the first study is:

| State | Meaning in the interaction protocol |
|---|---|
| IDLE / OBSERVING | No active operation candidate is supported |
| ATTENTION_CANDIDATE | A region/object is attended or inspected; no activation implied |
| TARGETING | A stable target candidate is being established |
| COMMAND_CANDIDATE | A task/action hypothesis has command evidence |
| DISAMBIGUATION | Multiple incompatible actions or targets remain |
| PREVIEW | Reversible preview is presented; no execution implied |
| AWAITING_AUTHORITY | Complete intent is submitted to OS policy |
| EXECUTING | The OS has accepted and dispatched a permitted request |
| VERIFYING | The external effect is being checked against independent evidence |
| COMPLETED | Outcome independently verified |
| CANCELLED / REJECTED | Explicit cancellation or policy rejection |
| UNKNOWN | A dispatched effect has uncertain outcome and requires reconciliation |

The existing ExperienceStateMachine remains the state-transition reference. The learned IIPE state head is advisory and must not skip deterministic transition guards.

## 5. IIPE model architecture

### 5.1 Input representation

The first trainable model consumes adapter-produced event features, not raw multi-rate sensor arrays. Each event token contains:

- a fixed-dimensional feature vector from a modality-specific adapter or NIRA;
- source ID, modality ID and event-type ID;
- evidence role (command, target, activation, context, neural/somatic evidence, verified outcome);
- structured quality vector and feature-validity mask;
- event-time delta, source timestamp uncertainty and age at inference;
- calibration revision, source/provenance reference and privacy class;
- optional spatial target/frame metadata represented through a separately versioned target embedding.

Raw EEG, raw sEMG, raw audio and raw camera data are not concatenated into IIPE. NIRA, AIE, OIS/SIE and GIE own source-specific signal processing. The IIPE adapter converts their outputs into a common semantic event interface while preserving modality identity and provenance.

### 5.2 First reference model

The first baseline should be a causal event-sequence model with:
- source, event-type and evidence-role embeddings;
- a feature projection;
- quality and time-conditioning projections;
- a unidirectional recurrent temporal core with persistent hidden state;
- separate intent, target, interaction-state and abstention heads.

A GRUCell baseline is selected first because it supports an explicit one-event streaming step and a bounded state footprint. It is not assumed to be the final architecture. Compare it against a causal TCN and causal Transformer/state-space model only after the same data splits, features, labels and compute budget are fixed.

Model output at time t is:

p(intent_t, target_t, state_t, abstain_t | e_≤t, task_context_t)

The model may return several ranked hypotheses through a calibrated output adapter. The first reference model uses categorical intent and target vocabularies for controlled experiments; open-vocabulary semantic generation remains a separate AIE/semantic-runtime path.

### 5.3 Distinguish no-intent from abstention

These are separate targets:

- **NO_INTENT:** the protocol/task ground truth says no operation is being requested.
- **ABSTAIN:** the evidence is insufficient, degraded, conflicting, stale, out-of-distribution or otherwise not safe to interpret as one intent.

A system that confuses absence of intent with uncertainty will misrepresent both false activation and useful coverage. Both labels must be represented in the evaluation data. Invalid or missing sensor input is not a negative user example; it is invalid evidence and is masked or explicitly represented as a quality/fault event.

### 5.4 Multi-task objective

A first supervised objective is:

L_IIPE = λ_i L_intent + λ_t L_target + λ_s L_state + λ_a L_abstain + λ_c L_causal

where:
- L_intent: cross-entropy over intent classes including NO_INTENT;
- L_target: cross-entropy over target classes where target labels exist;
- L_state: cross-entropy over protocol-labelled interaction states;
- L_abstain: binary cross-entropy against explicit protocol-labelled abstention conditions;
- L_causal: optional auxiliary event-order / next-interaction prediction, introduced only after leakage and label provenance are controlled.

Missing task labels use an explicit ignore index. Invalid event windows do not contribute supervised loss. Loss weights are tuned on development data only. Probability calibration is a separate held-out calibration stage using proper scoring and reliability diagnostics; expected calibration error is a report, not a substitute for a proper scoring rule.

### 5.5 Fusion experiments

Compare, in order:
1. rule-based deterministic evidence assessment as the operational baseline;
2. single-modality model baselines;
3. late fusion of calibrated modality hypotheses;
4. quality-gated fusion;
5. event-sequence GRU;
6. causal TCN / causal Transformer at matched tuning and compute budget;
7. bounded user-local personalization.

Do not multiply modality probabilities under an independence assumption. EEG/EOG/sEMG, gaze, head motion and voice share common causes and artifacts. Preserve conflict evidence and evaluate whether learned fusion adds held-out value over late fusion.

## 6. NIRA integration and model boundary

NIRA outputs are task-specific, not a universal semantic stream. Its output packet should distinguish:
- signal-derived event or class hypothesis;
- partial sequence or reconstruction, where supported;
- motor/neuromotor state or kinematic estimate, where ground truth exists;
- confidence/calibration and explicit NONE/ABSTAIN;
- acquisition quality, channel mask, artifact flags and source provenance;
- source sample interval, clock domain/epoch, event-time mapping and uncertainty;
- model, preprocessing and calibration revisions.

NIRA's context-assisted reconstruction must preserve the signal-only result. Context may rank or complete a partial interpretation, but it must label each context-conditioned component and preserve the original evidence. Context may not rewrite raw measurements or manufacture an observed word/command absent from the signal.

EEG and sEMG remain distinct training tracks. sEMG silent articulation is neuromotor evidence, not EEG imagined speech. Ocular electrical potential (EOG), optical gaze and neural EEG are distinct signals. The model registry, evaluation report and user interface must preserve those identities.

## 7. Real-time inference and scheduling

### 7.1 Multi-rate processing

Each acquisition stream retains its native sampling and clock semantics. NIRA, AIE, OIS/SIE and GIE may emit features at different rates. IIPE consumes event-driven updates or short causal windows; it must not resample everything to one arbitrary global rate merely for convenience.

The event-time assembler must:
- order events by capture/event time, not packet arrival;
- use clock-domain mappings and propagate uncertainty;
- reject future or clock-ambiguous records;
- retain missing-sample and dropped-event markers;
- enforce per-source freshness and cross-modal skew limits;
- apply bounded reorder and queue limits;
- prevent a slow model stage from blocking visual stabilization or high-priority acquisition;
- emit an explicit insufficient-evidence state when required inputs are absent.

The existing OCSF envelope and stream ingress are reused. Any new contract must be additive and versioned, not a parallel uncoordinated timestamp scheme.

### 7.2 Persistent streaming state

The compute puck hosts the default persistent IIPE state. The state is bound to a user/session identity, exact model checkpoint, calibration revision, task context version and event-time watermark. On checkpoint change, calibration invalidation, clock epoch reset, topology/session handoff or detected state corruption, the runtime must either migrate a versioned compatible state or explicitly reset and re-establish context.

The visor remains a peer with local capture and presentation capability. It must not depend on the puck for local gaze capture, sensor safety, optical presentation or last safe display state.

### 7.3 Proposed service separation

| Service | Scheduling class | Data | Failure behavior |
|---|---|---|---|
| Acquisition and local tracking | Deterministic / highest priority | Raw sensor and pose data | Local safe/degraded operation |
| NIRA fast inference | Bounded real-time feature lane | Physiological windows/features | Null/abstain; never synthesize a command |
| IIPE fast state update | Bounded real-time inference | Typed evidence sequence | Keep previous state only within expiry; otherwise reset/abstain |
| WSM prediction | Best-effort bounded predictive lane | Canonical snapshot and candidate actions | Drop expired forecasts; canonical state unchanged |
| Semantic reasoning | Asynchronous | Task context and intent alternatives | Defer or request clarification |
| OS policy / CFR | Trusted action path | Command request and evidence | Deny, require confirmation or safe-state handling |

### 7.4 Latency definition

Record separately:
- sensor acquisition/window duration;
- feature extraction time;
- event transport and time-alignment delay;
- model execution time;
- end-to-end event-to-hypothesis latency;
- hypothesis-to-authorized-command latency;
- action dispatch and independently verified completion latency.

A neural window can take longer to acquire than the model takes to execute. Reporting only accelerator inference time is misleading. Real-time thresholds are established from measured task utility and false-activation requirements, not guessed from a model benchmark.

## 8. RT-JEPA–WSM interaction

IIPE emits intent hypotheses with evidence references and task-state context. WSM receives:
- canonical measured state snapshot and version;
- task state and topology epoch;
- verified executed action history only;
- candidate counterfactual actions explicitly marked as candidates;
- time-bounded evidence references and uncertainty.

WSM predicts possible next observations and state proxies under candidate actions. Predictions are written only to the predictive ledger. They may support a preview or help IIPE compare consequences, but they must not:
- become canonical world-state measurements;
- be fed back as if they were new sensor observations;
- create or modify an intent hypothesis without fresh evidence;
- authorize an action;
- count as proof that an external action succeeded.

Prediction residuals should be scored only when observed outcomes are independently available and sensor quality, timing, action execution and topology checks pass.

## 9. Personalization and online learning

Personalization is user-controlled, local-first and reversible. Start with bounded calibration vectors or small adapters; do not update the entire backbone silently during normal use.

Every update requires:
- explicit enrollment or user-approved adaptation mode;
- a current verified calibration record;
- provenance for the target label or correction;
- a shadow candidate evaluated against the active model;
- held-out drift/performance checks;
- a known-good checkpoint and rollback route.

A model prediction is never its own training label. A user's correction may be a label only when the interaction explicitly records that correction. Provider acknowledgements, execution receipts, user corrections and model hypotheses have distinct provenance.

Cross-user/federated training is a separate consent, security, privacy and poisoning-resistance programme. It is not enabled by default.

## 10. Evaluation programme

### 10.1 Interaction metrics

Report:
- intent event precision, recall, macro-F1 and confusion matrix;
- false activations per hour during genuine NO_INTENT exposure;
- abstention rate and risk–coverage curve;
- target-selection accuracy and target-switch errors;
- disambiguation frequency and correction burden;
- task completion time, failure/retry rate and interruption count;
- user workload and usability;
- per-user, per-session, per-device and per-condition results.

### 10.2 Calibration and uncertainty

Report negative log likelihood, Brier score, reliability diagrams and expected calibration error. Calibrate on a dedicated development/calibration partition, not the final test partition. Report risk at fixed coverage and coverage at fixed acceptable risk. Do not select thresholds after viewing final test results.

### 10.3 Causal and temporal integrity

Inject:
- packet delay, reorder, duplication and loss;
- clock offset, drift, reset and stale mapping;
- stale calibration and frame mismatch;
- missing modalities and sensor failure;
- repeated or contradictory commands;
- late/expired hypotheses;
- model process stalls and compute-puck disconnect;
- WSM prediction mismatch and unverified action outcomes.

Verify no future event leaks into an earlier inference, no predicted state becomes measured truth, no stale command is resurrected and no model bypasses OS/CFR authorization.

### 10.4 Required baselines

The primary product comparison is:
A. conventional pointer/touch/keyboard;
B. gaze only;
C. gaze + gesture / sEMG;
D. gaze + voice;
E. non-neural multimodal IIPE;
F. same system with EEG added.

All arms use matched participants, task protocol, split strategy and tuning budget. EEG is retained only if its incremental value survives artifact controls and justifies electrode burden, calibration, power, privacy and maintenance cost.

## 11. Training and release gates

| Gate | Deliverable | Acceptance |
|---|---|---|
| IIPE-0 | Dataset/event contract and ontology | Every label has provenance; missing and no-intent states explicit |
| IIPE-1 | Sequence builder and split audit | No participant/session/task/stimulus leakage under declared split regime |
| IIPE-2 | Rule and single-modality baselines | Reproducible reports with no-intent exposure |
| IIPE-3 | Causal GRU reference | Forward/streaming equivalence and future-leakage tests pass |
| IIPE-4 | Multimodal model comparison | Matched-budget comparison with conflict and abstention evaluation |
| IIPE-5 | Calibration and selective prediction | Locked thresholds and confidence intervals on untouched held-out data |
| IIPE-6 | Streaming replay | Event-time, expiry, p50/p95/p99 latency and failure injection measured |
| IIPE-7 | Shadow deployment | No autonomous action authority; candidate rollback verified |
| IIPE-8 | Integrated HCI study | Demonstrated task benefit against non-neural baseline |

### 11.1 Kill and narrow conditions

Stop or narrow a model when:
- the dataset cannot support the claimed label/task;
- participant/session leakage explains apparent performance;
- gains disappear with artifact, timing or context-shuffle controls;
- the model produces unacceptable false activations at useful coverage;
- calibration collapses under session/device shift;
- added modalities do not justify physical, privacy and cognitive cost;
- model execution overhead exceeds the interaction budget;
- results cannot be reproduced from the run manifest.

A negative EEG result does not invalidate the multimodal architecture. A negative IIPE neural increment can strengthen the case for gaze/sEMG/voice as the practical interaction route.

## 12. Current status and next execution order

This document defines the v0.28 architecture and gates. It does not claim the model has been trained or validated.

Immediate implementation sequence:
1. freeze the additive interaction event/sequence schema;
2. implement and test the leakage-safe sequence/split tooling;
3. train the event-sequence IIPE baseline on a permission-eligible, annotated interaction corpus;
4. audit NEMAR EEG and sEMG releases at file/event level before NIRA training;
5. train and evaluate modality-specific NIRA baselines independently;
6. connect NIRA outputs to IIPE through typed evidence adapters;
7. connect IIPE hypotheses to the existing OS intent-hypothesis and arbiter contracts;
8. attach RT-JEPA–WSM predictions as separate predictive evidence;
9. replay synchronized traces on the compute-puck/visor software topology;
10. run controlled human interaction evaluation only under appropriate ethics, consent and data governance.

No raw participant recordings or model weights are committed to Git. All evidence claims retain the repository's SIMULATED / BENCH-MEASURED / HUMAN-RECORDED / INTEGRATED-PROTOTYPE / QUALIFIED distinctions.


## 13. NIRA runtime and the typed neural-evidence ingress

The v0.28 runtime source includes a resident \`NIRAInferenceService\` for one configured modality/checkpoint. A service instance keeps the model loaded on the compute puck, while each session binds inference to a declared calibration and preprocessing revision. It checks the ordered channel map, sampling rate, source-clock uncertainty, event-time finality, session epoch, maximum window age, expiry, replay sequence and signal/channel/sample validity before inference.

A successful NIRA assessment carries:
- modality and task-class scores, explicitly uncalibrated;
- a learned embedding for a versioned downstream feature projector;
- candidate/window/stream/sequence identity;
- source clock domain/epoch and the clock-mapping reference;
- calibration and preprocessing references;
- acquisition-quality features and provenance;
- an explicit \`shadow_only\` / \`authority=none\` posture.

The bridge at \`src/oranthra/iipe/nira_adapter.py\` converts the assessment to an IIPE event only after a separately versioned projector supplies the common feature vector and per-feature mask. The feature dimension is checked, not guessed. The event role is hard-coded to \`neural_evidence\`; NIRA cannot claim \`command\`, \`target\` or \`activation\` by classification.

This establishes a strict progression:

\`\`\`text
raw EEG / sEMG
    -> acquisition + calibration + quality validation
    -> NIRA signal reconstruction
    -> NIRA shadow assessment + embedding
    -> reviewed dimension-specific feature projection
    -> IIPE typed neural_evidence event
    -> IIPE multimodal candidate assessment
    -> separate OS IntentArbiter over independent command/target/activation evidence
    -> IntentCommandBridge evidence recheck
    -> OS capability, risk, confirmation and permit boundary
\`\`\`

The projector architecture, output dimension, training objective and calibration protocol remain open decisions. They must be fixed by a measured, versioned experiment. Do not pad/truncate a neural embedding or treat NIRA class probabilities as interaction intent. The NIRA embedding itself is not proof of command intent.


## 14. OS hypothesis inbox: proposal persistence without evidence promotion

\`ORANTHRAOSRuntime.submit_intent_hypothesis\` accepts an \`os.intent-hypothesis.v1\` mapping and stores it in a separate \`IntentHypothesisStore\`. The inbox is bounded, TTL-aware and idempotent; it rejects future/expired records and detects \`intent_id\` reuse with different contents. The OS can retrieve active proposals by candidate for clarification or presentation.

The inbox is not the multimodal evidence registry. It does not create \`IntentEvidence\`, and \`IntentArbiter\` does not read from it. The command bridge still consumes only independently collected evidence through \`MultimodalInteractionCoordinator\`, checks candidate identity, freshness, evidence-role thresholds and temporal consistency, and then passes only the resulting assessment to the OS authorization layer.

Therefore the live chain is explicitly two-phase:

1. **Hypothesis phase:** IIPE proposes a semantic action/target interpretation and the OS stores/displays it for clarification. It remains \`unclassified\`, \`needs_disambiguation\`, and non-authoritative.
2. **Commitment/authority phase:** direct command evidence, calibrated spatial target evidence, and explicit activation evidence are collected independently; the OS evidence arbiter and command bridge re-check them; CFR performs capability, risk and confirmation decisions.

A hypothesis may be useful even when it cannot be committed. That separation is intentional.


## 15. Training sequence identity and hidden-state isolation

The IIPE training pack now enforces a strict grouping invariant: **one sequence ID corresponds to one candidate ID**. A sequence may contain many source events and modalities, but it cannot contain two different interaction candidates. If a participant/session contains multiple intent candidates, each candidate receives a separate sequence ID and independent temporal state for training/replay.

The sequence pack preserves candidate identity both as a sequence-level scalar and as a per-event trace. The trainer verifies:
- every actual event's candidate ID equals its sequence-level candidate ID;
- padded positions have empty event/candidate IDs;
- candidate identity in the split TSV exactly matches the NPZ;
- the same sequence and candidate cannot be silently reassembled across a different participant/session/task/stimulus context.

Invalid or low-quality events are not padding: they retain their event and candidate identities but have their signal-validity mask set false. This distinction keeps missing measurements, rejected evidence and absent events epistemically separate.
