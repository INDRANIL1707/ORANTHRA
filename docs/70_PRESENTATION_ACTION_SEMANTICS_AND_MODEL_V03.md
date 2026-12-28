# ORANTHRA — Presentation Action Semantics and RT-JEPA–WSM v0.3 Interface

**Document:** ORA-INT-070  
**Revision:** 0.1  
**Date:** 2026-12-28  
**Status:** typed feature and model-interface specification; not a trained model result or physical display validation.  
**Scope:** semantic interaction action, realized ODE effect, training sequence semantics, feature layout, model tensor interfaces and test requirements.

---

## 1. Problem statement

The current RT-JEPA–WSM reference model originally used one numeric action dimension for both history and future candidate actions. This is adequate for the original synthetic point-mass benchmark, but it is not semantically adequate for ORANTHRA.

ORANTHRA needs to distinguish:
- **Candidate request:** a semantic interaction/presentation the system is considering.
- **Admission decision:** what the local hardware/provider permits.
- **Executed effect:** what the system actually committed or produced.
- **Observed physical output:** what the display controller and independent metrology report.
- **Subsequent response:** what OIS and other sensors observe after the effect.
- **Outcome:** whether the task progressed, failed or remains unknown.

These are causally related but are not interchangeable labels.

A candidate may be proposed, denied, deferred, admitted but not committed, committed but not scanned out, scanned out but not independently measured, or measured with a partial/degraded field. Training on the candidate request as though it were the realized action introduces intervention-label error. Training on an optical measurement as though it were an available candidate feature introduces future-information leakage.

The model therefore needs two separate action representations:

\[a_t^{\\mathrm{exec}}\\in\\mathbb R^{d_e},\\qquad a_{t+h}^{\\mathrm{cand}}\\in\\mathbb R^{d_c},\\qquad d_e\\ne d_c\\ \text{is allowed}.\]

The model has three distinct action paths. Its recurrent history path consumes past realized action/effect features. A training-only transition-action GRU consumes the realized action sequence that actually caused the future observation target. A separate candidate-action GRU consumes semantic request features during prospective inference. The two future-action encoders map into the same prediction space, but the candidate path never receives future admission/scanout/metrology facts. The outcome of the candidate action is predicted, not supplied.

---

## 2. Causal time semantics

Let o_t denote a causal observation snapshot after an event-time watermark. Let a_t^exec denote the effect of the action initiated after snapshot o_t. Then the transition target is:

\[o_t,\\ a_t^{\\mathrm{exec}}\\longrightarrow o_{t+1}.\]

The context input at time t+1 includes the previously realized action:

\[h_{t+1}=F_\\theta(h_t,z_{t+1},a_t^{\\mathrm{exec}}).\]

For prospective candidate evaluation, the predictor receives:

\[\\hat z_{t+h}=P_\\theta(h_t,a_{t:t+h}^{\\mathrm{cand}},h).\]

The candidate branch must not receive future admission result, future compositor frame identity, future scanout sequence, future optical measurement, future gaze/user response or future task outcome. At inference, those are predicted outcomes. Once the action is executed, the realized record becomes a historical input for later state updates.

### 2.1 Timing and event lineage

Every realized-action vector retains a sidecar record with episode/session ID, plan/request ID, action schema ID/version, event IDs and causal parent IDs, producer and device identity, event time, capture/scanout semantics, clock domain/epoch and uncertainty, ingestion time (independently preserved), optical configuration and calibration references, evidence class and privacy class.

The numeric feature vector is not a substitute for this lineage.

---

## 3. Candidate presentation feature schema v1

The implementation is in src/oranthra/rt_jepa_wsm/presentation_actions.py.

The candidate feature vector has 32 values:

| Block | Width | Meaning |
|---|---:|---|
| Modality | 5 | visual, audio, haptic, conventional, none |
| Anchor mode | 5 | world-locked, head-locked, eye-relative, screen-fixed, not-applicable |
| Presentation region | 5 | foveal, peripheral, full-field, system overlay, not-applicable |
| Detail class | 4 | low, normal, high, not-applicable |
| Focus class | 5 | fixed, multi-plane, varifocal, holographic, not-applicable |
| Priority | 1 | normalized integer priority in [0,1] |
| Requested duration | 1 | log-normalized duration |
| User-attention requirement | 1 | boolean |
| Non-visual fallback exists | 1 | boolean |
| Target u,v | 2 | normalized display/target coordinates, each in [-1,1] |
| Target depth | 1 | positive log-normalized depth |
| Target geometry valid | 1 | boolean mask |

The candidate record also carries content_ref and plan_id as sidecar lineage. These identifiers are not treated as semantic embeddings.

The encoder returns CANDIDATE_ACTION_DIM = 32.

### 3.1 Why a semantic request is not raw display control

The candidate vector may express that a high-detail visual item should be placed in the foveal region, world-locked to a target, with a non-visual fallback. It does not encode source current, pixel drive, phase, grating angle, scan waveform or register values.

A deterministic ODE provider resolves the semantic request against the supported capability map and physical state.

---

## 4. Executed presentation effect schema v1

The executed-effect vector has 62 values. Its output-stage one-hot has six categories, including NONVISUAL_OUTPUT_REPORTED:

| Block | Width | Meaning |
|---|---:|---|
| Candidate semantic request | 32 | exact semantic request that led to this effect |
| Admission state | 4 | admitted, rejected, deferred, not-checked |
| Output stage | 6 | not-presented, committed, scanned-out, measured, unknown, nonvisual-output-reported |
| Optical quality | 6 | qualified, degraded, stale, invalid, not-measured, not-applicable |
| Pose validity | 4 | valid, degraded, invalid, not-applicable |
| Calibration state | 5 | current, stale, invalid, unknown, not-applicable |
| Actual latency | 1 | log-normalized measured/reported latency |
| Latency-valid flag | 1 | whether the latency value exists |
| Eye-box coverage | 1 | ratio in [0,1], where a defined map permits such aggregation |
| Coverage-valid flag | 1 | whether the coverage value exists |
| Optical-measurement-available flag | 1 | whether independent optical measurement is linked |

The encoder returns EXECUTED_EFFECT_DIM = 62. The extra output category is `NONVISUAL_OUTPUT_REPORTED`, a provider receipt for audio, haptic or conventional output; it is not a scanout or optical measurement.

The sidecar must retain the scanout receipt, measurement record, raw artifact hash, calibration and optical configuration references. The feature vector alone cannot represent a complete optical measurement map.

### 4.1 Validation invariants

- An admitted/committed/scanned-out/measured output cannot originate from a rejected or deferred admission.
- Scanned-out, measured or non-visual reported output requires a provider receipt reference.
- A measured visual output requires an optical measurement flag. A nonvisual output must not carry eye-box or optical-metrology fields.
- Optical measurement availability is not inferred from scanout acknowledgement.
- Unknown/stale/invalid optical quality remains explicit.
- Missing latency and coverage have separate validity flags; zero does not silently mean a measured zero.
- Candidate requests cannot contain admission/scanout/metrology fields.

---

## 5. RT-JEPA–WSM v0.3 tensor boundary

RTJEPAWSMConfig now accepts executed_action_dim and candidate_action_dim. The legacy action_dim remains as a compatibility default when either typed dimension is not supplied.

| Tensor/API | Shape | Semantic content |
|---|---|---|
| past_actions | [B,T,d_e] | realized action/effect history |
| executed_actions | [B,T-1,d_e] | effects that caused subsequent observation windows |
| candidate_action_sequences | [B,H,d_c] | semantic candidate requests for future rollout |
| previous_action in streaming | [B,d_e] | newly realized effect since previous state |
| predicted latent | [B,D] | future latent representation |
| latent scale | [B,D] | learned latent-space dispersion parameter, not yet calibrated physical error |
| joint logits | [B,C_o,C_s] | current task-specific discrete observation/successor proxy |

Model structure:
- the recurrent context GRU receives the online fused representation plus d_e past executed-effect inputs;
- the executed-transition GRU receives d_e realized actions during training and causal replay;
- the candidate-action GRU receives d_c semantic candidate requests during prospective inference;
- the executed-transition and candidate-action GRUs map to the same memory_dim predictor input;
- no future realized-effect fields enter the candidate action path.

This third pathway is essential. The supervised transition target was caused by an executed action, not by an unadmitted semantic request. Conversely, planning must consider a semantic candidate before its admission and physical outcome are known. Reusing one action GRU for both is not valid when the schemas and dimensions differ.

The current legacy synthetic spatial trainer still uses shared numeric action dimension 2. The new model dimension split and the typed encoder are available, but the typed presentation-action benchmark and P0-derived training set are not yet integrated.

---

## 6. Training sequence construction

For each episode:
1. ingest OIS/SIE and other modality events up to a causal watermark;
2. construct the observed feature snapshot o_t;
3. assemble any semantic candidate request for the next interaction;
4. record the actual ODE admission decision;
5. record compositor/scanout events and independent metrology where available;
6. construct the realized effect vector a_t^exec;
7. collect subsequent observations o_{t+1};
8. link task outcome labels and evidence.

Training windows must align the realized effect with the transition it actually preceded. A proposal denied at step t must be encoded as rejected/not-presented, not as a successful visual effect.

### 6.1 Candidate rollouts

For the same causal history h_t, evaluate visual world-locked candidate, visual head-locked candidate, peripheral versus foveal region, lower versus higher detail, audio/haptic/conventional fallback, and observe/defer/no-op.

Each candidate has its own semantic request vector. The model predicts distributions over future world/user/task/device/interaction states. A future admission or scanout result is not supplied to the candidate predictor.

### 6.2 Action-faithfulness tests

Required interventions: correct executed action, zero action, shuffled executed actions, temporally delayed actions, proposal-only with no admission, rejected request/no output, admitted but compositor not committed, scanout without independent optical measurement, and measured output with partial eye-box coverage.

If action shuffling or removal does not materially affect appropriate future-state predictions on an action-sensitive task, the model has not demonstrated action-conditioned dynamics.

---

## 7. Required model evaluation

For candidate action a and horizon h, evaluate the distribution over world, user, task, device and interaction states conditioned on causal history and candidate action.

Required reports: latent prediction loss by horizon; physical/task-space errors where ground truth exists; task outcome calibration; action-sensitivity under interventions; candidate ranking regret in controlled simulator tasks; risk/coverage and selective-prediction curve; prediction interval coverage and sharpness; subgroup/session/device/fit generalization; end-to-end model and transport latency; memory/power/thermal cost at the puck and visor.

The 62-dimensional executed effect is not a universal action ontology. It is a versioned feature adapter for the first ODE interaction benchmark. Future robotic, application and external-machine actions require their own typed action families and an explicit versioned action adapter.

---

## 8. Immediate build sequence

1. Run unit tests for presentation_actions.py, the two future-action GRUs and the split-dimension model path.
2. Execute training/rt_jepa_wsm/train_presentation.py on the synthetic presentation-interaction environment.
3. Inspect the run manifest and verify disjoint episode/configuration IDs, checkpoint hash, model contract, action-ablation metrics and candidate-rollout sensitivity.
4. Compare correct, zero, shuffled and delayed realized-action conditioning; compare candidate visual/nonvisual and foveal/peripheral rollout outputs.
5. Add a static/rules baseline and a matched model without the realized-action channel; retain persistence and a simple recurrent predictor.
6. Link the synthetic event stream to the presentation lifecycle ledger; preserve SYNTHETIC_MODEL_ONLY.
7. Replace synthetic proxy transitions with P0 artificial-eye/motion-stage/photodiode records when physical experiments are available.
8. Keep the legacy shared-action model as a baseline; do not silently replace its checkpoints or metrics.

**Acceptance rule:** the typed action interface is useful only when it improves action-faithful forecasting and interaction selection against a matched model that does not receive the correct realized action, while maintaining causal integrity and a calibrated uncertainty/abstention policy.
