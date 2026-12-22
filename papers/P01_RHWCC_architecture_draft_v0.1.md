# A Reciprocal Human–World–Compute Architecture for Continuous Task Interaction

**Status:** research manuscript draft; architecture hypothesis and methods proposal, not an empirical result.  
**Version:** 0.1 — 22 December 2026.

## Abstract

Personal computing remains organized primarily around fixed applications, input devices and display surfaces, even as sensors, models and compute become distributed across the body, environment and remote infrastructure. We propose the Reciprocal Human–World–Compute Coupling Fabric (RHWCC), a system architecture in which task-relevant state is maintained across six typed components: body, world, task, machine, uncertainty/provenance and policy/authority. RHWCC distinguishes immutable observational evidence from decoded and context-conditioned hypotheses, and separates interpretation from interaction selection and action authorization. A multirate runtime combines source-specific transducers with a common semantic layer, then compiles task requirements into a bounded choice among presentation, confirmation, observation, deferral and deliberate no-op. We specify event-time, provenance, capability and task-continuity contracts, and formulate an experimental programme against conventional application-centered, fixed-modality and context-aware baselines. The central hypothesis is that reciprocal state and adaptive interaction improve task completion, recovery and modality substitution without increasing false activation, attention interruption, energy or privacy exposure. This manuscript defines architecture and protocol; it does not claim the system-level advantage has been demonstrated.

## 1. Introduction

Voice assistants, spatial computing, eye tracking, neuromotor sensing, wearable displays, environmental perception and edge compute are increasingly available. Yet these capabilities remain siloed: applications own task state, devices own sensors, operating systems own local process resources, and people bridge the gaps through explicit app and input transitions.

The problem is therefore not one modality. A continuous interaction may begin with a physical observation, be disambiguated with gaze or speech, use a somatic input for control, require a workstation for dense information and resume on another device. A useful system must preserve task and authority across those transitions while representing uncertainty and the actual evidence behind an inference.

We ask: can a computing environment maintain auditable task-relevant state across people, physical/digital environments and heterogeneous machines, then select a sufficient interaction channel and execution path with lower task friction than fixed-modality or application-centered systems?

## 2. System model

Let the coupling state be S(t)=(B,W,T,M,U,P), where B is observable body/interaction state; W is physical/digital world state; T is active task, goal, progress, dependencies and constraints; M is machine/device/application/compute/network state; U is uncertainty, provenance, freshness and calibration; P is consent, user commitment, permissions, capabilities and policy.

These are typed collections, not single scalars or an opaque embedding. Each observation, fact, hypothesis and policy decision remains distinguishable.

Evidence is immutable and may be described as e_i=(id, source, modality, event_time, timestamp_uncertainty, quality, calibration, clock_domain, payload_ref/digest). An inference is separate: h_j=(id, proposition/reconstruction, probability, alternatives, evidence_refs, creation_time, validity, model_version, inference_stage).

The inference stage distinguishes direct decode, context-conditioned completion and prediction. A neural token directly reconstructed from signal is not equivalent to a word inserted by a language prior, and neither is equivalent to a predicted continuation.

The response set is observe, retrieve, prepare, present, ask, execute, delegate, defer and no-op. No-op is correct when evidence is ambiguous, stale, low-value or not worth interrupting the user.

## 3. Architecture

Four cooperating planes:
1. Transduction/actuation: audio, gesture, conventional, gaze/ocular, spatial, neural, multi-physics somatic, optical presentation, haptic and device/robot adapters.
2. Evidence/predictive interpretation: acquisition quality, provenance, clock mapping, context, temporal prediction. NIRA is specialist neural/neuromotor reconstruction; IIPE is cross-engine interaction interpretation.
3. Interaction compilation/authority/execution: Interaction Compiler selects modality and timing; instruction projection maps to provider capabilities; CFR evaluates commitment, permission, consequence and execution receipt.
4. Federated environment/compute: Task Capsules, device/application registry, local/nearby/stationary/remote compute, synchronization, security and SDK.

Time is multirate. Sensors keep their own sample rate, clock domain, sample index and uncertainty. Data, control, event-time and trust planes are distinct.

A Task Capsule holds task goal, criteria, progress, dependencies, evidence references, capabilities, permissions and last verified result. It does not serialize arbitrary process memory.

## 4. Interaction compilation

A request includes information demand, deadline, consequence, attention state and hard privacy/interruption limits. Each channel provides availability, reliability, capacity, latency, energy, interruption, privacy and confirmation ability. The compiler applies hard constraints before ranking feasible channels. For high-consequence tasks, output is ask-confirmation or defer; it never outputs execute.

## 5. Hypotheses and falsifiers

H1: evidence/hypothesis separation reduces unsupported semantic completion and makes correction more reliable.  
H2: reciprocal state improves task handoff/recovery over passing an app identifier or prompt.  
H3: adaptive channel selection improves task outcome or reduces interruption against fixed visual/audio/conventional modes.  
H4: active transduction reduces energy/data exposure at matched task performance.  
H5: authority boundary prevents high-confidence but unauthorized inferences from becoming external actions.

These are hypotheses. Potential novelty is the composition of typed shared state, evidence lineage, multirate interaction compilation and explicit authority; no single component is claimed as individually new.

## 6. Related work

Compare against ubiquitous/context-aware computing; mixed-initiative and interruption-aware HCI; multimodal BCI and shared autonomy; wearable/egocentric AI; HRI; distributed workflow/task systems; capability-based security; OS assistant frameworks. Meta Wearables Device Access Toolkit and Android XR Interaction Framework already provide several input modalities and device APIs. ORANTHRA's question is not whether such modalities exist, but whether task continuity, evidence provenance, authority and adaptive cross-environment interaction can form one measurable substrate.

## 7. Evaluation

Use matched tasks: capture/resume a multi-step work task across phone/workstation; select a physical object in clutter; issue a technical command using speech plus gaze/somatic confirmation; resume a simulation with preserved state; control an instrumented machine through bounded capabilities.

Baselines: conventional app/device interaction; voice-first assistant; visual/gaze; fixed multimodal fusion without Task Capsule; context event bus without evidence/hypothesis rail; ORANTHRA full reference.

Primary outcomes: task success, completion time, correction count, interruption/attention switches, handoff recovery and error severity. Secondary: false activation/hour, calibration, abstention coverage, latency p50/p95/p99, energy/task, bytes transferred, privacy scope, provider recovery and workload. Report per-participant results and intervals.

The hypothesis is weakened if a simpler context store/event bus performs equally well; adaptive selection increases interruptions; multi-sensor state raises calibration burden without benefit; or Task Capsules cannot recover after provider failure.

## 8. Status and limitations

The v0.20 code contribution is a deterministic in-memory reference for evidence, hypotheses, snapshots, interaction planning and Task Capsule validation. It is not a distributed RHWCC runtime, persistent journal, user study or trained multimodal model. No new kernel, processor, optical prototype or user benefit is claimed.
