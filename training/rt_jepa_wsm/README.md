# RT-JEPA–WSM Training Workbench

This workbench starts with a controlled synthetic spatial benchmark to test
causal sequence plumbing, persistent state, multi-horizon action conditioning,
joint outcome loss and split auditing. It is not BCI training, a V-JEPA
reproduction, real-user validation or evidence of physical optical performance.

## Model contract

The model consumes modality-specific feature streams emitted by versioned OS
adapters. Initial synthetic modalities are vision, gaze, IMU, gesture-action
proxy and optical-position proxy. No synthetic EEG/EOG/sEMG is generated.
Real NIRA neural features will be connected only through real acquisition and
permission-audited datasets.

The fast model path separates:
1. source time / validity / structured acquisition quality;
2. modality-specific feature encoding;
3. masked multimodal fusion;
4. recurrent causal world-state estimation;
5. candidate-action-conditioned multi-horizon latent prediction;
6. a task-specific joint categorical law over the next observation class and
   successor state proxy.

The JEPA target encoders are EMA copies of the context encoders. Future
observations are used only by the stop-gradient training target branch, never
by online prediction. The joint categorical head is a task-specific discrete
approximation; do not generalize it to arbitrary continuous world-state laws.

## Run

From the repository root, install the optional dependencies and execute:

    pip install -r requirements-rt-jepa.txt
    PYTHONPATH=src:training/rt_jepa_wsm python training/rt_jepa_wsm/train.py --device auto

The run stores model weights and a JSON provenance manifest under
artifacts/rt_jepa_wsm. Raw participant recordings are not downloaded or stored.

## Evidence and gates

- Dataset type is SYNTHETIC_MODEL_ONLY.
- The dataset labels are generated from agent-visible noisy vision/IMU proxies.
- Evaluator-only simulator truth is not passed to model.forward or training_loss.
- Split auditing is by episode identity and exact sampled world configuration.
- Test environments use held-out parameter ranges and within-episode dynamics
  changes; these are first protocol controls, not proof of transfer to real worlds.
- Compare the model against persistence, observation-only, clip-based and
  action-conditioned baselines under matched seeds and compute.
- Report multi-horizon task-space error, joint NLL/Brier, factorized-null NLL,
  calibration, false intervention claims, latency, memory and compute.
- Never call a synthetic modality proxy a BCI signal or an optical hardware measurement.

## RT-JEPA–WSM reference revision 0.3

The v0.27 research branch has extended the target branch to a full EMA copy of:
- modality-specific encoders;
- quality and time projections;
- modality attention-scoring modules;
- fusion query and missing-observation token.

The target branch remains stop-gradient. The online/context branch is the trainable path. The update_target_encoders method updates the complete target representation/fusion stack after an optimizer step.

The model now trains its positive latent-scale head using a validity-masked diagonal Gaussian negative log-likelihood. The reported scale_nll is a training objective in the learned latent space. **It is not yet calibrated uncertainty about physical eye pose, optical image error, user intent or world-state error.** Those require held-out reliability tests and physical measurement correspondence.

Future target windows with no valid modality are excluded from latent, scale and joint-outcome loss. The training report includes:
- total, latent, joint and scale NLL;
- valid future-target count;
- per-dimension latent standard deviation;
- fraction of active latent dimensions;
- covariance effective rank and normalized effective rank;
- test-set representation-geometry report.

These metrics are collapse and training-health diagnostics, not evidence that the latent representation is semantically sufficient. A high effective rank is not proof that the representation encodes the correct world/task variables.

## ODE interaction data lineage

The v0.27 branch also adds a semantic presentation lifecycle:

Presentation proposal → admission/rejection → compositor commitment → scanout receipt → optical measurement → subsequent response → outcome assessment.

The schema and append-only ledger separate:
- proposal from realized output;
- event/capture time from ingestion time;
- scanout receipt from independent optical measurement;
- subsequent user response from task outcome;
- measured evidence from simulated/system-recorded evidence.

Rejected or unscanned presentations must not be encoded as if they were visible actions in the RT-JEPA training sequence. The ledger contains no low-level source-enable, current, phase or register controls.

## Required next training gates

1. Run the current model, streaming, event-ledger and diagnostics tests across the supported Python matrix.
2. Reproduce a synthetic baseline training run and store the exact checkpoint hash and training manifest.
3. Compare the complete target EMA stack with the former partial-target implementation, using the same seeds and compute budget.
4. Compare point-only latent regression against the trained scale-NLL variant; report NLL and interval calibration on held-out episodes.
5. Add explicit representation-collapse ablations (unregularized, variance-floor, covariance/SIGReg-style alternatives) rather than treating diagnostics alone as prevention.
6. Compare action-shuffled, action-zero and action-delayed controls to verify that the predictor uses executed actions.
7. Keep all claims at SYNTHETIC_MODEL_ONLY until real optical/interaction evidence enters the data pipeline.

## Typed presentation action interface 0.3

The model now supports distinct action dimensions:
- executed-action history: features describing the request plus the realized disposition/output of the past action;
- candidate-action sequence: semantic request features available before admission or output.

The active adapter module is src/oranthra/rt_jepa_wsm/presentation_actions.py. It currently emits 62 executed-effect features and 32 candidate-action features. The model's GRU history path accepts the executed-effect dimension; its action-sequence predictor accepts the candidate-request dimension. The legacy shared numeric action dimension remains supported for the original synthetic spatial benchmark.

The candidate encoder contains no admission, scanout, metrology or future-response fields. The executed-effect encoder includes admission/output state, quality, pose/calibration validity and optional latency/eye-box evidence. A rejected or deferred request cannot be encoded as scanned-out output; measured output requires an optical measurement and provider receipt.

These typed encoders and separate-dimension model support are now implemented and unit-tested in the branch, but the new presentation-action training pipeline is not yet connected to measured P0 optical data. The existing training command still trains the legacy synthetic spatial benchmark with shared numeric action dimensions.

## Synthetic presentation-interaction training runner

The branch now includes:
- training/rt_jepa_wsm/synthetic_presentation.py — a causal toy environment in which the realized presentation effect changes subsequent gaze/task proxy dynamics;
- training/rt_jepa_wsm/train_presentation.py — RT-JEPA–WSM v0.3 trainer using 62-dimensional realized effects and 32-dimensional semantic candidate actions;
- tests/test_rt_jepa_wsm_presentation_training.py — deterministic data, hidden evaluator-truth isolation, typed tensor dimensions and model integration tests.

The trainer produces IID validation/test metrics plus a deliberately shifted synthetic test with higher toy response gain, more feature noise/dropout and higher calibration-fault rates. It reports correct-vs-zero-vs-shuffled executed-action loss and candidate-rollout latent sensitivity. Those are diagnostic outputs and need matched simple baselines.

The entire workbench is labelled SYNTHETIC_MODEL_ONLY. It must not be interpreted as a model of actual human gaze or attention, a measured OIS, or a validated ODE optical effect. The real interaction model still requires P0 artificial-eye, metrology, motion-stage and timing records before real-world training claims.


The realized-effect feature vector includes a dedicated NONVISUAL_OUTPUT_REPORTED state. Audio/haptic/conventional output must carry its own provider receipt and is not represented as visual scanout or optical measurement. Synthetic gaze/task response is applied only when the appropriate simulated provider output is recorded.


Nonvisual interaction lifecycle is supported by the presentation event schema through NONVISUAL_OUTPUT_RECEIPT. It uses OUTPUT_TIME, producer INTERACTION_OUTPUT_PROVIDER, provider configuration/calibration references and an explicit modality (AUDIO/HAPTIC/CONVENTIONAL). Subsequent response events may cite this receipt. This branch is distinct from visual scanout and optical metrology.
