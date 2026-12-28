# ORANTHRA — RT-JEPA–WSM, Interaction Intelligence and ODE/OIS Closed-Loop Development

**Document:** ORA-INT-OPT-069  
**Revision:** 0.1 — integrated architecture and executable research programme  
**Date:** 2026-12-28  
**Status:** proposed engineering specification. No trained frontier model, optical product performance, human-study result or real-time hardware qualification is claimed.  
**Parent streams:** ORANTHRA OS v0.27 (PR #40), Eyewear Visor / ODE-OIS (PR #34), HAA-0.3 (PR #30).

---

## 0. Executive decision

ORANTHRA should develop a hierarchical, event-time, action-conditioned predictive model of human–world–task–device interaction. RT-JEPA–WSM remains the current model lineage, but the next generation must progress beyond the current single-scale synthetic feature reference.

The model must learn more than what a sensor will measure next. It must learn how the coupled state evolves when:
- the person looks, moves, speaks, gestures or uses a neural/somatic interaction channel;
- the environment changes;
- an application or task changes state;
- ORANTHRA presents visual, auditory or haptic information;
- an external machine or authorized device performs an action;
- the visor, optical engine, sensor calibration, compute puck or communication fabric changes capability or health.

The optical system must be part of the model's causal environment. A presentation request is a proposal; an admitted plan is not proof of display output; a display-driver acknowledgement is not equivalent to an independently measured optical result. Training data must preserve this distinction.

### 0.1 Primary architectural decisions

1. **Keep the fast optical path deterministic and local.** OIS capture, clocking, local spatial pose, late-latched composition, display timing and independent source-disable stay on Node A. RT-JEPA–WSM, IIPE and large reasoning never block pose stabilization or scanout.
2. **Make the compute puck the normal local predictive-intelligence host.** Node C hosts causal multimodal fusion, RT-JEPA–WSM, task-conditioned prediction, interaction hypotheses and bounded local planning. The visor remains able to preserve a minimal safe visual experience when the puck or network is unavailable.
3. **Model the interaction loop, not merely the sensors.** The model receives an explicit record of what ODE actually presented and predicts the subsequent user/world/task response. It must distinguish requested, admitted, committed, scanned-out and independently measured presentation.
4. **Move from one flat recurrent state to a tested hierarchy.** Multiple temporal levels are a research hypothesis supported by recent JEPA results in some structured tasks. They must be compared against a flat baseline; hierarchy is not assumed to improve every task.
5. **Use physical truth as training-time privilege where available.** CAD, optical simulation, artificial-eye metrology, motion stages and simulator state can ground visual/optical latent dynamics. Any privileged branch must be removable at inference and must not leak into deployment inputs.
6. **Treat uncertainty and abstention as first-class outputs.** Prediction accuracy without calibration, domain-shift detection and a risk/coverage report is insufficient for a system that selects what a person sees.
7. **Preserve the separation:** measurement ≠ estimate ≠ prediction ≠ intent hypothesis ≠ presentation proposal ≠ admitted operation ≠ physical output ≠ verified outcome.

---

## 1. Recovered implementation baseline and exact maturity

The v0.27 branch contains a real PyTorch model package under src/oranthra/rt_jepa_wsm/. It is not merely an architecture diagram. The current reference has:

- modality-specific MLP context encoders;
- EMA target encoders;
- learned per-modality attention fusion;
- quality and time feature projections;
- a recurrent GRU context state;
- action-sequence encoder and horizon embedding;
- latent predictor and positive scale head;
- task-specific joint categorical observation/successor-state head;
- target-branch stop-gradient training;
- streaming event-time assembler and persistent inference service;
- canonical-state / predictive-ledger separation;
- synthetic spatial point-mass benchmark generator and training script;
- compute-node, model-residency, memory, provider-receipt and puck-link contracts.

The training workbench explicitly labels its data SYNTHETIC_MODEL_ONLY. The first benchmark uses synthetic vision/gaze/IMU/gesture/optical feature proxies and held-out simulator parameter ranges. It does not contain raw camera data, real eye-camera images, real EEG/EOG/sEMG, a calibrated optical module, human interaction recordings or a trained production model.

### 1.1 Current reference versus required product capability

| Layer | Present reference | Required next capability |
|---|---|---|
| Sensor input | Adapter-level feature vectors | Versioned, calibrated, asynchronous multimodal feature streams with raw-data lineage |
| Time handling | Event timestamps, uncertainty, watermark and freshness checks | Cross-device clock-map validity, interval-aware alignment, per-stream epoch and sequence continuity |
| Fusion | Per-time-step attention over aligned modalities | Causal event-time fusion that preserves asynchronous sample rates and source-specific uncertainty |
| Temporal state | One GRU hidden state | Flat baseline plus multi-timescale predictive state hierarchy |
| Future prediction | EMA latent prediction and a discrete joint outcome head | Multi-step, action-faithful, spatially structured and probabilistic prediction |
| Physical grounding | Synthetic state proxies | Training-only privileged simulator / optical metrology branch |
| Uncertainty | Positive latent scale output | A properly trained predictive distribution, ensemble epistemic uncertainty and held-out calibration |
| Interaction | Generic candidate action vectors | Typed semantic interaction/presentation actions and actual execution/output receipts |
| Streaming | Latest eligible packet per modality | Per-episode isolation, asynchronous windows, causal replay and robust clock/epoch handling |
| Deployment | CPU/Torch reference | Profiled puck GPU/NPU/DSP execution, memory ownership, thermal/power and measured end-to-end timing |
| Evidence | Synthetic code/test contracts | Held-out simulation, calibrated physical bench, approved interaction study and independent reproduction |

### 1.2 Defects and limitations found during source audit

The following are concrete findings from the inspected v0.27 code, not generic future risks:

1. **Single shared latest-packet state.** Before the current patch, StreamWindowAssembler stored one latest packet per modality across the service, even though the service already supported multiple sessions. Concurrent sessions could therefore present cross-session observations to one model context. The assembler now stores latest packets and actions by episode_id, requires explicit episode selection when more than one episode is present, and returns the episode identity in each assembled frame.
2. **Missing freshness test did not follow the production drain path.** The focused streaming test now drains causal inputs and ingests them before directly testing the assembler's freshness/skew behavior.
3. **The prediction scale head is not trained by the current latent objective.** The model emits latent_scale, but the current objective uses Smooth-L1 latent loss and does not optimize the scale head. Do not interpret that output as uncertainty.
4. **Target EMA coverage is incomplete.** Only modality MLP target encoders are EMA copies. Quality/time projections, fusion attention and the fusion query are shared. The full target-side representation/fusion boundary requires a controlled comparison.
5. **No explicit anti-collapse acceptance report exists.** The loss and tests do not yet report per-dimension variance, covariance spectrum, effective rank or latent collapse diagnostics.
6. **Target missingness is not yet a first-class loss mask.** The implementation can represent missing observations, but the latent objective must explicitly exclude target windows with no valid modality rather than treat a missing-observation token as a genuine future target.
7. **The streaming assembler is a one-tick/latest-sample assembler, not a general asynchronous temporal buffer.** It chooses the most recent eligible record per modality, checks age/skew and emits one aligned snapshot. This is a useful initial contract, but it does not yet model modality-specific windows, interpolation policy, event-driven update cadence or multi-rate history.
8. **Prediction time semantics need a separate audit.** The streaming service currently sets generated_at_ns from the feature-frame anchor. A production contract must distinguish last observation/event time, causal watermark, inference start/completion and prediction expiry. A prediction must not be represented as freshly generated merely because its input snapshot was accepted.
9. **The synthetic training script is not an interaction dataset pipeline.** It trains full synthetic batches and performs split checks by episode and sampled world configuration. It does not establish participant/session/device generalization or ORANTHRA's actual optical-interaction dynamics.

The episode-isolation correction is committed on the v0.27 branch. The new focused test is tests/test_rt_jepa_wsm_session_isolation.py. The tests have been authored but were not executed in this update; the hosted or local test result must be recorded before merging.

---

## 2. Correct model target: the human–world–task–device interaction state

A purely visual world model is not sufficient for ORANTHRA. Nor should one latent vector be treated as a fully observable physical world.

The model must maintain a structured predictive state with distinct but interacting domains:

\[
\mathcal S_t =
\left(
S_t^{\mathrm{world}},
S_t^{\mathrm{user}},
S_t^{\mathrm{task}},
S_t^{\mathrm{device}},
S_t^{\mathrm{interaction}}
\right).
\]

### 2.1 World state

- scene geometry, object identity and spatial relations;
- object and environmental motion;
- surfaces, obstacles and anchor stability;
- lighting and visibility context;
- machine, robot or application state where an authorized source provides it.

### 2.2 User state

This is a latent estimate, not a claim that ORANTHRA can directly observe cognition.

Potential components include:
- eye pose, gaze ray, pupil state and eye-tracking quality;
- head/body movement and posture;
- task-relevant motor/somatic evidence;
- voice activity and explicit linguistic input;
- attention/referent hypotheses with uncertainty;
- interaction history and correction patterns.

Gaze is not intent. Neural or somatic activity is not an instruction. A task-conditioned model may use these observations to rank hypotheses, but must preserve source-specific provenance and alternatives.

### 2.3 Task state

- current task and objective;
- active subgoal;
- progress and completion criteria;
- dependencies and constraints;
- current application/workspace context;
- unresolved ambiguities and required evidence;
- user commitment and correction history, each with its own provenance.

### 2.4 Device state

- ODE source, modulator, relay and optical-guide configuration;
- optical capability and measured field/eye-box quality;
- OIS sensor state and calibration epoch;
- eye-relief, fit/slippage and frame-state estimates;
- thermal, electrical and battery state;
- local compute capacity and model residency;
- visor–puck link health, clock uncertainty and transport state.

### 2.5 Interaction state

This domain is essential and is currently underrepresented in the synthetic benchmark.

It records:
- what semantic information ORANTHRA intended to present;
- what the optical provider admitted or rejected;
- what the compositor actually committed;
- what the display controller reports as scanned out;
- what was independently measured in a bench setup;
- subsequent gaze, gesture, voice, task and correction evidence;
- whether the interaction helped, distracted, failed or remained indeterminate.

An interaction model must predict how different presentation choices influence future task-relevant state—not only predict another frame of the environment.

---

## 3. Multimodal event-time representation

Raw modalities must not be concatenated as if they were samples from one synchronous sensor.

For every observation event e_i, retain an immutable record:

\[
e_i =
(
\mathrm{id},\mathrm{episode},m_i,s_i,n_i,
t_i,\sigma_{t_i},c_i,\epsilon_i,
f_i,\Sigma_i,q_i,\kappa_i,\pi_i
),
\]

where:
- m_i: modality;
- s_i: source/device/stream identity;
- n_i: native sample or frame sequence;
- t_i: converted event/capture time;
- sigma_ti: timestamp uncertainty;
- c_i and epsilon_i: clock domain and epoch;
- f_i: coordinate frame and measurement units;
- Sigma_i: measurement covariance where available;
- q_i: structured quality/artifact/contact/visibility state;
- kappa_i: calibration reference;
- pi_i: provenance, privacy and permission references.

Raw payload and derived feature references remain separate. An encoder output does not replace the original measurement lineage.

### 3.1 Causal watermark

At processing watermark w, only use events whose event-time interval is known to be available:

\[
t_i+\sigma_{t_i}\leq w.
\]

An event outside its age or cross-modal uncertainty budget is marked stale or excluded. Packet receive time is stored separately and must never silently replace capture time.

For sensor pairs, temporal compatibility should be evaluated using their mapped event-time intervals and uncertainty, not by assuming that two nearby host timestamps mean simultaneous physical measurements.

### 3.2 Multi-rate streams

A realistic ORANTHRA system contains different temporal rates:
- camera exposure and frame delivery;
- eye-camera and gaze features;
- IMU;
- audio frames;
- neural/somatic feature windows;
- compositor and scanout;
- task and application events;
- machine/environment state changes.

The model should accept asynchronous feature events and causal windows. It should not require all raw modalities to be resampled into one universal frame rate.

Proposed input path:
1. modality-specific frontend produces calibrated feature packets;
2. each packet preserves native sequence, event time, interval, clock map, quality and calibration;
3. causal event-time assembly forms bounded modality windows;
4. an event encoder maps the window into a feature token and an explicit elapsed-time representation;
5. the temporal model updates only from events inside the allowed causal watermark;
6. the prediction record preserves the exact source event references and timing bounds.

The existing latest-sample assembler remains a baseline to benchmark against an asynchronous event-token implementation.

---

## 4. Proposed RT-JEPA–WSM successor architecture

### 4.1 Per-modality encoders remain independently owned

The system should not replace specialized perception models with one common raw-input network.

- OIS/EYE: eye and pupil imaging, eyelid/occlusion, corneal features, gaze ray and uncertainty.
- OIS/WORLD + SIE: scene features, VIO/SLAM, transforms, object/anchor observations and covariance.
- NIRA: EEG/EOG/sEMG or other task-specific neural/somatic representation and reconstruction.
- AIE: audio/speech and acoustic event representation.
- GIE/CIE: gesture, conventional input and somatic evidence.
- MACHINE: typed state from authorized machine/device APIs.

Each frontend owns its calibration, validity, source-specific preprocessing and evaluation. RT-JEPA–WSM consumes these outputs; it does not pretend that raw EEG and an eye-camera image share one physical measurement model.

### 4.2 Causal multimodal fusion

For each event/window, define:

\[
z_i^{(m)} = E_{\theta_m}(x_i^{(m)},M_i^{(m)}),
\]

and a separate condition representation:

\[
r_i^{(m)} =
G_m(
q_i^{(m)},\Sigma_i^{(m)},\sigma_{t_i},
\Delta t_i,\kappa_i,\mathrm{epoch}_i
).
\]

Fusion should consider:
- semantic compatibility;
- event-time proximity and uncertainty;
- calibration validity;
- modality quality and missingness;
- source-specific covariance;
- contradictory evidence;
- whether the evidence is direct, derived, context-conditioned or predicted.

A confidence scalar must not collapse sensor quality, measurement uncertainty, semantic likelihood and user commitment.

The first comparison should be:
1. fixed late fusion;
2. quality/time-gated late fusion;
3. causal cross-attention over event tokens;
4. a continuous-time/state-space fusion alternative.

All models receive equal data, split policy and tuning budget. Cross-attention is not automatically superior to a simpler filter.

### 4.3 Hierarchical predictive states

A flat recurrent predictor should remain a control baseline. The research successor should compare a temporal hierarchy inspired by H-JEPA.

Proposed levels:

| Level | State it should represent | Initial experimental timescale | Responsibility |
|---|---|---|---|
| L0 — sensor/spatial dynamics | local eye/head/world/device motion and immediate spatial change | event-driven; short windows | fast measured-state prediction and local state estimation support |
| L1 — interaction dynamics | attention changes, gaze-target transitions, gesture/voice/visual interaction | approximately 100–500 ms window sweeps | predict the next interaction phase |
| L2 — task dynamics | subgoal progression, ambiguity resolution, workspace and application transitions | approximately 0.5–5 s window sweeps | predict task-relevant state and candidate interaction consequences |
| L3 — continuity dynamics | longer task evolution, persistent intent and changing environment | approximately 5–60 s window sweeps | supply predictive summaries to KEI and task continuity |

These are experiment ranges, not approved execution frequencies or final timing budgets.

Each level should have its own:
- latent state and state-schema version;
- temporal stride/update policy;
- action encoder;
- predictor and target branch;
- horizon set;
- uncertainty/calibration report;
- training/evaluation split by episode.

The lower-level model should preserve detail needed for spatial correctness. Higher levels should learn task-relevant slower variables rather than simply compressing every lower-level vector.

A hierarchy is accepted only if:
- timescales are empirically separated;
- the model improves a matched flat baseline;
- the higher-level state retains task-relevant information;
- prediction/plan compute is reduced or useful task performance improves;
- no lower-level spatial or interaction fidelity is silently lost.

Recent H-JEPA work demonstrates that separate temporal abstractions can improve planning on some structured simulated environments and DROID video, but the paper also reports environments where deeper abstraction or projected planning costs do not help. Therefore ORANTHRA must run ablations rather than adopt hierarchy by analogy.

### 4.4 Predictive transition model

Let h_t^(ell) denote the latent state at level ell, and let a_t:t+Delta^(ell) be a typed sequence of actual actions or candidate interaction actions.

\[
\hat h_{t+\Delta}^{(\ell)}
=
P_{\theta_\ell}
\left(
h_t^{(\ell)},
\phi_\ell(a_{t:t+\Delta}),
\Delta,
c_t^{(\ell)}
\right).
\]

The predictor must condition on action semantics and duration. Candidate action sequences cannot be represented as anonymous vectors without retaining the action schema and units.

Prediction heads should expose distinct outputs:
- future latent representation;
- predicted world/task/device outcome distributions;
- expected user-response hypotheses;
- likely interaction/task outcome;
- model validity domain and OOD score;
- epistemic/aleatoric uncertainty;
- forecast horizon and expiry.

Predicted states remain in a predictive ledger. Canonical world state continues to update only from measurement-backed evidence and verified outcomes.

---

## 5. The interaction model: make ODE a causal action domain

### 5.1 Presentation is an action

The interaction compiler should generate candidate semantic presentation actions. Examples include:
- present a visual reticle or object;
- move an existing spatial window;
- change an anchor from world-locked to head-locked;
- move information from a peripheral region to a central region;
- display a compact notification or a larger workspace;
- request a different focal/depth class supported by the optical provider;
- use speech/audio/haptics instead of visual presentation;
- ask a clarification question;
- observe and defer.

The action representation should contain:
- action ID and schema version;
- actor and action class;
- modality (visual/audio/haptic/conventional);
- content reference and semantic purpose;
- target and coordinate frame;
- requested anchor and display region;
- depth/focus class;
- detail class and priority;
- duration/expiry and task/intent reference;
- privacy and accessibility requirements;
- expected evidence and explicit fallback.

The model is not permitted to issue raw LED current, arbitrary source drive, phase patterns, scan waveforms or undocumented optical-control values.

### 5.2 Request versus actual physical effect

Use a separate event chain:

1. **PresentationProposal:** IIPE/Interaction Compiler proposes a semantic presentation.
2. **PresentationAdmission:** local ODE provider checks optical capability, pose, calibration, timing, thermal state and interlock.
3. **CompositorCommit:** accepted content and geometry are bound to a render frame.
4. **ScanoutReceipt:** display controller reports frame identity and scanout state.
5. **OpticalMeasurement:** where available, independent metrology measures output at the eye plane.
6. **SubsequentResponse:** OIS and other modalities record the subsequent user/environment/task evidence.
7. **OutcomeAssessment:** the system determines whether the task progressed, failed or remains unknown.

The actual action used in WSM training is the realized presentation event, not merely the proposal. If the plan was rejected, expired or never scanned out, that is a different action outcome.

### 5.3 WSM-conditioned interaction choice

For each candidate presentation a, predict a distribution over future task-relevant outcomes:

\[
p_\theta
\left(
S_{t+\Delta},
U_{t+\Delta},
T_{t+\Delta}
\mid
H_t,a
\right),
\]

where H_t is the causal event history, S the world/device state, U the user/interaction state and T the task state.

A candidate selection objective may take the form:

\[
J(a)=
\mathbb E[
R_{\mathrm{task}}(a)
-\lambda_d C_{\mathrm{distraction}}(a)
-\lambda_e E_{\mathrm{energy}}(a)
-\lambda_l C_{\mathrm{latency}}(a)
-\lambda_c C_{\mathrm{comfort}}(a)
]
\]

subject to hard constraints on:
- capability;
- calibration validity;
- presentation timing;
- permitted privacy level;
- user commitment where required;
- optical and hardware safety;
- allowed action scope.

The objective weights and proxies must be learned or experimentally derived, not invented as universal constants.

The compiler may propose present/ask/observe/defer/no-op. CFR and local ODE admission remain separate deterministic gates.

---

## 6. ODE/OIS interface contract

### 6.1 Optical capability must be more than nominal FOV

The current eyewear schemas establish a useful capability and measurement-record foundation. The next capability contract should also support field- and pupil-dependent quality, because one scalar FOV and one scalar eye-box cannot express the actual display envelope.

Required fields or linked measurement references:
- per-eye and binocular FOV by axis;
- continuous or sampled eye-box coverage map;
- eye relief and pupil assumptions;
- local PPD and MTF versus field/pupil;
- luminance and chromaticity map at the defined eye plane;
- see-through transmission, haze and contrast;
- distortion, ghost/stray-light and colour-registration maps;
- focus mode and depth-plane capability;
- refresh/scanout schedule and measured latency;
- optical-module identity and configuration hash;
- calibration ID/epoch, temperature and validity;
- thermal/power qualification;
- interlock state and supported degraded modes.

The capability provider must declare its evidence class: catalog, analytic, simulated, measured bench, measured user or independently reproduced.

### 6.2 Presentation request

The request should carry semantic content and a target presentation state, not direct optical hardware commands.

Core fields:
- request and trace IDs;
- content/scene reference;
- associated intent/task version;
- requested presentation mode;
- target anchor/frame and transform reference;
- requested display region and detail class;
- requested focus/depth class;
- priority and expiry;
- calibration epoch expectation;
- pose-age and uncertainty bounds;
- explicit permitted fallback sequence;
- privacy and accessibility conditions.

### 6.3 Optical state report

The local ODE/OIS runtime supplies:
- provider/configuration identity;
- current calibration and epoch;
- event-time/clock health;
- optical quality state;
- eye-box/field qualification for the requested region;
- pose/gaze snapshot and covariance;
- temperature and power status;
- scanout availability;
- independent interlock state;
- validity interval and evidence references.

### 6.4 Admission

A world-locked plan is admitted only if the relevant pose, calibration, time, optical quality, field/eyebox capability, thermal state and interlock predicates all pass.

Otherwise:
- choose only an explicitly permitted fallback;
- defer;
- or reject/suppress.

The local optical system—not IIPE, WSM or a remote model—owns this decision.

---

## 7. Physical deployment and connectivity

### 7.1 Node A — visor

Must retain:
- eye/world camera capture and native timestamps;
- IMU acquisition and local short-horizon pose;
- OIS calibration lookup and validity;
- deterministic compositor/late-latch/display scanout;
- ODE admission and source-control boundaries;
- thermal/power monitors and watchdog;
- independent source-disable/safe-off.

Large models should not be placed in the frame merely to simplify architecture diagrams. The actual workload, memory bandwidth, battery, thermal and mechanical cost must justify it.

### 7.2 Node C — main compute puck

Default residence for:
- multi-modal causal event fusion;
- RT-JEPA–WSM recurrent and hierarchical state;
- IIPE and candidate interaction reasoning;
- local task continuity and permitted personalization;
- moderate scene reasoning and predictive evaluation;
- compute placement and session orchestration.

The puck does not own physical authority. A placement proposal is not execution; a model forecast is not truth; being the session compute anchor does not allow the puck to grant itself permission.

### 7.3 Node D / R2 workstation

Suitable for:
- larger foundation-model reasoning;
- high-fidelity simulation and optical design optimization;
- large-batch candidate rollout evaluation;
- offline dataset processing and training;
- checkpointed asynchronous jobs.

A workstation is not the mandatory owner of the active interactive session and must not block local ODE rendering.

### 7.4 Connectivity planes

The visor–puck relationship requires separate measured contracts for:

1. **Payload:** frames, image buffers, features, tensors and assets.
2. **Control:** requests, cancellation, configuration, health and receipts.
3. **Event-time:** source clock mapping, timestamp uncertainty, sequence/epoch and causal watermark.
4. **Power/reset/safety:** separate physical state and out-of-band fault mechanisms.

BLE is appropriate for discovery/management and modest peripheral data, not assumed high-rate camera/video transport. A direct high-bandwidth USB-C/USB4 or Wi-Fi-class path should be compared for the actual endpoint silicon and use mode. Wireless relay through a phone is optional; it must not become the required visor–puck loop.

### 7.5 Clock and stream integrity

Every model stage must retain:
- capture clock and epoch;
- mapped event-time and mapping uncertainty;
- source sequence and gap count;
- calibration epoch;
- measurement frame;
- event age and validity interval.

A clock reset, invalid map or excessive skew must stop the affected causal fusion path. Arrival time is not a substitute for unknown capture time.

---

## 8. Training programme: from synthetic dynamics to real optical interaction

The training programme should advance through evidence tiers. A model trained on abstract synthetic vectors cannot be called a trained ORANTHRA perception or optical model.

### Stage A — controlled synthetic dynamics

Continue the existing point-mass benchmark for:
- causal sequence plumbing;
- multi-horizon action conditioning;
- missing modalities;
- split correctness;
- representation and prediction collapse checks;
- model/runtime handoff.

Add a spatial task benchmark with camera-like observation features, target/object relations, eye/head motion and presentation events. Retain simulator-only ground truth as evaluator or privileged training data, with its use explicitly registered.

### Stage B — physical optical simulation and virtual fixtures

Build synthetic but physically meaningful streams from:
- CAD-defined visor and eye geometry;
- camera intrinsics/extrinsics and eye-camera model;
- eye/pupil pose and frame-slip trajectory;
- IMU and camera noise/timing models;
- scene/object trajectories;
- ODE display field/eye-box/scanout simulation;
- thermal and calibration perturbations.

Do not label Blender scene rendering as a diffraction-accurate waveguide result. Optical propagation and eye-plane quality require appropriate ray/wave solvers and bench calibration.

### Stage C — training-time privileged physical grounding

Use physical state when it is genuinely available:
- simulator geometry and object state;
- motion-stage ground truth;
- artificial-eye/pupil-stage pose;
- measured optical transforms and calibration;
- photodetector/photometer output;
- source/driver/thermal telemetry.

Train visual/optical and physical encoders as paired views of the same causal trajectory. Each branch predicts future latent representations in its own and the paired modality. The physical branch is removed at inference, leaving the deployable sensor/visual model.

This follows the XP-JEPA research direction. It is particularly relevant to the optical engine because the bench can provide a more accurate reference geometry and output measurement than the wearable's cameras can estimate alone.

### Stage D — interaction training

After the ODE/OIS bench and software loop have stable provenance:
- collect semantic presentation proposals;
- collect admission and rejection decisions;
- record actual compositor/scanout events;
- record subsequent gaze, speech, gesture and task progress;
- obtain task outcome labels with clear evidence lineage;
- compare visual, audio, haptic and conventional interaction baselines.

Human data must have appropriate consent, purpose limitation, retention/deletion and privacy controls. Do not assume that a public dataset license authorizes every training or commercial use.

### Stage E — bounded personalization and test-time adaptation

Investigate user/device adaptation only after a frozen baseline has been tested.

Candidate adaptive parameters:
- local calibration or small modality adapters;
- the dynamics predictor;
- device/frame-specific residual correction;
- user-approved interaction preference parameters.

Keep the core representation and authority logic stable at first. Use a replay buffer of causally paired prediction/outcome records, an independently evaluated shadow model, explicit adaptation bounds and immediate rollback. Never update from the model's own unverified forecast.

JEPA-TTT motivates predictor-only adaptation under dynamics shifts. ORANTHRA should test it against frame slip, fit change, temperature, lighting, optical module replacement and sensor drift, but not use it to adapt the independent ODE safety path.

---

## 9. Training objectives and model governance

A proposed successor objective is:

\[
\begin{aligned}
\mathcal L_{\mathrm{WSM}}={}&
\lambda_{\mathrm{JEPA}}\mathcal L_{\mathrm{latent}}
+\lambda_{\mathrm{hier}}\mathcal L_{\mathrm{hierarchy}}
+\lambda_{\mathrm{XP}}\mathcal L_{\mathrm{physical\ cross\ prediction}}\\
&+\lambda_{\mathrm{action}}\mathcal L_{\mathrm{action\ fidelity}}
+\lambda_{\mathrm{joint}}\mathcal L_{\mathrm{outcome}}
+\lambda_{\mathrm{unc}}\mathcal L_{\mathrm{probabilistic}}\\
&+\lambda_{\mathrm{reg}}\mathcal L_{\mathrm{representation}}
+\lambda_{\mathrm{mask}}\mathcal L_{\mathrm{missing\ modality}}.
\end{aligned}
\]

All weights are experiment parameters. Do not lock them before baseline ablations.

### 9.1 Latent prediction

Compare Smooth-L1, cosine/distance objectives and robust alternatives at fixed encoder/predictor capacity. Evaluate latent geometry and downstream task/rollout utility, not only training loss.

### 9.2 Representation non-collapse

Add explicit diagnostics and candidate regularizers:
- per-dimension variance floor;
- covariance off-diagonal penalty or a validated SIGReg/VICReg-style alternative;
- effective rank and singular-value spectrum;
- feature utilization across modalities;
- representation consistency under harmless sensor perturbation.

A low latent prediction loss is not sufficient if every input maps to nearly the same representation.

### 9.3 Physical cross-prediction

For paired visual and physical target streams:

\[
\mathcal L_{\mathrm{XP}} =
\sum_h
\left[
\rho(\hat z^{v}_{t+h},z^{v,T}_{t+h})
+
\rho(\hat z^{p}_{t+h},z^{p,T}_{t+h})
+
\rho(\hat z^{v\rightarrow p}_{t+h},z^{p,T}_{t+h})
+
\rho(\hat z^{p\rightarrow v}_{t+h},z^{v,T}_{t+h})
\right].
\]

Use this only for synchronized, physically meaningful paired trajectories. The privileged representation must have a consistent schema across scenes and devices. The next comparison is direct physical regression and one-way distillation; cross-predictive grounding must show a benefit beyond making physical variables linearly decodable.

### 9.4 Predictive uncertainty

Train the distribution head with a proper likelihood or scoring rule. The current positive latent-scale head must not be exposed as uncertainty until its parameters are trained and calibrated.

For model ensembles, distinguish:
- aleatoric uncertainty: ambiguity/noise in the observations and target process;
- epistemic uncertainty: model disagreement or insufficient coverage of the operating domain.

Do not assume a single scalar confidence describes both. Report horizon-conditioned prediction intervals and calibration.

Use group-aware calibration data and block/conformal methods where appropriate for correlated time series. Do not make exchangeability claims for temporally dependent samples without checking their assumptions.

### 9.5 Action and interaction fidelity

For executed action sequences, future prediction must depend on the actual action and its time. Run:
- correct action sequence;
- shuffled action sequence;
- zero action;
- repeated action;
- delayed action;
- missing execution receipt;
- proposal-only action with no physical execution.

The candidate-action forecast must be demonstrably action-sensitive. If shuffled or omitted actions produce the same prediction, the model has not learned the required causal influence.

### 9.6 Selective prediction

Maintain explicit NONE/ABSTAIN and invalid/OOD states. The model must not produce high-confidence interaction hypotheses when:
- no valid modality is present;
- cross-modal evidence is contradictory;
- the calibration epoch is invalid;
- timing bounds fail;
- the device configuration is unknown;
- the task context is outside the measured domain.

---

## 10. Experimental programme and acceptance matrix

| Experiment | Question | Minimum comparison | Acceptance evidence |
|---|---|---|---|
| ML-WSM-01 | Is the stream causally correct? | deterministic replay, event-time permutation, delayed packet, epoch reset | no future-event leakage; session isolation; reproducible replay |
| ML-WSM-02 | Does the representation collapse? | current loss, variance/covariance regularization, alternative target fusion | variance/effective-rank and feature-use reports |
| ML-WSM-03 | Does action conditioning matter? | correct, shuffled, zero and delayed actions | meaningful action sensitivity and horizon-wise error |
| ML-WSM-04 | Does hierarchy improve interaction prediction? | flat GRU/flat JEPA versus 2/3-level hierarchy | held-out task benefit or lower compute at matched utility |
| ML-WSM-05 | Does physical grounding help? | visual-only, direct-state regression, one-way distillation, cross-prediction | reduced rollout drift on held-out optical/spatial trajectories |
| ML-WSM-06 | Is uncertainty useful? | point estimate, scale head, ensemble, calibrated intervals | risk/coverage and horizon-calibration reports |
| ML-WSM-07 | Does modality fusion add value? | conventional input, single modality, late fusion, gated fusion, event-time model | task gain survives artifact/clock/subject controls |
| ML-WSM-08 | Does WSM improve interaction selection? | static interface, rules baseline, IIPE only, IIPE+WSM candidate prediction | task improvement and reduced correction/distraction at matched latency |
| OPT-WSM-01 | Does ODE presentation enter the predictive state correctly? | proposal-only, admitted, scanned-out, photodiode-observed cases | correct action/effect event lineage |
| OPT-WSM-02 | Can the model predict under frame slip? | no slip, controlled slip, remount, invalid calibration | uncertainty/abstention and no false world-lock |
| OPT-WSM-03 | Does optics-aware selection help? | fixed visual region versus capability-conditioned/foveated candidate selection | measured task/power/quality Pareto improvement |
| RT-WSM-01 | Is the puck loop viable? | CPU, GPU/NPU/DSP where supported; direct-link alternatives | measured capture-to-prediction and capture-to-photon distributions |
| RT-WSM-02 | Does local fallback work? | puck loss, link degradation, model unavailable, thermal throttle | visor local mode and safe fallback remain valid |

### 10.1 Baselines that must be included

- persistence/last observation;
- linear or Kalman-type baseline where the state variables support it;
- simple GRU or TCN;
- current flat RT-JEPA–WSM;
- hierarchy without physical cross-prediction;
- physical cross-prediction without hierarchy;
- complete hierarchy plus physical grounding;
- a rules-based interaction compiler;
- a static visual UI and non-visual interaction baseline.

Do not compare against a deliberately weak baseline or spend unlimited tuning time on only the proposed model.

### 10.2 Data split rules

Split by independent units before windowing:
- participant;
- recording session/day;
- device serial and optical module;
- fit/re-donning condition;
- environment/scene;
- task and stimulus family;
- simulator physical parameter configuration.

Keep the final test set locked. Fit normalizers, feature selection, thresholds, calibration and model-selection policy using training/development data only.

### 10.3 Real-time measurement

Report separate:
- sensor capture-to-feature;
- feature-event to causal watermark;
- model inference;
- prediction admission;
- interaction compilation;
- puck-to-visor transport;
- compositor/late-latch;
- scanout and measured photon transition where available.

Use p50/p95/p99/max distributions, missed deadlines, jitter, drop rate, memory pressure, energy, temperature and sample count. These distributions do not constitute a formal worst-case execution-time bound.

---

## 11. Optical and interaction integration sequence

### P0 — artificial-eye optical and timing proof

- non-laser source;
- monocular optical path;
- reference combiner / interchangeable optical coupon;
- artificial eye/pupil and angular/XYZ stage;
- source/driver and independent disable;
- calibrated photometer/spectrometer/MTF fixture;
- high-speed camera/photodiode and common trigger;
- external compute and power.

Measure actual eye-plane output, FOV, eye-box, luminance, spectrum, MTF, distortion, transparency, thermal drift and timing. Do not involve human near-eye use before the applicable safety review.

### P0 intelligence coupling

Replay calibrated P0 trajectories into the model:
- eye/pupil stage pose;
- frame motion/slip;
- optical configuration and calibration;
- scene and anchor state;
- semantic presentation proposals;
- actual display/scanout and photodiode event records.

The model should predict the next measured eye/world/task state and presentation result. The purpose is to test causal, physical grounding—not to train a language model to guess the next interface event from synthetic labels.

### P1 — host-assisted monocular engineering mule

- OIS capture and deterministic pose/display path on visor;
- local compute puck for RT-JEPA–WSM and IIPE;
- versioned ODE presentation request and local admission;
- direct measured visor–puck data/control/event-time paths;
- explicit fallback to head-locked or suppressed output on invalid world-lock state.

Only move to binocular P2 after repeatable monocular evidence and the optical/mechanical/safety gates close.

---

## 12. Direct hardware consequences

The intelligence architecture now creates concrete hardware requirements.

### Visor / Node A

- preserve native camera/IMU/eye-sensor capture timestamps and counters;
- record exposure semantics, including rolling-shutter timing where relevant;
- maintain local clocks and clock-map validity;
- maintain eye camera and guide/eye coordinate transforms with covariance;
- provide a local optical capability and state-report provider;
- provide deterministic compositor and scanout receipts;
- expose source/thermal/interlock health to local admission;
- support local fallback without the puck.

### Compute puck / Node C

- host the main event-time fusion and predictive state;
- provide accelerator-specific model runtime and typed memory domains;
- maintain stateful model residency and checkpoint identity;
- offer bounded inference scheduling and QoS for interactive workloads;
- preserve session and user isolation;
- support secure processing for sensitive ocular/neural/somatic features;
- expose power, thermal, bandwidth and model-residency telemetry.

### Visor–puck link

- high-rate bidirectional payload path;
- separate low-latency control/cancellation path;
- event-time and clock-health path;
- buffer leases, ownership and release fences;
- explicit link-health/degradation state;
- no mandatory phone relay.

### Optical module

- replaceable optical cassette and shared mechanical datums;
- source/relay/guide identification and configuration hash;
- calibration stability after hinge, fit, remount and thermal changes;
- field/eye-box capability maps;
- independent source-disable, not model-mediated safety.

---

## 13. Immediate work packages

| ID | Work package | Deliverable | Exit gate |
|---|---|---|---|
| INT-69-01 | RT-JEPA implementation audit | source-level model review and defect register | accepted/rejected findings attached to exact commit |
| INT-69-02 | Session isolation | per-episode stream state and tests | concurrent-session no-mixing tests |
| INT-69-03 | Temporal/event fusion | multi-rate event windows and clock-uncertainty handling | deterministic causal replay suite |
| INT-69-04 | JEPA target and collapse | complete target-stack and collapse experiments | stable representation metrics |
| INT-69-05 | Probabilistic output | trained scale/ensemble and calibration | horizon-conditioned reliability |
| INT-69-06 | Hierarchical WSM | 2/3-level model experiment | matched flat-model ablation |
| INT-69-07 | Physical cross-prediction | training-only optical/spatial state branch | held-out physical grounding gain |
| INT-69-08 | Interaction action schema | typed system/user/presentation action vocabulary | request versus realized-action test |
| INT-69-09 | ODE/OIS feedback contract | presentation receipt and measurement linkage | photon/scanout evidence mapped to model actions |
| INT-69-10 | Real-time puck runtime | hardware profile and trace benchmark | measured end-to-end latency/energy |
| INT-69-11 | Bounded adaptation | predictor-only shadow update and rollback | drift benefit without regressions or authority bypass |
| INT-69-12 | System proof | P0 integrated artificial-eye and world-registered interaction protocol | reproducible P0 trace and evidence ledger |

### Execution order

1. Close the session-isolation and timestamp/provenance correctness work before expanding the model.
2. Build the optical presentation event and receipt schema.
3. Extend the P0 artificial-eye fixture and exact timing/event trace.
4. Build the multi-rate event model and preserve the current flat implementation as the reference baseline.
5. Add target-fusion isolation, collapse diagnostics and valid-target masking.
6. Add probabilistic calibration and action-conditioned horizon evaluation.
7. Train hierarchical and cross-predictive variants with the same split and compute budget.
8. Connect the selected model to IIPE and the Interaction Compiler through typed hypotheses and presentation candidates.
9. Run the P0 optical/HCI loop with independent measurement.
10. Profile the puck and visor data/compute path before deciding accelerator or chip requirements.

---

## 14. Kill conditions

The following should cause a model or subsystem to be narrowed or removed:

- no statistically defensible improvement over persistence/linear/GRU baselines;
- temporal hierarchy provides no benefit on ORANTHRA's task trajectories;
- physical cross-prediction improves simulated decodability but not rollout/task performance;
- the model remains insensitive to the actual action/presentation delivered;
- prediction intervals fail calibration under device/session/fit shift;
- session or event-time mixing cannot be excluded;
- context or task labels leak the target;
- a model proposal bypasses the presentation admission or CFR boundary;
- added gaze/neural modalities do not improve task success enough to justify hardware, power, privacy and calibration cost;
- inference/transport overhead erases the interaction benefit;
- adaptation fails to retain rollback and independently verified training evidence.

Negative results are architectural information. An unhelpful model head or sensor modality should be removed rather than defended because it is technically fashionable.

---

## 15. Current implementation status

The following implementation changes are committed to the active v0.27 branch. The current branch head at the time of this update is recorded by PR #40; check the live branch before relying on this snapshot.

### Streaming and session integrity
- src/oranthra/rt_jepa_wsm/streaming.py: feature and action state is partitioned by episode/session, preventing a shared process-wide latest-per-modality map from joining different sessions.
- tests/test_rt_jepa_wsm_streaming.py: freshness/skew test follows the production causal drain and ingest path.
- tests/test_rt_jepa_wsm_session_isolation.py: separate episode state, ambiguous multi-session selection and episode-local reset tests.

### Model and training revision 0.3
- src/oranthra/rt_jepa_wsm/model.py: target-side modality, quality, time and attention modules plus fusion query and missing token are a complete EMA target copy.
- The latent scale head is trained with a validity-masked diagonal Gaussian negative log-likelihood, including the Gaussian normalization constant.
- Future target windows with no valid modality are excluded from latent, scale and joint-outcome losses.
- WSMTrainingOutput reports scale NLL and valid target count.
- src/oranthra/rt_jepa_wsm/diagnostics.py: active latent-dimension fraction, covariance effective rank, normalized effective rank and insufficient-sample/collapse status.
- The context/history path accepts past realized-effect vectors; the training transition-action GRU consumes the realized effect sequence that caused the target observation; the prospective candidate-action GRU consumes semantic candidate requests. The two future-action encoders have separate input widths and map to the shared prediction memory space.
- src/oranthra/rt_jepa_wsm/streaming.py now sizes action history buffers using effective_executed_action_dim and candidate rollout buffers using effective_candidate_action_dim, preserving distinct v0.3 runtime contracts.
- RTJEPAWSMConfig preserves legacy action_dim compatibility and accepts explicit executed_action_dim and candidate_action_dim.
- The model contract version is 0.3.0. The realized-effect schema includes a separate `NONVISUAL_OUTPUT_REPORTED` one-hot state for audio, haptic and conventional providers, distinct from visual scanout and optical measurement. The presentation-event ledger also supports NONVISUAL_OUTPUT_RECEIPT with OUTPUT_TIME and a provider-specific configuration/calibration record. The latent-scale output is learned latent-space dispersion, **not yet calibrated physical uncertainty** for eye pose, gaze, optical image error, user intent or world state.
- training/rt_jepa_wsm/README.md describes target fusion, uncertainty limits, representation diagnostics and typed action semantics.

### Typed ODE presentation actions and event lineage
- src/oranthra/rt_jepa_wsm/presentation_actions.py defines distinct 32-dimensional candidate semantic requests and 62-dimensional realized presentation effects. The candidate vector contains no future admission, scanout or metrology fields.
- schemas/presentation_event_v1.schema.json defines the lifecycle from proposal through outcome assessment.
- src/oranthra/rt_jepa_wsm/presentation_events.py implements an append-only ledger with idempotency, producer/clock sequence, parent and episode/trace/plan consistency, stage-specific producer identity, event-time semantics, recursive exclusion of raw optical controls and evidence requirements.
- tests/test_presentation_event_contract.py, tests/test_presentation_event_ledger.py and tests/test_rt_jepa_presentation_actions.py cover schema, event lifecycle, modality-matched visual/nonvisual provider receipts and action feature invariants.
- docs/70_PRESENTATION_ACTION_SEMANTICS_AND_MODEL_V03.md specifies the 32-value candidate request vector, 62-value realized-effect vector and the three action pathways (history, supervised transition action, prospective candidate action).

### Synthetic presentation-interaction training workbench
- training/rt_jepa_wsm/synthetic_presentation.py generates simulator-only OIS/world/gaze/IMU/gesture/optical proxy streams, semantic candidate requests and simulated admission/scanout outcomes. Its user/gaze/task transition is explicitly a toy synthetic response process.
- training/rt_jepa_wsm/train_presentation.py trains RT-JEPA–WSM v0.3 with d_e=62 and d_c=32, uses disjoint synthetic episode/optical-configuration splits, reports validation/test metrics, action ablations, candidate-rollout sensitivity and a checkpoint hash.
- tests/test_rt_jepa_wsm_presentation_training.py covers data reproducibility, hidden evaluator-truth separation, feature dimensions and model compatibility.
- This workbench is labelled SYNTHETIC_MODEL_ONLY. It does not contain real OIS images, human response recordings, neural data, calibrated waveguide outputs or physical scanout/metrology.

### Verification status
The new focused tests and training runner have been authored but have **not been executed locally in this update**. The latest GitHub Actions run for the v0.27 branch reports four Python conformance jobs as failed; the connector exposes no job steps and the logs are unavailable. A previous attempt also exposed no executed steps. Therefore the cause is unresolved and no code-test pass/fail conclusion is drawn from those runs.

PR #40 remains a draft and has not been merged. PR #34 remains a separate draft eyewear/ODE-OIS workstream and has not been merged. No trained real-data weights, real optical measurements, participant results, device timing results or safety qualification are asserted here.

---

## 16. Research references informing this programme

1. Wancong Zhang et al., H-JEPA: End-to-End Learning of Hierarchical World Models for Visual Planning (5 October 2026), arXiv:2610.06805. Relevance: separate temporal hierarchies, per-level latent/action models, SIGReg anti-collapse term and top-down subgoal planning. The paper reports heterogeneous results across environments, so the ORANTHRA hierarchy remains an ablation rather than a locked architecture. https://arxiv.org/abs/2610.06805
2. Kehan Wen et al., XP-JEPA: Cross-Predictive Physics Grounding for Forecastable Latent Dynamics (25 August 2026), arXiv:2608.24044. Relevance: paired visual and privileged physical state trajectories, with each predicting future representations in both modalities and the privileged branch removed at deployment. https://arxiv.org/abs/2608.24044
3. Yihan Lin et al., JEPA-WAM: Learning Vision-Language-Action Policies with Joint-Embedding World Modeling (10 August 2026), arXiv:2608.09381. Relevance: coupling latent transition prediction with action representations while avoiding future-pixel generation at inference. ORANTHRA should borrow the transition-supervision insight without collapsing its policy and authority boundary. https://arxiv.org/abs/2608.09381
4. Zheyuan Zhang et al., JEPA-TTT: Persistent Test-Time Training of Latent World Models for Planning under Dynamics Shifts (30 September 2026), arXiv:2610.00722. Relevance: predictor-focused adaptation under dynamics shifts. ORANTHRA must add shadow validation and rollback before any user/device adaptation. https://arxiv.org/abs/2610.00722
5. Feisal Alaswad et al., World models for embodied AI: a comprehensive survey of Vision-Language-Action systems, Frontiers in Artificial Intelligence (21 December 2026), DOI: 10.3389/frai.2026.1992762. Relevance: model integration taxonomy, inference costs, uncertainty calibration, action-faithful rollout and evaluation gaps. https://doi.org/10.3389/frai.2026.1992762
6. Ma et al., Eye tracking with a diffractive AR waveguide, Optics Letters (4 May 2026), DOI: 10.1364/OL.591132. Relevance: computational reconstruction through a non-customized diffractive waveguide, under a fixed eye-model experimental setup. https://doi.org/10.1364/OL.591132
7. Sun et al., Efficient Nano-Optical Eye Tracking for Smart Glasses, SIGGRAPH Asia 2026. Relevance: optical/sensor/network co-design and eye-rotation versus eyewear-slip observability. https://princeton-computational-imaging.github.io/NanoEyeTracking/

**Evidence rule:** these papers motivate research directions and comparison hypotheses. Their benchmark numbers are not ORANTHRA performance claims and must not be directly combined across different tasks, hardware or evaluation protocols.
