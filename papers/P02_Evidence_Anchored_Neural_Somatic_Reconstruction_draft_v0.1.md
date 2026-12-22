# Evidence-Anchored Predictive Reconstruction for Continuous Neural and Neuromotor Interaction

**Status:** methods and architecture draft; no trained ORANTHRA result claimed.

## Abstract

Non-invasive neural and neuromotor interfaces are constrained jointly by biological pattern-to-information mapping and by instruments that measure the activity. We propose a continuous reconstruction architecture separating source-specific transduction, receiver characterization, signal-quality estimation, temporal representation, task-conditioned decoding and context-assisted correction. A dual-rail output preserves measured evidence separately from provisional reconstructed units and context-conditioned hypotheses. The model maintains state across windows, exposes provisional and committed outputs, supports explicit revisions and abstains when evidence is insufficient or contradictory. We define evaluations across imagined-speech EEG, overt/imagined command tasks, facial silent-articulation EMG and sEMG-to-kinematics. Primary outcomes are sequence error, calibration, false activation/hour, cross-session generalization, receiver perturbation robustness, latency and energy. This is a proposal pending reproduction and physical measurement.

## 1. Problem

Two challenges must be separated: biological activity is a distributed, task-dependent and weakly observable source; the acquisition chain can attenuate, distort, alias, saturate or contaminate it. A better classifier cannot recover information destroyed by electrode/contact and analogue front-end failure. Model and receiver therefore need co-design.

For EEG, x(t)=L j(t)+a_ocular+a_muscle+a_motion+n_AFE+n_environment. Receiver characterization includes electrode material/geometry, contact impedance, reference configuration, input-referred noise, CMRR versus frequency and impedance imbalance, gain/filter response, ADC resolution/range/rate, clipping, crosstalk, clock accuracy and mechanical coupling.

## 2. Model architecture

NIRA contains seven roles:
1. quality/artifact estimator;
2. modality-specific multi-scale encoder;
3. self-supervised temporal representation learner;
4. task-conditioned sequence/trajectory decoder;
5. predictive latent state model;
6. context-assisted reconstruction;
7. calibration/abstention.

Compare linear/Riemannian, TCN/GRU/LSTM, Conformer, CTC/RNN-T, multiscale biosignal tokenizer and JEPA-style predictive encoder.

A candidate objective is:

L = λ_rec L_reconstruction + λ_seq L_sequence + λ_pred L_predictive + λ_cal L_calibration + λ_bound L_boundary + λ_reg L_regularization.

Boundary loss captures onset/offset and null/no-intent intervals. Avoid stimulus timing or future-label leakage.

## 3. Continuous semantics

Every output unit carries evidence references and sample ranges, source sensor, clock domain, calibration/model version, inference stage, probability/calibration metadata, provisional/committed status, revision link and expiry. New chunks can revise provisional output but not silently rewrite committed history. Inserted/changed tokens are marked context-conditioned. Signal-only and context-assisted scores are separate.

Targets include motor state, gesture, phoneme/token, continuous text, acoustic reconstruction and semantic instruction. These are distinct tasks. Imagined-vowel classification is not free-form thought decoding; silent articulation EMG is not EEG imagined speech.

## 4. Dataset and experiment plan

Start with NEMAR nm001812 after event recovery; nm001794 for envisioned symbols; nm000257 for small-vocabulary imagery; nm001437 for five-session facial sEMG; emg2pose/NinaPro for sEMG pose; nm001012/VocalMind only as invasive clinical references. Dataset rights and exact versions are recorded in datasets/catalog_v0.20.json.

Experiments: reproduce signal-only baselines with participant/session splits; implement causal chunk-state decoding; characterize receiver perturbations from measured AFE transfer; add context with shuffled/mismatched controls; add one complementary somatic channel after sEMG+IMU baseline; report null/FAR, calibration, drift, dropout, latency and energy.

## 5. Falsification

The architecture is not supported if context fails to improve held-out users/sessions, if semantic insertion rises without evidence, if adaptation is excessive, or if receiver/placement variation dominates the learned representation. Invasive neural results do not imply consumer non-invasive capability.

No production thought decoder or hardware-validated receiver is claimed.
