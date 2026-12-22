# ORANTHRA paper and experiment programme v0.20

## P01 — Reciprocal Human–World–Compute Architecture
Candidate contribution: typed six-component state (body/world/task/machine/uncertainty/policy), evidence/hypothesis rails, multirate timeline, adaptive interaction and authority separation. Baselines: context-aware computing, fixed-modality HCI, current OS agents, mixed-initiative and HRI systems. Falsifier: simpler event/context runtime performs as well or adaptive state increases burden.

## P02 — Evidence-Anchored Neural/Somatic Reconstruction
Candidate contribution: continuous partial reconstruction with receiver-aware quality, causal temporal state, explicit direct/context/predicted stages and revision-safe evidence links. Baselines: Riemannian/linear, TCN/GRU, Conformer/CTC/RNN-T, NeuroRVQ-like tokenization and JEPA-style predictive representation. Falsifier: context does not improve held-out users/sessions or increases unsupported insertions/false activations.

## P03 — Least-Disruptive Interaction Compiler
Candidate contribution: choose channel/timing/content density/confirmation/fallback/no-op under task, attention, privacy, latency and energy constraints. Baselines: visual-only, voice-only, haptic-only, fixed multimodal, user-selected. Falsifier: no improvement in task completion or increased interruption/workload.

## P04 — Adaptive Near-Eye Optical Engine
Candidate contribution: normalized trade-space for waveguide, holographic, retinal, multifocal and hybrid/foveated systems; pupil/gaze/power/thermal co-design. Needs RCWA/FDTD/CGH plus physical camera/optical bench data. Falsifier: adaptive control does not improve image quality/energy/comfort at fixed constraints.

## P05 — Task Capsules and Federated Runtime
Candidate contribution: portable task state with evidence, permissions, checkpoints and execution receipts. Needs desktop plus second-device vertical slice, failure/recovery tests and latency/energy traces. Falsifier: capsule complexity exceeds the recovery/task-continuity benefit.

## Abstract drafts

### P01
We propose an interaction environment that maintains task-relevant state across human body, physical/digital world and heterogeneous compute rather than binding interaction to a fixed device, application or input modality. The state is partitioned into body, world, task, machine, uncertainty/provenance and policy/authority components. Observation evidence is kept distinct from reconstructed hypotheses; interaction planning is separate from permissioned execution. We define event-time, capability and task-continuity contracts and an evaluation against context-aware and fixed-modality baselines. The principal hypothesis is that reciprocal state and adaptive interaction reduce task friction and improve recovery without increasing interruption, false activation, privacy exposure or energy. This paper defines the architecture and falsifiable protocol; system-level advantage is not yet demonstrated.

### P02
We propose continuous neural and neuromotor information reconstruction that co-designs source-specific transduction, receiver quality, temporal decoding and context-assisted correction. An evidence rail retains measured sample references while a hypothesis rail carries provisional reconstructed units and context-conditioned completions. The model maintains state across chunks, supports explicit revisions and can abstain. We define participant/session/receiver perturbation evaluation with sequence error, calibration, false activation/hour, latency and energy. The architecture remains a proposal until reproduction and physical receiver characterization are complete.

### P03
We investigate an interaction compiler that selects a sufficient communication modality and intervention time from task demand, user attention, uncertainty, privacy, latency, interruption and energy. The compiler may present, ask, defer or deliberately do nothing, while authorization remains external. We specify a deterministic baseline and matched user study against fixed visual, audio, haptic and conventional interfaces. The hypothesis concerns task outcome after interruption and correction costs, not modality-switch count.

## Experiment manifest
Every run pins hypothesis, code commit, dataset version/digest/license, participant/session/task split, hardware/firmware/channel map/sample rate/calibration, preprocessing/model config/seed, primary metrics, analysis script, environment, compute resource and artifact checksums. Preserve failures and preregister primary endpoints where appropriate.

## Statistical/evaluation rules
No window leakage across participant/session. Separate within-session, cross-session, cross-user, cross-device and cross-task. Preserve null periods and report FAR/hour. Report per-participant distributions and confidence intervals. Calibrate probabilities and report Brier/log loss/ECE/risk-coverage. Compare context-assisted to signal-only and include context shuffle controls. Report p50/p95/p99, energy/task and system-level latency.

## Publication gate
Paper is ready only with reproducible methods, strong baselines, bounded claims, code/data permissions, fresh-checkout execution, known failures and clear limitations. No paper can state unrestricted thought decoding, a new compute processor or final optical product as achieved.
