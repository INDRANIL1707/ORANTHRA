# BCI-02 — Closed-Loop Inference, Calibration and Evaluation

Document ORA-BCI-002 · Revision 0.2 · Research protocol and software/hardware contract proposal.

## 1. Core distinction

The neural acquisition engine reports measurements. The BCI engine constructs a calibrated belief about task-relevant state or intent using signal quality, context, target and interaction history. Its output is a typed hypothesis with expiry and an explicit NONE/ABSTAIN state. It is not a hardware command.

## 2. Observation model

A scalp EEG measurement is x_eeg(t)=L j(t)+a_ocular(t)+a_muscle(t)+a_motion(t)+a_env(t)+n(t), where L is the lead-field operator and j denotes distributed sources. Artifacts are frequency-, montage- and movement-dependent.

The multimodal observation is o_t={EEG,EOG,sEMG,gaze,IMU,vision,audio,context}. The inference target is p(y_t | o_≤t, context), not p(y_t | EEG) alone. Fusion includes artifact covariates because EEG/EOG/EMG are not conditionally independent under motion and muscle contamination.

## 3. Two-stage interaction model

1. Evidence construction: each modality emits a quality-bearing observation/window. Missing samples, poor contact, timestamp uncertainty and out-of-distribution indicators remain explicit.
2. Intent hypothesis: a temporal fusion model estimates a distribution over intent classes plus NONE/ABSTAIN, with target, source modalities, calibration revision, uncertainty, capture window and expiry.

Policy combines the hypothesis with consequence, scope and user confirmation. Simplified expected utilities: U_exec=pB−(1−p)C, U_ask=pB−c_q, U_ignore=0. Authorization threshold depends on error consequence C, not classifier confidence alone.

## 4. EEG incremental-value experiment

**Arm A — non-neural baseline:** gaze/vision target, sEMG gesture, EOG events, IMU/motion, task context and task-appropriate voice.

**Arm B — baseline plus EEG:** same users, task, split strategy, model class and tuning budget; add eyewear-accessible EEG montage.

**Arm C — diagnostic controls:** EEG-only comparison, time/label-shuffled EEG, artifact-regressed EEG, montage comparison and full-cap laboratory reference where available.

Primary estimator: held-out log-score gain Delta-l = mean[log q_B(y|x) − log q_A(y|x_without_EEG)]. This is decoder-relative incremental value, not direct conditional mutual information. Use subject/session-aware bootstrap or hierarchical intervals. Pre-register practical minimum effect delta; a positive point estimate is insufficient if the interval includes zero or artifact controls remove the gain.

## 5. Calibration and transfer

Report accuracy with negative log likelihood, Brier score and expected calibration error. Separate training, calibration and evaluation sessions. Report within-session, cross-session and cross-user generalization. Personalization may adapt a bounded low-dimensional component but must monitor drift and preserve held-out evaluation.

## 6. False activation exposure

A zero-event observation over T hours has approximate 95% upper event-rate bound 3/T under Poisson/rule-of-three approximation. Zero events in 30 h supports only an upper bound near 0.1/hour for that specific tested condition; it does not prove universal performance. Account for each test stratum separately.

## 7. Hardware/BCI boundary contract

NAE supplies sample timestamps, clock domain/epoch, sequence, channel map, calibration, contact quality, saturation flags and gap markers. BCI cannot repair missing provenance by guessing. Resampling retains mapping to original capture-time samples and method. IntentHypothesis includes unique ID, capture window/domain, posterior including none, target/source modalities, quality, model/calibration revision, uncertainty, expiry and confirmation requirement.

## 8. Research boundary

Neuralink's official VOICE study describes an investigational N1 speech-restoration programme using signals from speech motor cortex. Company-reported rates are participant/protocol-specific and are not a performance proxy for scalp EEG or ORANTHRA's non-invasive path. The first ORANTHRA baseline prioritizes peripheral and ocular channels; EEG is tested for incremental value, passive-state estimation or error-related feedback, not assumed to provide open-vocabulary thought-to-command input.
