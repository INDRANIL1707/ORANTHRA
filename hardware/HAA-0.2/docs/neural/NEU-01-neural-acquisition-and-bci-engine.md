# NEU-01 — Neural Acquisition and BCI Engine Architecture

Document ORA-NEU-001 · Revision 0.2 · Research architecture and bench specification. Scope: non-invasive EEG/EOG/sEMG acquisition and multimodal BCI interaction. No implant design or clinical efficacy claim.

## 1. Neural Acquisition Engine is not the BCI Engine

**Neural Acquisition Engine (NAE):** electrode/skin interface, input protection, reference/bias, low-noise AFE, anti-aliasing, ADC, local acquisition clock, sample buffer, electrode-contact/impedance monitor, power/EMI design, local MCU/DSP and OCSF adapter. Its output is a calibrated, timestamped measurement stream with quality and missing-sample semantics. It does not infer thoughts or authorize actions.

**BCI Engine:** signal-quality estimation, artifact covariates, preprocessing, representation encoders, temporal inference, multimodal association, user/session calibration, uncertainty calibration, null/reject option, feedback/correction and typed intent-hypothesis export. BCI is not EEG-only.

## 2. Evidence boundary and product posture

The likely near-term non-invasive wearable interaction path is peripheral and multimodal: sEMG for motor intent, gaze for target, EOG for ocular events, voice for open vocabulary and cameras/IMU for context/motion. Scalp EEG is limited by volume conduction, low amplitude, contact, motion artifact, restricted eyewear montage and between-session/user variation.

Invasive systems have different neural access and clinical/surgical constraints. Neuralink N1/VOICE is an investigational intracortical system, not a drop-in reference for external EEG. The native first-generation ORANTHRA path is non-invasive. Future medically governed devices enter through a separately reviewed external adapter.

The system must remain useful if EEG contributes no incremental interaction value. That is a valid falsifiable result.

## 3. Physical acquisition partition

**NAE-E:** EEG/EOG head/ear module optimized for microvolt signals, high input impedance, low input-referred noise, reference/bias control, electrode-contact quality and stable sample timing.

**NAE-M:** sEMG wrist/forearm module optimized for larger/faster muscle signals, motion/contact changes and channel synchronization; include local IMU where useful.

**H3 eye tracker:** inward NIR camera/illumination producing pupil/corneal features and gaze estimates; it is separate from EOG.

First bench preserves analog-domain separation even if future mechanical packaging integrates modules.

## 4. Electrode research

- Wet Ag/AgCl: laboratory reference, stable prepared contact; burdens are prep/gel/drying.
- Dry spring/comb: reusable and don/doff friendly; impedance, hair, pressure, motion and comfort variability.
- Semi-dry/conductive elastomer: potentially improved contact without free gel; sweat/material/cleaning/pressure open.
- Ear/post-auricular: concealable; restricted montage and anatomy variation.
- Forehead/temple: eyewear-compatible but facial muscle/ocular artifact and limited cortical access.

Measure electrode force, motion contact stability, don/doff repeatability, skin comfort and per-session position. Low impedance alone is not proof of neural SNR. Eyewear-accessible montage must not be assumed to reproduce full-cap sensorimotor/occipital channels.

## 5. EEG/EOG analog front-end

Requirements: high input impedance, low bias current, low input-referred noise, high real-world CMRR, controlled differential range for offsets/transients, programmable gain without artifact saturation, anti-alias filtering, ESD/input protection, reference/bias stability, simultaneous sampling or bounded skew, contact/lead-off measurement and battery-isolated human recording.

TI ADS1299 is an evaluation reference, not frozen BOM. Nominal 24-bit word length is not 24 effective bits. Use datasheet noise, gain, bandwidth, offset, common-mode, reference and power conditions in budget.

## 6. sEMG analog front-end

Use separate gain/filter configuration: differential acquisition/high CMRR, movement-transient headroom, electrode contact monitoring, initial band exploration around 10–450/500 Hz and 1–4 kS/s per channel depending on task and antialias requirements. Compare raw waveform and envelope features. Do not reuse EEG gain/filter settings blindly.

## 7. Initial sampling envelopes

| Signal | Initial band | Sampling sweep | Notes |
|---|---|---|---|
| EEG | ~0.5–40/45 Hz | 250/500/1000 SPS | Paradigm and artifact handling decide edges |
| EOG | ~0.05–30 Hz | 250/500/1000 SPS | Drift/baseline require care |
| sEMG | ~10–450/500 Hz | 1000/2000/4000 SPS | Evaluate raw and envelope paths |
| IMU | device-specific | 200–1000 Hz | Motion/artifact reference role |

These are experiment envelopes, not universal optimal settings.

## 8. Noise and EMI budget

First-order independent-noise estimate: sigma_total² = sigma_AFE² + sigma_electrode² + sigma_resistor² + sigma_quantization² + sigma_alias² + sigma_coupled². Correlated common-mode and artifact terms must be treated separately. ADC input-referred LSB is full-scale divided by gain and 2^ENOB; use measured ENOB/noise, not nominal bits.

PCB must separate high-impedance analog inputs/reference/bias from clocks, SPI, switching regulators, display drivers, camera links and RF. Measure input noise PSD with display/camera/radio active and inactive; shielding and ground strategy follow current/return-path measurements rather than decorative shielding.

Use signal generator, precision source impedance and electrode simulator before human recording. Human electrodes require battery-powered/reviewed isolated debug path and approved protocol.

## 9. BCI inference contract

Raw samples + hardware timestamps → integrity/gap/clock validation → contact/signal quality → artifact covariates (EOG/EMG/IMU/motion) → per-modality preprocessing/encoder → temporal fusion with context/gaze target → calibrated posterior over intent classes plus NONE/ABSTAIN → typed hypothesis with provenance/uncertainty/expiry → semantic runtime/policy/authorization → feedback/correction.

Naive conditional-independence multiplication across EEG/EOG/EMG is invalid under shared movement and muscle contamination. Compare late, early and gated fusion at equal capacity and held-out sessions.

## 10. Experiments

Arm A: gaze/vision target, sEMG gesture, EOG events, IMU/motion, task context and task-appropriate voice.

Arm B: same user/task/splits/model class/tuning budget, with eyewear-accessible EEG added.

Controls: EOG/EMG/IMU artifact regression; frontal-polar vs temporal/ear montage; time-/label-shuffled EEG; eyewear montage vs full-cap lab reference; held-out sessions/subjects/stimuli; matched false-activation constraint. If gain disappears after artifact control, it is not evidence of cortical increment.

Report accuracy, precision/recall, calibration (ECE/Brier/log score), cross-session/cross-user retention, calibration time and false activations per hour. Zero events in T hours gives approximate 95% upper Poisson rate 3/T only for the tested condition; account for each condition separately.

## 11. Candidate evaluation hardware

ADS1299 evaluation module for EEG/EOG front end; Intan RHD family as lab electrophysiology reference, not wearable product; low-power MCU with SPI/DMA/timer capture; 6-axis IMU; wet Ag/AgCl as bench reference plus dry/ear/temple test coupons; differential surface electrodes for sEMG. No BOM freeze until electrical interfaces, power and bench data are known.

## 12. Safety/privacy

First development is non-invasive and research-only. Human recording needs consent, minimization, withdrawal/deletion and written acquisition protocol. Store raw neural data locally by default. Do not infer medical diagnosis or mental-state claims. Use battery-powered acquisition and reviewed isolation; no improvised mains-connected electrode tests. Invasive/clinical integration requires vendor authorization, clinical/regulatory review and separate safety case. Confidence never bypasses action authorization.
