# ORANTHRA — NIRA, IIPE and Engine Intelligence Training Programme v0.26

**Document:** ORA-ML-026  
**Status:** training architecture and experiment protocol; no trained weights or real-user performance result is claimed.  
**Scope:** BCI/neural and somatic models, cross-modal intent interpretation, optical/spatial estimation, model governance and runtime integration.

## 1. Governing principle

ORANTHRA does not need one giant model that directly controls every sensor, display, device and application. It needs a set of specialized, replaceable intelligence engines that communicate through typed evidence, hypotheses and proposals.

Model intelligence must improve interpretation and task continuity without becoming an authority system. It must also be useful when one modality is absent, degraded or deliberately disabled.

The model system is organized around five distinct questions:

1. What did the physical sensor actually measure?
2. What information can be reconstructed from that measurement?
3. What does the combined evidence suggest the person intends?
4. What interaction or computation would best support that intention?
5. What is permitted, and did the requested effect actually occur?

No one model owns all five questions.

## 2. Current state: what exists and what does not

Existing ORANTHRA work defines:
- Neural Acquisition Engine (NAE) and BCI engine separation.
- NIRA signal reconstruction and typed hypothesis output.
- IIPE cross-modal interpretation and hypothesis scoring.
- AIE, GIE/CIE, OIS/SIE and ODE engine boundaries.
- Synthetic IIPE/NIRA evaluation references, CTC decoding, data permission gates, participant split audits and calibration metrics.
- KEI's persistent intent and finite kernel graph proposal.
- OS intent evidence, intent hypothesis, intent assessment and command-handoff schemas.

The existing IIPE/NIRA reference increment is deterministic evaluation/decoder code using synthetic fixtures; it is not a trained multimodal model. No NIRA model weights, participant training result, production dataset pipeline, user-specific model or trained optical model are established by this branch. No physical BCI receiver or real-user study is claimed.

This programme creates the trainable architecture, experiment design, manifests and runtime acceptance boundary. Training itself requires a pinned, permission-eligible dataset and an available reproducible GPU environment.

## 3. Engine responsibilities

| Engine | Trainable/inferential responsibility | Runtime output |
|---|---|---|
| NAE | Not a learned engine; physical acquisition chain and measurement integrity | timestamped source samples, channel map, acquisition quality and gap/artifact records |
| NIRA | source-specific neural/somatic signal encoding and task-conditioned reconstruction | partial sequence, motor/neuromotor state, event hypothesis or NONE/ABSTAIN with evidence |
| OIS/SIE | eye/ocular state, gaze, pose/localization and spatial estimation | target/pose hypotheses with frame, covariance, calibration and validity |
| AIE | audio representation and speech/voice evidence | time-bounded acoustic/linguistic evidence |
| GIE/CIE | gesture and conventional interaction evidence | typed interaction observations |
| IIPE | evidence-conditioned multimodal interaction and instruction interpretation | ranked intent hypotheses, alternatives, conflict/abstain reason and evidence references |
| Interaction Compiler | deterministic/learned presentation selection only after comparison | present / ask / observe / defer / no-op proposal |
| KEI | persistent intent and task continuity; bounded model/kernel composition | finite typed task/kernel graph tied to an intent and state snapshot |
| KSOI | resource and placement policy | candidate execution placement and reservation request |
| CFR | authority and commitment | grant/deny/permit/receipt; never a model output |

ODE remains the outgoing display/optical engine. Its world registration, interlock and presentation admission are deterministic and separately tested. A learned semantic or gaze model cannot directly enable the optical source.

## 4. NIRA model decomposition

The measurement chain is:

[
	ext{transducer} ightarrow 	ext{AFE/anti-alias} ightarrow 	ext{ADC}
ightarrow 	ext{sample clock} ightarrow 	ext{integrity/quality}
ightarrow 	ext{modality encoder} ightarrow 	ext{temporal model}
ightarrow 	ext{task decoder} ightarrow 	ext{calibration/abstention}.
]

The physical streams must remain distinct:
- EEG: low-amplitude scalp potentials with montage, volume-conduction, contact, motion and ocular/muscle artifact constraints.
- EOG: ocular electrical events, drift and blink evidence.
- sEMG: muscle electrical activity for motor/silent-articulation tasks, with contact, placement, crosstalk and fatigue effects.
- IMU: movement and artifact covariate, not interchangeable neural evidence.
- FMG/strain, MMG, ultrasound and optomyography: potential complementary somatic streams, each with different transduction and calibration.
- Gaze/eye camera: optical sensing, separate from EOG.
- Voice: explicit linguistic input, not neural evidence.

### 4.1 Model blocks

**A. Signal-integrity and quality estimator.** Detect clipping, missing samples, contact degradation, channel failure, saturation and artifact conditions. Output a structured quality vector and missing-data mask. Do not compress it into a universal confidence scalar.

**B. Modality-specific encoders.** Start with separately parameterized EEG/EOG/sEMG/IMU encoders. Compare linear/Riemannian baselines, shallow temporal convolution, multiscale TCN, GRU/LSTM and compact Conformer/state-space variants. The architecture must tolerate channel masks and variable-length windows.

**C. Self-supervised temporal representation.** Evaluate masked-signal prediction and predictive latent objectives (JEPA-style) only where they improve held-out task performance and sample efficiency. Avoid claiming that predictive latent quality equals semantic understanding.

**D. Task-specific decoder.** Select the target that the dataset actually labels:
- restricted command classes with explicit NONE/ABSTAIN;
- CTC or RNN-T sequence reconstruction where temporal labels justify it;
- kinematic regression for movement/pose;
- event detection for blink, gesture or motor onset;
- trajectory/continuous state only with proper ground truth.

**E. Context-assisted reconstruction.** Context can disambiguate partial outputs, but every inserted or changed token must be labelled as context-conditioned and linked to the original signal-only hypothesis. Context must never rewrite measured evidence.

**F. Calibration and selective prediction.** Return posterior/logit evidence, calibrated uncertainty, coverage eligibility, null/abstain status and version. Use held-out calibration data. A high model score is not proof of intention or permission.

### 4.2 NIRA information boundary

Motor state, gesture, phoneme, token, text sequence, acoustic reconstruction and semantic instruction are different target tasks. An EEG imagined-vowel classifier is not unrestricted thought decoding. An sEMG silent-articulation recognizer is not an EEG decoder. Clinical invasive recordings must not be presented as evidence of consumer transfer.

The near-term wearable hypothesis is peripheral and multimodal: sEMG for motor/silent articulation, gaze for target, EOG for ocular events, voice for open-vocabulary interaction, and camera/IMU for context and artifact control. EEG is an optional experimental addition whose incremental contribution must survive artifact controls and matched baselines. If it does not, omit it from the product path.

## 5. IIPE cross-modal architecture

IIPE consumes typed modality outputs rather than concatenating untyped raw streams.

For modality (m), the evidence packet contains:
[
E_m=(z_m,;t_m,;sigma_{t_m},;q_m,;c_m,;cal_m,;prov_m,;expiry_m),
]
where (z_m) is the modality representation, (t_m) is event time, (sigma_{t_m}) is clock uncertainty, (q_m) is structured acquisition quality, (c_m) is that engine's calibrated semantic estimate, and (cal_m/prov_m) identify calibration and provenance.

IIPE aligns only compatible event-time windows and preserves each modality's quality and uncertainty. Use modality-specific encoders with a late/gated fusion baseline; evaluate cross-attention or set-transformer fusion against it at equal capacity.

A candidate interaction distribution may be written:
[
p(amid E_{1:M},W,T)=f_	heta(E_{1:M},W,T),
]
where (W) is task-relevant world context and (T) is the current task snapshot. The function must support multiple alternatives, disagreement and a NONE/ABSTAIN state.

Do not multiply modality probabilities under a naive conditional-independence assumption. EEG/EOG/EMG and movement covariates share artifacts and common causes. Evaluate joint models, late fusion, gated fusion and explicit conflict detection under matched participant/session splits.

IIPE's output is a hypothesis. It does not create a committed intent, operation binding, capability, risk class, confirmation or permit.

## 6. Training objectives

Use task-specific heads and ablations. A candidate NIRA objective is:

[
L_{NIRA}=
\lambda_{mask}L_{mask}
+\lambda_{pred}L_{pred}
+\lambda_{task}L_{task}
+\lambda_{temporal}L_{temporal}
+\lambda_{null}L_{null}
+\lambda_{cal}L_{cal}.
]

- (L_{mask}): reconstruction/prediction of masked samples or tokens; only where masks do not create label leakage.
- (L_{pred}): future-latent or temporal prediction objective.
- (L_{task}): CTC, classification or regression loss appropriate to the labelled task.
- (L_{temporal}): causal chunk continuity and event-boundary consistency.
- (L_{null}): explicit no-intent/background/abstention supervision.
- (L_{cal}): probability calibration or proper scoring objective on development data.

A candidate IIPE objective is:

[
L_{IIPE}=
\alpha L_{intent}
+\beta L_{alignment}
+\gamma L_{conflict}
+\delta L_{abstain}
+\eta L_{calibration}.
]

Use contrastive alignment only with correct event-time pairing and hard negatives; shuffled or delayed pairs are important controls. Calibration should be evaluated separately by task, modality, user/device domain and operating condition. Loss weights are experimental parameters, not established constants.

## 7. Data engineering and governance

Every dataset release is pinned by source, exact version, DOI/URL, access path, license, consent terms, task purpose, participant/session inventory, modality, sampling rate, channel map, units, event-label availability, preprocessing history and file hashes.

Before using a dataset:
1. inspect the original paper, BIDS sidecars and exact release;
2. verify license and purpose eligibility for training, validation, test and distribution;
3. recover original event annotations when conversions omit them;
4. retain raw recordings outside Git;
5. record conversion code/version, filters, resampling and event-time transformations;
6. create split manifests before windowing;
7. keep null/no-intent blocks and unusable recordings, with explicit exclusion reasons;
8. record participant withdrawal/deletion and derivative/checkpoint policy.

Existing candidate anchors in the repository dataset atlas include NEMAR EEG/EMG releases, NinaPro, emg2pose and motor-unit/force reference datasets. Their exact version, license, field coverage and intended use must be rechecked in the experiment manifest; the atlas is not blanket authorization.

### 7.1 Split integrity

- No adjacent windows from the same participant/session may cross train/validation/test.
- Prefer participant-disjoint test for cross-user claims.
- Use held-out future sessions for personalization and session-drift claims.
- Keep stimuli, prompts and repeated trial variants grouped where label leakage is possible.
- Fit normalizers, channel selection, calibration and thresholds on training/development only.
- Never use test-set performance to select architecture, threshold or checkpoint.
- Report every excluded participant/session and the reason.

For subject-specific adaptation, use a predeclared enrollment/calibration session and a later untouched test session. Report calibration time and performance retention, not only best-session accuracy.

## 8. Ablation and baseline order

1. Dataset integrity and event-label audit.
2. Signal-only simple baseline: regularized linear/Riemannian or task-appropriate conventional model.
3. Modality-specific NIRA encoder with explicit null class.
4. Artifact covariate controls: EOG/EMG/IMU/motion and time-/label-shuffle controls.
5. Session-held-out and participant-held-out evaluation.
6. Context-assisted reconstruction versus signal-only reconstruction.
7. IIPE late fusion.
8. IIPE gated/cross-attention fusion at matched parameter and tuning budget.
9. Per-user bounded adaptation versus no adaptation.
10. Quantization and deployment benchmark, including host/transfer overhead.

Remove a modality if its incremental contribution disappears after artifact control or fails to justify power, maintenance, privacy and calibration overhead.

## 9. Evaluation metrics

| Objective | Required metrics |
|---|---|
| Discrete intent | event-level precision/recall/F1, confusion matrix, false activations/hour |
| Sequence reconstruction | CER, WER or token error; latency and revision rate |
| Motor/kinematic output | MAE/RMSE, trajectory/path error, endpoint error |
| Selective prediction | coverage, risk-coverage curve, abstention rate |
| Calibration | Brier score, log loss, ECE and reliability diagram |
| Generalization | participant/session/device/task/stimulus held-out performance |
| Streaming behavior | p50/p95/p99 latency, chunk delay, jitter, dropped-sample recovery |
| Deployment | memory, throughput, energy per accepted task, thermal and network overhead |
| Human factors | correction effort, false activation burden, interruption, task completion and workload |

A zero false activation in a short test is not evidence of a negligible false-activation rate. Report exposure duration and confidence intervals for each condition.

## 10. Personalization and continual learning

The baseline model must work without uploading raw neural/somatic data. Personalization is an explicit, user-controlled layer:
- per-user calibration parameters or small adapters;
- local feature/statistic updates where possible;
- an immutable record of model and calibration versions;
- rollback to a known-good model;
- drift detection and a defined re-calibration state;
- no silent online update from an unverified outcome.

Do not use a user's correction as automatic ground truth unless the interaction explicitly records that correction. User corrections, model hypotheses, provider acknowledgements and independently verified outcomes have different provenance.

Federated learning is a future option, not a default. It requires update authentication, data rights, leakage/privacy analysis, poisoning resistance, participant-level evaluation and a rollback path.

## 11. Model serving and OS integration

Each model result must include:
- model ID, version and artifact digest;
- task and intent reference;
- input evidence references and sample/sequence ranges;
- source device, event time, clock mapping and uncertainty;
- calibration reference and quality objects;
- inference stage: direct, derived, context-conditioned or predicted;
- alternative hypotheses, null/abstain state and expiry;
- resource placement and execution receipt.

NIRA/IIPE results enter OS intent evidence/hypothesis contracts. They do not pass directly into `os.command_request`. The existing Intent Arbiter rechecks evidence at the use point; a reviewed operation binding supplies capability and risk; CFR alone evaluates authority. Completed task state requires independent outcome evidence.

For real-time interaction, separate local fast paths from asynchronous reasoning:
- R0: capture, quality, null/abstain, short-horizon inference and immediate fallback.
- R1: nearby multimodal fusion and moderate perception.
- R2: complex scene understanding and large reasoning workloads.
- Remote: offline training or explicitly permitted non-critical inference only.

No long-running model invocation may sit in the optical capture-to-photon stabilization path or hardware safety path.

## 12. Reproducible run manifest

Every training run records:
- run ID, model role/ID/version and source commit;
- architecture/configuration hash, dependencies and hardware;
- dataset source/version/license/permission references and manifest hashes;
- participant/session/task split manifest hash;
- preprocessing and event-time mapping version;
- seed, optimizer, schedule, batch size, loss weights and checkpoint selection rule;
- logs, metrics, confidence intervals, calibration and risk-coverage results;
- model artifact digest, export/quantization parameters and deployment tests;
- failures, exclusions, limitations and independent review state.

Raw participant data and model weights remain outside Git unless explicit rights and security policy permit distribution. Git contains source, manifests, experiment code and non-sensitive summaries.

## 13. Work packages

| WP | Deliverable | Acceptance condition |
|---|---|---|
| ML-026-01 | Dataset provenance and rights audit | exact versions, licenses, task eligibility, event coverage and hashes |
| ML-026-02 | Subject/session split builder | automated leakage audit before windowing |
| ML-026-03 | NIRA signal-only baseline | simple model, null intervals, baseline metrics and reproducible manifest |
| ML-026-04 | NIRA temporal encoder comparison | equal-budget TCN/GRU/Conformer or state-space ablation |
| ML-026-05 | Artifact and modality increment analysis | gain survives artifact controls and held-out sessions |
| ML-026-06 | IIPE late/gated fusion comparison | evidence/time conflict and abstention tests |
| ML-026-07 | Probability calibration and false-activation gate | locked validation thresholds and held-out risk-coverage report |
| ML-026-08 | R0/R1 serving and offload profile | measured end-to-end p95, memory, energy and privacy behavior |
| ML-026-09 | Independent red-team | leakage, shortcut learning, domain shift and authority bypass review |

## 14. Kill conditions

Stop or narrow an approach when:
- labels are insufficient to support the claim;
- gains vanish under participant/session-held-out evaluation;
- EEG contribution disappears after EOG/EMG/movement artifact controls;
- context-assisted output only improves because context leaks the answer;
- false activations exceed the locked risk budget at useful coverage;
- calibration fails under device/session shift;
- extra modalities do not justify their physical and privacy cost;
- end-to-end deployment overhead erases the model's measured benefit.

A negative finding is a valid result and may remove a modality or model family from the product plan.

## 15. Current execution status

The current repository contains synthetic IIPE/NIRA evaluation references and a dataset atlas. This increment defines the training and serving architecture, but does not include real participant data, a dataset-specific training loader, trained weights, GPU execution or held-out results. No training performance is claimed.

The next executable ML action is ML-026-01: audit the exact candidate dataset versions and event annotations, then create participant/session split manifests. Only after that should a small signal-only baseline be trained. This prevents expensive models from being trained on invalid labels or contaminated splits.
