# ORANTHRA system architecture v0.20.0

## Mission

ORANTHRA is a reciprocal human–world–compute environment, not a smart-glasses-only product, BCI-only device, chatbot or conventional OS replacement. It maintains task-relevant, uncertainty-aware state across a person, the physical/digital world, active tasks, machines and compute resources, with evidence provenance and explicit authority.

The 3 December 2026 architecture reconsideration proposes the **Reciprocal Human–World–Compute Coupling Fabric (RHWCC)**. This is a falsifiable architecture hypothesis, not a proven novel invention. Compare it against context-aware computing, mixed-initiative HCI, multimodal BCI, shared autonomy/HRI, OS agents and distributed workflow systems.

RDC remains separate foundational computational R&D. ORANTHRA consumes a versioned execution backend contract and does not absorb RDC theory or claim a validated new processor.

## System-level architecture

Four cooperating planes:

1. **Transduction and actuation:** AIE audio, GIE gesture, CIE conventional input, OIS gaze/ocular sensing, SIE spatial perception, NIRA neural/neuromotor reconstruction, multi-physics somatic node, optical presentation, haptics and device/robot/environment adapters.
2. **Evidence and predictive interpretation:** acquisition quality, calibration, clock mapping, evidence provenance, task/world association, temporal prediction and IIPE cross-engine interaction interpretation.
3. **Interaction compilation, authority and execution:** Interaction Compiler selects modality, timing, information density, confirmation, fallback or defer. IRPL/EPCL maps semantic instructions to provider capabilities. CFR owns commitment, permissions, risk and execution receipts. KSOI is bounded machine-side resource/execution intelligence, not an LLM in the OS kernel.
4. **Federated environment and compute:** task/session continuity, application/device capability discovery, local/nearby/stationary/remote compute, synchronization, storage, security, telemetry and SDK services.

These planes exchange state and feedback continuously. They are not a rigid linear pipeline and not every task uses every engine.

## Six-part coupling state

Let S(t) = (B,W,T,M,U,P):
- B: body and observable interaction state;
- W: physical/digital world state;
- T: task goals, progress, constraints and dependencies;
- M: machine/device/application/model/compute/network state;
- U: uncertainty, freshness, quality, provenance and calibration;
- P: consent, user commitment, permissions, capabilities and policy.

Each is a typed collection of observations, facts, hypotheses and references, not a single opaque embedding. Authority and provenance must remain inspectable.

## Evidence-to-effect semantics

Raw sensor event → acquisition quality/calibration → modality-specific representation → immutable evidence reference → time-aligned coupling-state update → prediction/intent hypothesis with alternatives → interaction plan (observe, prepare, present, ask, defer, no-op) → commitment/capability/policy gate → provider-specific operation → execution receipt → task/world update.

A signal is not an instruction. A prediction is not permission. A model's self-report is not an execution receipt.

## Dual-rail information discipline

- Evidence rail: immutable observations, sample ranges, timestamps, sensor identity, calibration, payload digest and measured quality.
- Hypothesis rail: reconstructed tokens, latent/task states, context-conditioned completions and predictions, each linked to evidence and labelled by inference stage.

Context may improve reconstruction but must not rewrite measured evidence or silently make predicted content appear directly observed.

## Multirate time

Sensors retain their own clocks and sample rates. Use monotonic timestamps, sample indices, clock domains, offset/drift estimates, uncertainty intervals, sequence IDs, watermarks and arrival timestamps. Arrival time is not event time. Unmeasured hardware/driver delays require common-event or loopback calibration.

## Engine boundaries

| Engine | Responsibility | Forbidden conflation |
|---|---|---|
| NIRA | neural/neuromotor reconstruction | authorization or execution |
| IIPE | cross-modal prediction and interaction hypotheses | general autonomous agent or permission |
| Interaction Compiler | presentation/ask/defer/no-op selection | execution |
| CFR | commitment, capability, policy, risk and receipts | model-confidence gate |
| OIS/SIE | gaze, pupil, spatial frames, covariance and calibration | intent by gaze alone |
| Somatic Interface | sEMG, FMG/strain, MMG, ultrasound and optomyography | identical raw physics |
| OX/ODE | source, projection, wavefront, combiner, pupil, calibration and safety | optical product from scalar simulation |
| KSOI | future machine-side execution/resource coordination | OS kernel or RDC substrate |
| Federation | task continuity, device/provider discovery and compute | raw streams over control RPC |

## New product hypotheses

Interaction Mesh; Somatic Coupling Unit; Interaction Compiler/Perceptual Field; Task Capsule; Active Transduction Controller; environment-native capability nodes; Perceptual Workbench; hardware-agnostic NIRA stream service. Each must be compared to prior art and falsified experimentally before novelty is claimed.

## Evidence classes

Tag statements as ESTABLISHED, REPRODUCED, MEASURED, SIMULATED, HYPOTHESIS or UNKNOWN. Unit tests are not hardware validation; synthetic data are not participant data; vendor results remain attributed.

## v0.20 scope

v0.19 is the joined implementation baseline. v0.20 adds architecture contracts, dataset atlas, paper/agent programme and deterministic evidence/interaction references. It does not claim a custom OS kernel, processor, production neural decoder, physical optical module or real-user validation.
