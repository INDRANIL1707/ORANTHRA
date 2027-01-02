# INT Programme II — Embodied Autonomous Intelligence

**Model portfolio:** EWSM-0, with RT-JEPA–WSM as one candidate predictor lineage  
**State register:** CWSR  
**Qualification gate:** MQG-0  
**Evaluator:** UWERT-Embodied  
**Status:** research and software qualification programme; no Level-5 autonomy claim  
**Prepared:** 24 December 2026

## 1. Research question

Can an embodied system maintain a sufficiently accurate, uncertainty-aware world state to predict action-conditioned consequences, choose informative observations, act safely, detect model mismatch and recover under unfamiliar physical dynamics?

The programme is not a single model benchmark. It evaluates the closed loop: sensor timing and quality, state registration, prediction, planning, control, safety, failure handling and resource constraints.

## 2. Architecture and semantic boundaries

- EWSM-0 is the pre-UWERT model portfolio for embodied world-state estimation and prediction.
- CWSR is the canonical world-state register.
- RT-JEPA–WSM is one predictor candidate, not the entire intelligence architecture or the canonical world-state ontology.
- MQG-0 qualifies models and system configurations before independent evaluation.
- UWERT-Embodied evaluates the resulting system against frozen tasks, baselines and audit rules.

A predicted latent state is not automatically a verified world-state update. Evidence registration, model prediction, persistent belief, action authority and execution outcome must remain distinct.

## 3. Existing evidence and limitations

The v0.7.6 Cycle-5 research package includes:
- Programme II EWSM-0 model portfolio and CWSR;
- information-aware sensor scheduling under correlated Gaussian noise;
- exact subset optimisation for small sensor sets and greedy fallback for larger sets;
- reduced-order 2D simulation and predictive/qualification scaffolding;
- hidden-parameter and regime-shift research;
- a broad test suite with an identified task-schema mismatch in one orchestration test, described in the cross-programme validation report.

The project state explicitly states that the reduced-order 2D simulator is not MuJoCo/Isaac, not 3D rigid-body/contact qualification and not physical validation. The sensor-scheduling sweep is synthetic and does not measure physical sensor energy. Lean/TLA+ source and other formal artifacts must be reported according to their actual compile/model-check status.

## 4. Proposed decisive experiment

Select a task with hidden dynamics or a controlled regime shift. Freeze:
- world-generator families and train/test split;
- observation and action spaces;
- episode seeds and time horizon;
- sensor freshness/latency constraints;
- compute and energy budgets;
- failure and recovery definitions;
- success and safety criteria.

Compare:
1. RT-JEPA–WSM candidate predictor;
2. an RSSM/state-space baseline;
3. an explicit system-identification/model-based control baseline;
4. a direct-policy baseline.

Test passive prediction and intervention-conditioned prediction separately. Include sensor dropout, stale/asynchronous observations, hidden parameter shifts, contact/friction variation and actuator mismatch where supported by the environment.

Report multi-step prediction error, calibration, intervention consistency, task success, recovery time/cost, safety violations, deadline success, age of information, compute cost and energy where actually measured.

Run a development pilot, then freeze the confirmatory protocol and hold out entire dynamics/generator families. Do not tune on confirmatory environments.

## 5. Questions for an external reviewer

1. Which hidden-parameter or partially observable task best isolates the value of explicit epistemic uncertainty?
2. What are the strongest baselines for action-conditioned world models in the selected task?
3. How should model uncertainty influence safe action selection without becoming an uncalibrated confidence heuristic?
4. Which failures should be treated as model mismatch, sensor fault, actuator fault or task ambiguity?
5. What minimum physics-engine or hardware-in-loop evidence is required before making an embodied-autonomy claim?

## 6. Intended reviewer fit

Andrea Bajcsy / CMU Intent Lab is a strong first contact for uncertainty-aware safe interaction and latent world-model evaluation. The research request is to critique the benchmark and safety-evaluation design, not to endorse the complete INT architecture.

## 7. Evidence boundaries

**Existing:** model portfolio, state-register and qualification architecture, synthetic simulation and sensor-scheduling references, software tests and research papers.

**Proposed:** controlled intervention benchmark, strong baseline comparison, closed-loop recovery and independent qualification.

**Not established:** general autonomy, robust real-world deployment, Level-5 autonomy, physical safety qualification, or a proven advantage over current world-model/robotics systems.
