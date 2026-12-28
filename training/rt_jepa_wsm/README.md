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
