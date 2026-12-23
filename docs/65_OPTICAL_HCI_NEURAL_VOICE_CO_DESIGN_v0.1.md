# KEI Optical–HCI–Neural–Voice Co-Design v0.1

**Status:** integrated logical architecture proposal. No optical/BCI hardware performance or user interaction result is claimed.

## 1. Core design principle

The optical engine and HCI system are coupled, two-way subsystems. The optical engine is not a passive display attached after intelligence has decided what to say. It consumes semantic presentation intent and physical context, renders through a constrained optical field, and returns measured/estimated state—eye-box, registration, gaze, image quality, display timing, calibration validity and thermal status—to the interaction system.

Likewise, BCI and voice are not separate assistant products. They are source-specific input pipelines that propose evidence and intent hypotheses to the same persistent intent model. They retain different signal physics, error distributions, timing and privacy properties.

## 2. Unified intent-to-physical-interaction path

~~~text
VOICE -> AIE ----\
GAZE -> OIS ------\
GESTURE -> GIE ----+--> Sensorium event-time/provenance
EEG/EOG/sEMG -> NAE/NIRA --/              |
WORLD CAMERAS + IMU -> SIE ---------------/
                                             |
                                   RHWCC B/W/T/M/U/P
                                             |
                                 IIPE / KEI intent graph
                                             |
                         task/kernel plan + uncertainty + policy
                                             |
                                Interaction Compiler
                              /          |          \
                         OPTICAL       AUDIO       HAPTIC/
                         PRESENTATION  RESPONSE    CONVENTIONAL
                              |
                   HCI / Optical Scene Contract
                              |
             local deterministic compositor and scanout
                              |
                       physical photons
                              |
            user response, gaze, gesture, voice, task outcome
                              |
                  measured/observed evidence return
                              |
                    intent/task/outcome memory
~~~

The path is bidirectional and event-driven. Not every task requires BCI, gaze or optics. A modality can be absent or degraded without changing the semantic task identity.

## 3. Modality-specific input channels

| Channel | Physical/data path | Output to KEI | Principal uncertainty/failure |
|---|---|---|---|
| Voice | Microphone → AIE sample assembler/DSP/VAD/ASR adapter | transcript/hypothesis, timing, speaker/source and confidence references | noise, clipping, overlap, ASR alternatives, clock/sample gaps |
| Gaze/ocular | inward camera/EOG → OIS calibration and gaze estimation | gaze ray/fixation and covariance, eye-state and calibration epoch | remount, occlusion, pupil estimation, drift, eye movement ambiguity |
| Gesture | camera/IMU/EMG sensor → GIE | typed gesture event/trajectory with source time and quality | false gesture, motion artefact, frame mismatch |
| Conventional input | touch/keyboard/pointer/application APIs → CIE | explicit UI event and source state | application focus, stale UI state, duplicate/late events |
| Neural/somatic | NAE acquisition → quality/artefact monitor → NIRA | intent hypothesis distribution including NONE/ABSTAIN | low SNR, contact, montage, user/session drift, artefacts |
| World/context | outward cameras, IMU, device/environment telemetry → SIE/OIS | world frame, object/scene state and uncertainty | localization drift, obstruction, stale frame, lighting and motion |

Never combine EEG, EOG, camera gaze and sEMG as if they are the same physical measurement. Their individual acquisition, calibration and artifact models remain separate.

## 4. Cross-modal intent construction

Each modality emits evidence with:
- source/device and modality identity;
- capture time, clock domain/epoch and uncertainty;
- calibration and signal-quality state;
- evidence/provenance reference;
- candidate labels or semantic payload;
- expiry/freshness and privacy class.

IIPE/KEI may combine compatible evidence only when:
- class/semantic vocabularies align or an explicit translation kernel is used;
- temporal uncertainty and maximum skew are within the task contract;
- repeated evidence is deduplicated;
- source dependence/correlation is represented;
- stale or poor-quality channels are discounted or rejected;
- NONE/ABSTAIN and alternative hypotheses remain available.

A confidence score from one model does not become a universal confidence for the whole system. Preserve per-source reliability and the method used for calibration.

A user can begin with voice, refine with gaze, correct with gesture or neural/somatic input and then confirm through a direct channel. A modality switch is a new evidence event linked to the same intent, not a blind replacement of prior context.

## 5. The optical engine contract with HCI

The optical engine should expose to HCI/KEI:
- supported presentation surface and active mode;
- field of view, active field and eye-box state;
- exit pupil / pupil location and applicable uncertainty;
- eye relief/IPD/fit profile references where available;
- display refresh, scanout phase and compositor deadline;
- luminance, contrast, colour and image-quality status;
- distortion, world transmission, occlusion/ghost state;
- spatial registration transform and covariance;
- gaze/pose event time, uncertainty and calibration epoch;
- temperature/power/headroom and thermal degradation state;
- source-enable, interlock and fault-latch status.

HCI/KEI supplies:
- semantic content and task/intent reference;
- target object/frame and desired spatial anchoring;
- presentation density and priority;
- permitted visual modality and privacy class;
- deadline/freshness and cancellation;
- whether the output is informational, navigational, confirmation-requesting or safety-related;
- explicit degradation/fallback preference.

The interface is semantic, typed and versioned. HCI does not drive laser current, low-level scan timing or hardware source enable directly. Learned models never become optical safety controllers.

## 6. Local optical/HCI fast path

The world-registered path remains local and deterministic:

camera/IMU capture → timestamp/clock mapping → pose/VIO → spatial transform and covariance → late-latched presentation state → compositor/scanout → photons.

KEI may prepare future semantic content in parallel. It must not block local stabilization while waiting for neural decoding, cloud inference or a long-running planner.

If pose, gaze, calibration or eye-box validity fails, the HCI runtime may switch to non-world-locked placement, lower information density, audio/haptic delivery or no-op. It must not keep presenting a confidently world-locked overlay using stale transforms.

## 7. Interaction Compiler coupling

The Interaction Compiler chooses whether to present, ask, defer or do nothing and chooses the least-disruptive adequate channel. Its inputs include:
- task urgency and success requirement;
- user attention/busy state;
- intent ambiguity and evidence quality;
- optical feasibility and registration confidence;
- audio availability/noise/privacy;
- haptic and conventional input availability;
- interruption, energy and privacy costs;
- explicit confirmation requirements.

The compiler's output is a presentation plan or a request for confirmation. It does not execute an external action. Confirmation must be a direct user receipt bound to the exact command request.

## 8. BCI/HCI closed-loop design

NIRA outputs remain hypotheses. A neural/somatic hypothesis may support a low-impact selection or task navigation when confidence, quality and calibration pass the relevant gate. High-consequence or irreversible action still requires the appropriate direct confirmation and CFR authority policy.

The feedback loop includes:
- decoder proposal and alternatives;
- displayed/audio/haptic feedback showing what the system believes;
- user correction/rejection;
- updated intent version;
- logged decoder/calibration version and source evidence;
- future evaluation against held-out task/user sessions.

Do not assume imagined speech or arbitrary thought decoding. The initial practical baseline remains task-appropriate voice, gaze, gesture and peripheral somatic signals. EEG must demonstrate incremental value against that baseline with artifact controls and participant/session-held-out evaluation.

## 9. Optical/interaction co-design experiments

The virtual/bench programme must not treat optical field or frame rate as standalone success. The task outcome includes:
- registered target selection error;
- stale-pose and missed-frame rates;
- capture-to-photon latency distribution and uncertainty;
- eye-box/field/image-quality constraints;
- user correction and interruption cost;
- energy/power/temperature;
- gaze/gesture/voice/BCI input latency and false activations;
- safety/fault behavior when tracking or inference is lost.

Use matched tasks and ablate modalities one at a time. Separate virtual scene results, calibrated optical bench results and human interaction outcomes. A simulated pupil map is not measured eye-box performance, and a UI mockup is not an HCI experiment.

## 10. Open interface decisions

- which optical state variables are measured versus model estimates;
- the standard spatial coordinate frames and uncertainty propagation;
- exact gaze-to-object binding semantics and dwell/selection alternatives;
- how HCI compositor state links to a Task Capsule;
- which neural/somatic event classes can be used without direct confirmation;
- how to measure attention and interruption without invasive or unreliable proxies;
- what fallback is acceptable when the optical path is unavailable;
- which timing guarantees are required for presentation versus command execution.

Do not freeze component-level optical prescriptions or BCI performance claims in this document. Those require physical model/bench correlation and separate verification.
