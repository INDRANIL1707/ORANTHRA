# ORANTHRA — ODE/OIS to RT-JEPA–WSM Interaction Contract

**Document:** ORA-EW-011  
**Revision:** 0.1  
**Date:** 2026-12-28  
**Status:** interface and experiment specification; not a hardware release, trained-model claim, optical safety approval or measured performance result.  
**Related documents:** hardware/eyewear/docs/02_OPTICAL_ENGINE_ARCHITECTURE.md; hardware/eyewear/docs/09_OPTICAL_ENGINE_RESEARCH_AND_ENGINEERING_PLAN.md; docs/69_RT_JEPA_WSM_ODE_OIS_INTERACTION_AND_TRAINING_v0.27.md in the v0.27 integration branch.

---

## 0. Purpose

This document defines how the optical and eyewear subsystem becomes part of ORANTHRA's predictive intelligence loop.

ODE and OIS must no longer be treated as separate providers whose outputs are joined only by a generic timestamp. They form a coupled optical instrumentation and presentation system:

- OIS measures eyes, gaze, external scene and optical-frame state.
- SIE estimates spatial transforms and registration with uncertainty.
- ODE presents semantic visual information through a calibrated physical path.
- RT-JEPA–WSM predicts the evolution of user, world, task, device and interaction state.
- IIPE interprets the evidence and the task.
- The Interaction Compiler proposes the next presentation or nonvisual interaction.
- The local ODE admission gate decides whether the requested presentation is physically admissible.
- Independent receipts and optical measurements determine what was actually delivered.

The predictive model is not allowed to control source registers, laser current, arbitrary phase values, scan waveforms or safety interlocks. It may propose a semantic presentation plan. Local deterministic components retain physical authority.

## 1. Architecture boundary

### 1.1 OIS: incoming optical instrumentation

OIS is divided into independently calibrated paths.

**OIS-EYE**
- inward-facing eye cameras and optical windows;
- illumination source and spectral filter;
- pupil/eyelid/corneal-feature observations;
- eye pose and gaze ray;
- visibility and image-quality state;
- gaze covariance, timestamp and calibration reference.

**OIS-WORLD**
- outward-facing camera(s);
- lens distortion and camera intrinsics;
- camera-to-front-frame extrinsics;
- exposure/readout timing;
- scene feature and target observations;
- optical contamination, saturation and illumination quality.

**OIS-INERTIAL**
- IMU sample stream and native sample counter;
- IMU-to-frame calibration;
- clock domain/epoch and timestamp uncertainty;
- short-horizon angular velocity and motion evidence.

**OIS-FIT / SLIPPAGE**
- frame/temple/bridge motion relative to the face where observable;
- eye-camera-to-eye relationship changes;
- remount, hinge, nose-pad and fit calibration invalidation;
- confidence/observability status.

An OIS result is an observation or estimate. It is not an intent label. Gaze can indicate a likely referent or visual attention; it does not establish that the user wants an action.

### 1.2 ODE: outgoing optical display

ODE owns the physical path:

image content and modulation
→ source/driver state
→ collection and relay optics
→ in-coupling
→ guide/combiner propagation
→ pupil expansion and out-coupling
→ eye-box
→ eye pupil and retinal image.

A provider must expose:
- optical module and configuration identity;
- supported display modes and focus classes;
- per-eye and binocular field capability;
- eye-box coverage and measured quality map;
- eye relief and eye-pose domain;
- luminance/spectrum/colour and image-quality evidence;
- world transmission and stray-light measurements;
- thermal/power state;
- calibration state and expiry;
- scanout capability and timing;
- interlock and safe-mode state.

The provider must not claim that its nominal FOV or a single centre-pupil measurement proves the complete field/eye-box domain.

### 1.3 SIE and common frames

The physical and software design must share one coordinate convention:
- X: wearer left/right;
- Y: front-to-ear;
- Z: vertical;
- SI units for runtime estimation and uncertainty;
- millimetres for mechanical CAD, with explicit conversion.

Named frames must include:
- W: world/target;
- F: visor/front structural frame;
- E_L/E_R: left/right eye reference;
- O_L/O_R: optical cassette;
- C_E: inward eye camera;
- C_W: outward world camera;
- I: IMU;
- M: independent metrology fixture.

A transform T_A_from_B maps coordinates in B into A. Store transform direction, covariance, calibration ID, validity interval, temperature and invalidation triggers. CAD nominal geometry is not a measured transform.

---

## 2. Interface classes and event-time semantics

### 2.1 Observation record

Each OIS/SIE feature packet must preserve:

- event ID, episode ID, stream ID and source device;
- modality and feature-schema version;
- native sample/frame sequence;
- source clock domain and epoch;
- capture/event time and timestamp uncertainty;
- arrival/ingest time, stored separately;
- coordinate frame and units;
- calibration and provenance references;
- validity mask and structured quality metrics;
- raw payload reference and privacy class;
- expiry or maximum valid age.

The model must never infer capture time from packet arrival time. It must not merge events whose clock epochs or uncertainty bounds do not permit a causal association.

### 2.2 Event-time compatibility

For event i, retain an event-time interval:

\[
I_i=[t_i-u_i,\;t_i+u_i],
\]

where t_i is the mapped capture time and u_i is its standard/conservative timestamp uncertainty according to the clock-mapping contract.

A causal watermark w admits an event only when the upper time bound is available:

\[
t_i+u_i\leq w.
\]

Cross-modal fusion must use the mapped interval and calibration quality, not an arbitrary equality of host timestamps. If a clock map resets or becomes invalid, the affected stream must begin a new epoch and any cross-epoch fusion must be explicitly re-established.

### 2.3 Separate physical time from processing time

The following times must remain distinct:
- sensor capture time;
- feature-window end time;
- causal watermark;
- inference start time;
- inference completion time;
- presentation decision time;
- compositor commit time;
- scanout time;
- optical measurement time;
- subsequent user-response capture time;
- task-outcome assessment time.

A forecast generated from an earlier feature snapshot must not be labelled as if it were generated at the snapshot's capture time. The model output should carry its source event interval, inference completion time, expiry and calibration references.

---

## 3. Presentation action: the semantic-to-photon chain

A visual presentation is an interaction action and must have a lifecycle. It is not one boolean called displayed.

### 3.1 Required event sequence

1. **PRESENTATION_PROPOSED** — IIPE/Interaction Compiler proposes semantic content, target, display mode and fallback.
2. **PRESENTATION_ADMITTED** or **PRESENTATION_REJECTED** — local deterministic ODE admission checks current optical state, pose, calibration, timing, capability, power/thermal conditions and interlock.
3. **COMPOSITOR_COMMITTED** — accepted content/geometry is committed to a compositor frame.
4. **SCANOUT_RECEIPT** — display controller reports the frame/sequence state.
5. **OPTICAL_MEASUREMENT** — independent photometric or imaging instrumentation measures output where available.
6. **SUBSEQUENT_RESPONSE** — OIS and other modalities record gaze, eye, head, voice, gesture, neural/somatic and task evidence after the presentation.
7. **OUTCOME_ASSESSMENT** — the task evaluator records success, partial progress, failure or unknown with supporting evidence.

The lifecycle must retain causality by references and producer identity. It must preserve event time and ingest time separately. Parent IDs from the presentation event ledger must connect every physical stage.

### 3.2 Why each event is necessary

- A proposal may never be admitted.
- An admitted plan may never reach compositor commit.
- A committed compositor frame may miss scanout.
- A scanout receipt does not prove the expected photons or image quality reached the artificial-eye measurement plane.
- A photodiode or camera measurement does not prove that the user perceived or understood the content.
- A gaze shift after a presentation does not by itself prove comprehension or intent.
- A task outcome requires independent evidence and cannot be inferred solely from a model's prediction.

For training, the action-conditioned predictor must use the realized presentation event and its outcome status. A proposal-only action is not a physical display action. An admission denial must not be treated as if the overlay was shown.

### 3.3 Semantic presentation action

The model may propose:
- visual/audio/haptic/conventional modality;
- content reference and semantic purpose;
- target anchor and coordinate frame;
- world-locked, head-locked, eye-relative or screen-fixed mode;
- foveal/peripheral/full-field region;
- detail class and priority;
- depth/focus class supported by the provider;
- duration and expiry;
- privacy/accessibility constraints;
- explicit fallback list.

It may not propose low-level source/driver actuation. The ODE provider resolves semantic requests into a supported deterministic hardware mode under its own limits.

---

## 4. ODE capability and optical admission

### 4.1 Capability maps

A single optical capability object is not enough for adaptive visual allocation. The provider should expose or reference spatially and spectrally indexed quality maps:

\[
Q=Q(\theta_x,\theta_y,x_p,y_p,z_p,\lambda,p,T,c),
\]

where:
- theta_x/theta_y: field angle;
- x_p/y_p/z_p: pupil/eye position;
- lambda: wavelength;
- p: polarization state;
- T: thermal state;
- c: optical configuration/calibration.

Q may contain separate measures for:
- eye-plane luminance/spectral radiance;
- MTF and distortion;
- colour error and uniformity;
- eye-box coverage;
- transmission and ambient contrast;
- ghost/stray-light response;
- registration uncertainty.

This is not necessarily a live full tensor at runtime. A provider may supply calibrated bins, interpolation bounds or references to measurement maps, but must declare the interpolation domain and uncertainty. Extrapolation outside that domain must produce UNKNOWN or DEGRADED, not silently qualified output.

### 4.2 Admission conditions

For world-locked presentation, the local provider must check:
1. plan age and expiry;
2. optical report freshness;
3. provider capability for the requested mode and field region;
4. current optical configuration identity;
5. calibration epoch and dependencies;
6. pose timestamp, target frame and covariance/error bound;
7. eye-box coverage for the estimated eye position;
8. clock uncertainty and scanout deadline;
9. thermal and power qualification;
10. independent interlock clear state.

If a predicate fails, use only an explicitly permitted fallback, defer or suppress. No semantic confidence or WSM probability can repair invalid optics or calibration.

### 4.3 Optical quality versus authority

Optical quality is not an authorization state. A physically qualified overlay can still be inappropriate for the user or task. Conversely, a high-confidence interaction hypothesis cannot make an unqualified optical mode safe. The interaction and physical-admission decisions remain separate.

---

## 5. RT-JEPA–WSM integration

### 5.1 Structured state

The model should learn a predictive state over:

\[
S_t =
(S_t^{world},S_t^{user},S_t^{task},S_t^{device},S_t^{interaction}).
\]

Device state must contain ODE/OIS capability, configuration, calibration, health, thermal/power and link state. Interaction state must record what the system actually presented and what evidence followed it.

### 5.2 Input pathway

OIS/SIE and other modality providers emit calibrated feature windows with event references. The real-time model consumes:
- source-specific feature embeddings;
- event-time and uncertainty features;
- quality and missingness masks;
- calibration and device state;
- previous executed interaction/action records;
- causal task/world/device state versions.

The model outputs:
- latent future representation forecasts;
- predicted world/task/device/user-state proxies;
- candidate-action-conditioned outcome distributions;
- horizon and expiry;
- epistemic/aleatoric uncertainty;
- OOD and abstention state;
- exact evidence and configuration lineage.

Prediction records remain separate from canonical state. Only measurement-backed updates and verified outcomes modify canonical state.

### 5.3 Optical feedback training

The first training path should be the controlled P0 bench, not raw consumer deployment data.

For every trial:
1. log the target/world trajectory and independent fixture pose;
2. log OIS camera/IMU capture events and calibration;
3. log the semantic presentation proposal;
4. log admission/denial and reason codes;
5. log compositor frame and scanout receipt;
6. log photodiode/high-speed-camera or artificial-eye optical measurement;
7. log subsequent OIS and task evidence;
8. create outcome labels with explicit source and reviewer.

This permits the model to learn:
- whether requested world-locked content was physically presented;
- whether actual registration error predicts later interaction failure;
- whether a presentation region/anchor produces a useful response;
- whether frame slip, eye-box clipping or optical quality changes should trigger abstention;
- how the task state evolves after visual and nonvisual interactions.

It does not license the model to modify the source controller or interlock.

---

## 6. Compute and network placement

### Node A — visor

Retain locally:
- OIS camera/IMU capture and timestamping;
- short-horizon spatial pose and calibration lookup;
- ODE provider capability and current state;
- compositor/late-latch and scanout;
- display deadline checking;
- hardware watchdog, thermal/power monitor and independent source-disable.

### Node C — compute puck

Default host for:
- causal multimodal fusion;
- RT-JEPA–WSM recurrent/hierarchical state;
- IIPE interpretation and alternative hypotheses;
- candidate semantic presentation evaluation;
- task continuity and bounded personalization.

### Node D — workstation / external compute

Use for:
- offline training and dataset preparation;
- high-fidelity optical/spatial simulation;
- large-batch rollout comparisons;
- asynchronous generative reasoning and simulation.

The phone is an optional endpoint, not a required relay for the visor–puck interactive loop.

### Connectivity contracts

Payload, control, event-time and power/safety are separate contracts. BLE may handle discovery and low-rate management; camera, scene and render resources need an actual measured high-rate link. The selected USB-C/USB4 or Wi-Fi path must be tested for sustained bidirectional throughput, tail latency, clock uncertainty, loss, reconnect and privacy boundaries.

---

## 7. P0 experimental design

### Fixture

Use a non-laser monocular optical breadboard with:
- source and driver;
- relay and interchangeable combiner/guide coupon;
- rigid optical datum structure;
- artificial eye/pupil fixture;
- XYZ pupil and angular stages;
- target/motion reference and independent metrology;
- calibrated radiometer/photometer and spectrometer;
- MTF target and calibrated camera;
- photodiode/high-speed camera;
- temperature/current/voltage/power monitoring;
- common trigger/time reference;
- independent source-disable observer.

### Conditions

- C0: static head/screen-locked reticle baseline.
- C1: world-registered presentation using local pose and late-latching.
- C2: stale/uncertain pose injection.
- C3: frame/cassette remount or controlled slip and calibration invalidation.
- C4: field/eye-box clipping and degraded optical-quality injection.
- C5: clock epoch and link uncertainty injection.
- C6: compositor miss, display fault and source-disable response.

### Required measurements

- FOV by axis;
- 2D/3D eye-box coverage;
- eye-plane luminance/spectrum/colour;
- PPD and MTF versus field and pupil;
- distortion, ghosts and stray light;
- world transmission and ambient contrast;
- pupil/eye-to-display registration;
- pose-to-photon and camera-to-photon timing;
- thermal drift;
- source-disable response and recovery;
- repeatability after remount.

Every run carries exact module/configuration hashes, calibration references, instrument traceability, clock mappings, uncertainty, raw artifact SHA-256 and test status.

### P0 exit

A complete, reproducible event chain must exist from sensor capture and target motion through semantic presentation, admission, scanout, independent optical measurement and measured subsequent response. Model predictions should be evaluated against locked trajectories. Passing P0 does not prove human comfort, all-day usability or product qualification.

---

## 8. Required software work

The following interfaces are the immediate software bridge:
- OIS observation and calibration records;
- OpticalEngineCapability and OpticalStateReport;
- PresentationPlan and deterministic admission decision;
- PresentationLifecycleEvent and causal parent ledger;
- scanout/provider receipt;
- optical measurement record;
- subsequent response and task outcome record;
- model prediction record carrying input evidence, model/checkpoint hash, inference-completion time, validity and calibration lineage.

The current v0.27 branch adds the canonical presentation-event schema at schemas/presentation_event_v1.schema.json and the append-only reference ledger at src/oranthra/rt_jepa_wsm/presentation_events.py. Tests live in tests/test_presentation_event_contract.py and tests/test_presentation_event_ledger.py. The schema and ledger are in the v0.27 branch and are not yet merged.

---

## 9. Safety and evidence limits

- The first physical optical prototype remains non-laser.
- No human near-eye use before applicable optical-radiation and product-safety review.
- No learned model writes raw source or scanout controls.
- No remote dependency sits in the local deterministic display/safety path.
- No synthetic or simulator-derived signal is labelled measured OIS/BCI data.
- No source-panel brightness is presented as eye-plane luminance.
- No scanout receipt is presented as optical metrology.
- No gaze shift is presented as proof of intention.
- No task prediction is presented as a verified outcome.

The evidence hierarchy is analytic → synthetic → simulation → measured bench → measured user → independently reproduced. The evidence class must remain attached to every derived training label.

---

## 10. Immediate dependencies

1. Validate the v0.27 presentation event schema and ledger with the repository's supported Python environment.
2. Integrate the event references into the current ODE admission/provider adapter.
3. Define the event-time and prediction-generation timestamp contract.
4. Extend P0 measurement records to bind scanout frame IDs and optical configuration hashes.
5. Generate a replay dataset from deterministic P0 trajectories.
6. Train and compare a simple action-conditioned baseline before the hierarchical model.
7. Use the frozen P0 baseline to evaluate whether optics-aware interaction selection improves task outcome over a static interface.

The optical engine, eyewear and predictive model are now connected by an explicit experimental and software boundary. The next decision must come from a measured P0 trace, not from selecting a fashionable display technology or scaling the neural network.

---

## 11. Candidate requests and realized presentation effects are different model inputs

The v0.27 RT-JEPA–WSM successor now uses separate action feature schemas. The candidate request is a semantic plan that exists before ODE admission. The realized effect is the record of what the provider admitted, committed, scanned out or measured. They must not share a single untyped action vector.

- Candidate presentation features: 32 values covering modality, anchor, region, detail, focus class, priority, requested duration, attention/fallback flags and optional normalized target geometry.
- Realized presentation-effect features: 62 values covering the semantic request plus admission/output state, optical quality, pose/calibration status, latency and eye-box coverage validity.

The RT-JEPA–WSM model has three separate pathways: (1) the recurrent history state receives past realized effects; (2) the supervised transition-action encoder receives the realized effect sequence that caused each future observation target; and (3) the prospective candidate-action encoder receives only semantic requests whose future admission/scanout outcomes are not yet known.

The 32/62-dimensional adapters and the separate model dimensions are in the v0.27 PR #40 branch. The exact feature layout and causal training requirements are specified in docs/70_PRESENTATION_ACTION_SEMANTICS_AND_MODEL_V03.md. These are software contracts and synthetic-model interfaces; they do not establish a measured ODE/OIS system.

Training data must align an executed effect with the subsequent observation window it actually preceded. A denied or deferred request is an explicit no-output effect, not a displayed visual action. A scanout receipt is not an independent optical measurement. Optical measurement records must retain raw artifact hashes, configuration identity, calibration and instrument traceability.



## 12. Nonvisual interaction output is a first-class physical effect

The same interaction compiler may request visual, audio, haptic or conventional output. Only visual output uses the ODE scanout/optical-measurement chain. Audio/haptic/conventional output must not be represented as if photons were presented.

The v0.27 model-side realized-effect vector therefore has six output states:
- NOT_PRESENTED;
- COMMITTED;
- SCANNED_OUT;
- MEASURED;
- UNKNOWN;
- NONVISUAL_OUTPUT_REPORTED.

The resulting realized-effect feature width is 62 (candidate semantic request remains 32). For nonvisual output, the provider must report an output receipt and modality. Optical eye-box and photometric measurements remain absent/not-applicable; they are not fabricated as zero-valued optical measurements.

The canonical lifecycle schema adds NONVISUAL_OUTPUT_RECEIPT, event-time semantic OUTPUT_TIME, producer INTERACTION_OUTPUT_PROVIDER, and effect state OUTPUT_REPORTED. A subsequent OIS/user-response event may cite a nonvisual provider receipt as a causal parent. The interaction model must distinguish request proposed, provider admitted or rejected, nonvisual output actually reported, subsequent response observed, and task outcome assessed.

The schema and ledger live in PR #40. This eyewear interface document records the shared contract; it does not claim an audio/haptic provider has been built or measured.

The synthetic presentation benchmark in PR #40 now distinguishes a nonvisual provider output receipt from no-output. Its gaze/task response is applied only after a simulated provider receipt has been recorded. This remains a toy synthetic process, not a model of actual human response.
