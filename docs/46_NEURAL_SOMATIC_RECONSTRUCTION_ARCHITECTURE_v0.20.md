# Neural and somatic reconstruction architecture v0.20.0

## Scope and premise

NIRA reconstructs task-relevant information from neural and neuromotor measurements and feeds IIPE. It never authorizes actions. The problem is difficult because both the biological pattern-to-information mapping and the receiver/acquisition chain are difficult; neither difficulty makes it impossible. Sensor geometry, analogue front-end, calibration, signal quality, temporal prediction and task-conditioned decoding must be designed together.

## Physical channels

| Channel | Measurement/use | Distinct limitations |
|---|---|---|
| EEG | scalp potentials; neural state, motor/ERP and restricted imagined-speech research | low SNR, volume conduction, montage, EOG/EMG/motion artifacts, session drift |
| MEG | magnetic field; sequence research reference | expensive, non-wearable controlled setup |
| sEEG/ECoG/intracortical | invasive potentials; high-bandwidth clinical speech/motor | invasive evidence, not consumer transfer |
| sEMG | muscle electrical activity; gesture, movement, silent articulation | contact, placement, crosstalk, fatigue, motion |
| FMG/strain | pressure/tissue deformation; force and muscle bulk | strap tension and re-donning |
| MMG | mechanical vibration; complementary motor evidence | weak amplitude and mechanical coupling |
| A-mode ultrasound | acoustic tissue reflections; muscle morphology/kinematics | coupling, placement, power, packaging |
| Optomyography | optical tissue response; movement/muscle state | skin/ambient and geometry |
| EOG/gaze | ocular electrical signal / gaze estimate | calibration, drift and Midas-touch |
| IMU | acceleration/angular velocity; movement reference and artifact covariate | bias, drift, mounting |
| Voice | acoustic signal; explicit language input | noise, privacy and social context |

These are not interchangeable raw channels. Each needs its own physical conditioning and representation before semantic fusion.

## Measurement chain

Biological source → electrode/transducer interface → analogue front-end → anti-alias filter/ADC → sample clock and channel map → calibration → quality/artifact estimator → modality encoder → causal temporal model → task-conditioned reconstruction → partial sequence/trajectory with uncertainty → evidence-anchored contextual correction → IIPE packet.

For EEG, x(t)=L j(t)+a_ocular+a_muscle+a_motion+n_AFE+n_env. Classifier improvements cannot recover information destroyed by poor contact, insufficient bandwidth, saturation or aliasing.

Measure at the input plane: electrode material/geometry, impedance, reference/ground, input impedance, input-referred noise, CMRR versus frequency, gain/filter response, ADC resolution/range/rate, anti-alias behaviour, clipping, crosstalk, interference, clock accuracy and mechanical coupling.

## Model decomposition

1. Signal-quality/artifact model.
2. Source-specific multi-scale temporal encoder.
3. Self-supervised masked/contrastive/JEPA-style representation learner.
4. Task-conditioned decoder: CTC/RNN-T for sequence; regression for kinematics; classification for restricted vocabularies; null and event-boundary heads.
5. Predictive latent state model.
6. Context-assisted correction, with inserted/changed units explicitly marked as context-conditioned.
7. Calibration and abstention.

Compare linear/Riemannian, TCN, GRU/LSTM, Conformer, CTC/RNN-T, multiscale biosignal tokenization and JEPA-style predictive encoders. Do not select a model by average window accuracy alone.

## Continuous semantics

Decoder state persists across chunks. Output carries evidence IDs, sample range, clock mapping, calibration and model version, inference stage, provisional/committed status and revision reference. Provisional output may be revised; committed history is not silently rewritten. Gaps, late packets, dropout, stale calibration and clock uncertainty are explicit. Abstention is supported.

Motor state, gesture, phoneme/token, text sequence, acoustic reconstruction and semantic instruction are different target tasks. Imagined vowel classification is not free-form thought decoding; silent articulation EMG is not EEG imagined speech.

## Somatic fusion

Start with sEMG+IMU. Add one complementary transducer at a time: FMG/strain, ultrasound or optomyography. Keep primary-only baselines and matched user/session splits. Retain an extra modality only if incremental reliability/robustness justifies power, calibration, cost and maintenance.

## Dataset priorities

- NEMAR nm001812 v1.0.2: 15 participants, 64-channel EEG, approximately 21 h, five overt/imagined commands, CC BY 4.0; current BIDS conversion lacks per-trial events.tsv—recover upstream FIF annotations.
- NEMAR nm001794 v1.0.2: 31 participants, 14-channel EEG at 128 Hz, envisioned digits/letters, CC BY 4.0.
- NEMAR nm000257 v1.0.3: six participants, three imagined words and one session; license other-open, inspect exact terms.
- NEMAR nm001437 v1.0.0: 20 participants, facial/submental six-channel sEMG, five sessions, 100 silent-articulation words; 2,048 Hz acquired then 512 Hz processed; CC BY 4.0.
- emg2pose: 193 participants, ~370 h, 2 kHz sEMG/hand joint angles; data CC BY-NC-SA 4.0.
- NinaPro: multiple sEMG/kinematic/inertial/force databases; pin each separately.
- NEMAR nm000165/nm000155: HD-sEMG and motor-unit/force references; current NEMAR releases list CC0 BY 4.0.
- nm001012/VocalMind: single-participant sEEG clinical references only.

Full version, DOI, access and license details are in datasets/catalog_v0.20.json.

## Required new data

ORA-NEURAL-01: receiver characterization and repeated montage. ORA-SOMATIC-01: sEMG+IMU plus one optional transducer; include don/doff, posture, sessions, null blocks and kinematic ground truth. Public data rarely include full AFE transfer function and hardware clock metadata.

## Evaluation

Sequence CER/WER/token error; kinematic MAE/RMSE/path and endpoint error; false activations/hour; Brier/log loss/ECE and risk-coverage; subject/session/device generalization; p50/p95/p99 latency, energy/task, data rate, thermal and recovery; human correction/workload/interruption.

No adjacent windows from one subject/session cross train/test. Compare signal-only and context-assisted outputs with shuffled/mismatched context controls. No trained NIRA model, human performance result or custom receiver board is claimed in v0.20.
