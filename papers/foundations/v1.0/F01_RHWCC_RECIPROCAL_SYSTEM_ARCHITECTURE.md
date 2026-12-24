# F01 — A Reciprocal Human–World–Compute Architecture for Continuous Task Interaction

**Series:** ORANTHRA Foundational Architecture Papers  
**Version:** 1.0-draft  
**Date:** 24 December 2026  
**Status:** architectural specification and research proposal; not a measured system result and not peer-reviewed.

## Abstract

Personal computing is still largely mediated through applications, input devices and discrete sessions, while sensing, inference, displays and compute are increasingly distributed across people, wearable devices, phones, workstations, machines and network services. We specify ORANTHRA as a reciprocal human–world–compute environment that maintains task-relevant, evidence-linked state across these domains. Its central representation is a typed coupling state \(S_t=(B_t,W_t,T_t,M_t,U_t,P_t)\): body and interaction evidence, world state, task state, machine/provider state, uncertainty and provenance, and policy/authority. The architecture separates transduction, evidence interpretation, interaction compilation, authorization and external effect; it further separates immutable observations from decoded or context-conditioned hypotheses and independently verified outcomes. A multirate Sensorium fabric preserves native event clocks, calibration epochs and uncertainty, while task capsules support bounded continuity across devices. A local deterministic spatial/optical path remains independent of long-horizon intelligence and remote compute. The paper defines four cooperating logical planes, a nine-layer user-space runtime, a seven-part physical dataflow partition, principal interface contracts, failure semantics and a falsifiable evaluation programme. The proposed contribution is the complete contract composition and its measurable consequences, not the novelty of any individual modality, agent, memory store, display or accelerator. No claim of end-to-end performance, physical safety, production readiness or scientific superiority is made.

## 1. Research question and contribution boundary

### 1.1 Research question

Can a computing environment preserve an auditable representation of a user's active task and its relationship to the physical/digital world while changing interaction modality, device and compute location, without collapsing observation into inference or allowing model confidence to become action authority?

The question is deliberately broader than eyewear, BCI or an assistant. The system may be entered through a phone, desktop, workstation, visor, body-worn module, robot or external machine. The eyewear visor is a primary human-facing physical endpoint, not the entirety of ORANTHRA.

### 1.2 Candidate contributions

The architecture proposes five coupled mechanisms to test:

1. **Reciprocal typed state:** body, world, task, machine, uncertainty/provenance and policy/authority are represented as distinct, updateable state domains.
2. **Evidence-to-hypothesis separation:** observations remain attributable to their source and acquisition conditions; decoded, context-conditioned and predicted content are represented as separate inferences.
3. **Cross-device task continuity:** a Task Capsule carries task identity, goal, criteria, progress, dependencies, evidence references and last verified outcome without serializing arbitrary process memory.
4. **Least-disruptive interaction compilation:** a constrained compiler chooses whether to observe, retrieve, prepare, present, ask, defer or do nothing, and selects among available interaction channels.
5. **Non-amplifying effect authority:** models can propose hypotheses and requests, but a separate policy/authority boundary validates principal, scope, capability, consequence, confirmation, expiry and provider receipt.

The composition is a hypothesis. Each mechanism has substantial prior art. The claim must be narrowed or rejected if simpler systems achieve equivalent task outcomes with lower complexity.

### 1.3 Non-goals

This paper does not specify a new bootable operating-system kernel, a universal assistant, general thought decoding, a medical BCI, a fully autonomous physical agent, a custom silicon implementation, a finished eyewear prescription, or an RDC-derived physical computer. ORANTHRA's present OS layer is a user-space semantic/runtime layer over existing operating systems and drivers. RDC/ARC remains a separate foundational research programme and connects only through explicit, versioned backend interfaces.

## 2. Definitions and formal state model

### 2.1 Coupling state

At discrete event index \(t\), define:

\[
S_t=(B_t,W_t,T_t,M_t,U_t,P_t).
\]

The coordinates are typed collections rather than six scalar values or a single opaque embedding.

| State domain | Meaning | Typical contents | Must not be confused with |
|---|---|---|---|
| \(B\) | Body and observable interaction state | voice, gaze, eye features, gesture, touch, posture, physiology, optional neural/neuromotor evidence | private mental state or user commitment |
| \(W\) | Physical and digital world state | spatial frames, objects, scene geometry, motion, environment, known device locations | task goal or ground truth without provenance |
| \(T\) | Task and intention state | goal, constraints, success criteria, progress, dependencies, unresolved questions, commitment state | a raw sensor event or one model completion |
| \(M\) | Machine and provider state | device identity, application state, capabilities, model/provider versions, network, resources, heartbeat, locality | authorization |
| \(U\) | Uncertainty, provenance and validity | source identity, event time, clock mapping, calibration, quality, covariance, confidence calibration, expiry, evidence lineage | one universal confidence score |
| \(P\) | Policy, permission and authority | principal, consent, commitment, capabilities, target scope, risk ceiling, confirmation, revocation and execution permit | inferred intent or model confidence |

The state is only meaningful together with its validity intervals, source references and transition history. A state value without a source, event time, calibration or expiry may be unusable for a time-sensitive decision.

### 2.2 Observation, evidence and hypothesis

A raw observation \(o_i\) is a device-produced measurement or payload reference. It is not automatically an accepted evidence item. After source, schema, temporal, calibration and quality checks, the runtime may register an evidence record:

\[
e_i=(id_i,src_i,mod_i,\tau_i,\mathcal{C}_i,q_i,\kappa_i,\rho_i),
\]

where \(id_i\) is a unique identity; \(src_i\) is the source device/sensor; \(mod_i\) is the modality; \(\tau_i\) is native event time and its mapped interval; \(\mathcal{C}_i\) is the acquisition/configuration context; \(q_i\) is quality; \(\kappa_i\) is calibration/clock provenance; and \(\rho_i\) is a protected payload reference or digest.

A hypothesis is a separate object:

\[
h_j=(id_j,\phi_j,\mathcal{E}_j,p_j,\mathcal{A}_j,\ell_j,v_j),
\]

where \(\phi_j\) is a proposed proposition or reconstruction; \(\mathcal{E}_j\) is the set of evidence references; \(p_j\) is calibrated confidence or an uncertainty description; \(\mathcal{A}_j\) is a set of alternatives; \(\ell_j\) is the inference stage; and \(v_j\) is validity/expiry.

The inference stage must distinguish at least:

- **Direct decode/transcription:** output constrained by the signal-processing or recognition path and its declared task.
- **Context-conditioned reconstruction:** a provisional completion informed by task or world context.
- **Prediction:** an estimate of a future state or continuation.

A context-conditioned token must not be relabeled as directly observed. A future prediction must not overwrite a sensor measurement. User correction is a new event and a new state transition, not permission to rewrite an earlier immutable record.

### 2.3 Task Capsule

A Task Capsule \(\mathcal{T}_k\) is a portable task-level record, not an opaque snapshot of a running process. It contains:

- task identifier, owner/principal and version;
- goal, scope, success criteria and constraints;
- current progress, dependencies and unresolved issues;
- evidence and hypothesis references with validity;
- selected application/device/provider references;
- capabilities required and current policy ceiling;
- user corrections, explicit commitment and confirmation receipts;
- action requests, provider receipts and independently observed outcome references;
- last verified checkpoint, expiry and recovery policy.

A capsule may be serialized and resumed on another device if its identity, versions, evidence references and authority scope remain valid. Restoring the capsule does not restore permission to repeat an external action.

## 3. Architectural decomposition

Four logical planes cooperate. They are not a strict pipeline; data and feedback can move asynchronously, but each interface has a typed contract.

### Plane A — Transduction and actuation

This plane connects microphones, cameras, IMUs, eye-facing sensors, physiological/neural frontends, gesture/touch inputs, displays, haptics, devices, robots and environmental interfaces. It handles acquisition and physical effects. Adapters preserve modality-specific units and calibration and may not infer global user intent or grant authority.

### Plane B — Evidence and predictive interpretation

This plane qualifies acquired samples, maps clocks, carries provenance, associates observations with task/world context and produces task-scoped hypotheses. NIRA specializes in neural/neuromotor reconstruction; AIE covers audio; GIE/CIE cover gesture and conventional inputs; OIS/SIE cover ocular and spatial observations; IIPE proposes cross-engine interpretations. These services are replaceable and must expose uncertainty, alternatives, expiry and abstention.

### Plane C — Interaction compilation, authority and execution

The Interaction Compiler converts a task request and available context into a bounded InteractionPlan: observe, retrieve, prepare, present, ask, defer, or no-op. Semantic instruction projection maps a selected operation to a provider capability. CFR/CommandAuthority evaluates principal, explicit commitment, scope, consequence, risk, required confirmation, provider identity and expiry. Only then can a provider receive a bounded permit and operation request. A receipt is not an independently verified physical result.

### Plane D — Federated environment and compute

This plane discovers devices and providers, maintains task/session continuity, routes work to local, nearby, stationary or remote resources, synchronizes records and exposes SDKs. The control plane carries compact typed references and permits; high-volume sensor payloads use dedicated data paths. A local-only request has no implicit cloud fallback.

## 4. Cross-cutting architecture views

Three different decompositions are used for three distinct engineering purposes. They must not be conflated.

### 4.1 Nine runtime layers L0–L8

| Layer | Responsibility | Main invariant |
|---|---|---|
| L0 Platform/transducers | OS drivers, acquisition, hardware trigger, sensors, display and actuator APIs | Drivers do not contain learned intent or application-level permission |
| L1 Sensorium adapters | Typed source events and raw payload references | Preserve source identity, native clock, calibration and privacy |
| L2 Event-time/provenance fabric | Bounded ingress, deduplication, sequencing, freshness, expiry and clock uncertainty | No silent timestamp substitution or silent overload loss |
| L3 World/task/context state | Spatial frames, task state, evidence association and validity | Inferred state remains labeled and expiring |
| L4 Multimodal interpretation | Modality-specific and cross-modal hypotheses | Must support conflict, alternatives, NONE and ABSTAIN |
| L5 Interaction Compiler | Candidate interaction/presentation plans | A plan is not a command permit |
| L6 Authority/confirmation | Principal, capability, scope, risk, confirmation and revocation | Deny by default; no model can self-authorize |
| L7 Provider broker/permits | Provider discovery, schema/capability checks, locality and bounded permit | Receiver rechecks permit at effect time |
| L8 Audit/recovery/learning | Journal, outbox, receipt correlation, reconciliation and reviewed updates | Missing or ambiguous external results remain UNKNOWN |

### 4.2 HAA-0.3 physical/dataflow partitions P0–P6

The current HAA-0.3 architecture diagram partitions acquisition; sensor/time/calibration integrity; deterministic spatial/output; multimodal evidence; ecosystem intelligence; policy/effect control; and connectivity/federation. These partitions describe hardware and dataflow responsibilities. They do not replace the L0–L8 software runtime map.

### 4.3 Hardware deployment domains A–D

- **Node A:** eyewear visor, optical engines, cameras/IMU, local pose/display timing and independent source-disable.
- **Node B:** body-worn acquisition and haptic modules, including modality-specific AFE/ADC and sample clocks.
- **Node C:** compute reservoir, workstation, phone-class or docked host for NIRA/IIPE/KEI/WSM, memory and orchestration.
- **Node D:** external devices, PCs, displays, robots, machines and permissioned services.

These are deployment domains, not a requirement for four separate products. Workload placement can change only through measured contracts.

## 5. Evidence-to-effect semantics

The canonical logical transition is:

1. Acquire a modality-specific sample or event.
2. Preserve native source time, sequence, calibration and protected payload reference.
3. Qualify schema, freshness, clock mapping, calibration, sample continuity and signal quality.
4. Register accepted evidence or an explicit rejection/degradation outcome.
5. Update relevant B/W/T/M/U/P fields without overwriting source evidence.
6. Produce a task-scoped hypothesis with alternatives, evidence references, model version and expiry.
7. Update or query a Task Capsule; request clarification where ambiguity affects the task.
8. Compile a least-disruptive interaction plan.
9. Resolve a provider capability and evaluate the request against policy.
10. Obtain a request-bound user confirmation when required; issue a short-lived scoped permit.
11. Send the provider operation; retain request, nonce/idempotency key and delivery status.
12. Reconcile receipt and independently observed outcome; update the task only to the level supported by evidence.

This transition is not a universal synchronous chain. Display stabilization, sensing, task memory, inference and provider operations run at different rates and on different nodes. The shared requirement is that their interfaces preserve identity, time, validity and authority semantics.

## 6. Temporal and uncertainty model

Each acquisition source retains its own clock domain, tick rate, epoch, sample/frame index, exposure or integration semantics, capture timestamp, arrival timestamp, calibration identifier and mapping uncertainty. Arrival time is transport evidence, not a substitute for capture time.

A locally useful clock map may be represented as:

\[
t_h = a_k t_k+b_k+\epsilon_k,
\]

where \(t_k\) is source-native time, \(t_h\) is host-monotonic time, \(a_k\) is a drift/scale estimate, \(b_k\) is an offset estimate and \(\epsilon_k\) is residual mapping uncertainty. The model, validity interval, epoch and residual distribution are stored with the mapping. Reset, drift excursion or calibration invalidation starts a new epoch; records from incompatible epochs cannot be silently fused.

For a transform \(y=f(x)\), first-order uncertainty propagation is:

\[
\Sigma_y \approx J_f\Sigma_xJ_f^\top,
\]

with \(J_f\) the Jacobian at the declared operating point. The approximation and neglected higher-order terms must be stated. A single scalar confidence cannot substitute for sensor noise, state covariance, calibration validity, model calibration, user commitment and authority.

## 7. Locality, timing and graceful degradation

The deterministic camera/IMU-to-pose-to-compositor-to-scanout path is local to Node A. It must not wait for a remote model or the compute reservoir. Long-horizon reasoning and heavy model inference may be placed on Node C or D where privacy, deadline, power, network and thermal conditions permit.

The architecture degrades explicitly:

| Failure or uncertainty | Required response |
|---|---|
| Missing/expired clock mapping | Reject time-sensitive fusion or enter a declared degraded mode |
| Stale pose or mismatched frame/epoch | Refuse world-locked presentation; select only an explicitly permitted fallback or no-op |
| Poor sensor contact, saturation or artifact | Mark evidence invalid/degraded; abstain instead of fabricating confidence |
| Conflicting hypotheses | Preserve alternatives; ask, defer or no-op if consequence is material |
| Model/service unavailable | Retain local deterministic functions; defer or move to a qualified provider |
| Network loss | Keep local-only operations local; do not infer cloud availability |
| Provider timeout after possible side effect | Mark UNKNOWN and reconcile before retry |
| Task capsule version conflict | Use explicit optimistic concurrency/rebase or ask; do not overwrite another writer |
| Queue overflow/backpressure | Apply source-declared degradation or producer backpressure; do not overwrite consumer-owned buffers |
| Authority revoked or expired | Reject before effect; revoke or invalidate outstanding permits where supported |

Independent hardware reset, watchdog and optical source-disable mechanisms remain outside learned-model scheduling and general application queues.

## 8. Security, privacy and trust boundaries

A model output is untrusted input to policy. Provider location, network proximity or local ownership does not create implicit trust. The runtime must authenticate principals and provider identities, evaluate capabilities and target scope, bind a permit to a single operation and expiry, and require the receiver to verify the permit at effect time. Trust bootstrap, key rotation, revocation distribution, attestation and secure IPC are implementation requirements; an injected verifier interface is not a cryptographic implementation.

Raw biosignals, biometric measurements, audio/video and sensitive environmental observations should be retained only under explicit source and task policies. General-purpose logs should carry protected references and content digests rather than raw sensitive payloads. A digest supports integrity comparison; it does not establish that a source or claim is truthful. User-approved semantic memory remains distinct from calibration parameters, task checkpoints and immutable event records.

## 9. Research hypotheses and falsifiers

| Hypothesis | Proposed comparison | Primary falsifier |
|---|---|---|
| H1 Evidence/hypothesis separation reduces unsupported semantic completion | Evidence-linked reconstruction versus a single merged transcript/state | No reduction in unsupported insertion or correction cost at matched task performance |
| H2 Task Capsules improve cross-device task recovery | Capsule handoff versus app/session identifier or prompt-only handoff | No improvement in recovery correctness, latency or lost-work rate |
| H3 Adaptive interaction reduces task friction | Interaction Compiler versus fixed and user-selected modalities | Increased error, interruption or workload without task-level benefit |
| H4 Explicit authority prevents unauthorized effects | Request-bound permit/confirmation path versus confidence-only gating | Any unauthorized effect under in-scope adversarial tests |
| H5 Local deterministic path preserves spatial presentation under intelligence/network faults | Local pose/late-latch versus a remote-dependent pipeline | No measurable availability or validity advantage under equivalent conditions |

Evaluation must report task success, completion time, corrections, false activation, attention switches, abstention coverage, calibration, p50/p95/p99 latency, energy per task, data transferred, privacy scope, provider recovery and outcome verification. Use held-out participants, devices, sessions and environments where applicable. Pre-register primary outcomes and stopping rules; retain negative results.

## 10. Prior art and novelty boundary

Context-aware and ubiquitous computing, mixed-initiative interaction, multimodal wearable systems, shared autonomy, distributed workflow engines, capability-based security and agent operating systems are relevant prior art. GazePointAR demonstrates wearable voice queries grounded by gaze, gesture and conversation history; it is direct evidence that cross-modal reference grounding is not new by itself. Always-On Personal Intelligence explicitly studies continuing Sensing–Memory–Action loops and outcome-to-memory feedback. TypeGo studies an OS runtime and typed resource arbitration for embodied agents. ORANTHRA therefore does not claim novelty for always-on assistance, multimodal fusion, a task memory, a kernel, or cross-device orchestration in isolation.

The contribution candidate is the joint semantics of typed reciprocal state, evidence lineage, multirate event validity, task continuity, interaction compilation and a non-amplifying effect-authority boundary across human, world and machine endpoints. This is a research claim to test, not a conclusion.

## 11. Implementation maturity and limitations

The recovered repository contains architecture documents, schemas, deterministic software references, model scripts, notebooks and test assets distributed across open branches and PRs. The current records do not establish a complete deployed runtime, physical eyewear system, production trust service, trained NIRA/IIPE/KEI model, custom processor, direct P0 optical measurement or completed user study. Some local unit/schema tests are recorded in branch handoffs; the latest hosted GitHub Actions incident showed runner startup failure before test steps. Do not relabel that as a code-test pass.

## 12. Conclusion

ORANTHRA is specified here as a set of typed, interacting state and service contracts across people, world state, tasks, devices and compute resources. The defining engineering constraint is not merely multimodal input; it is preservation of evidence, validity, authority and task continuity through asynchronous transitions. The architecture is valuable only if matched tests show that this additional structure improves outcomes over simpler alternatives.

## References and source anchors

1. Lee, J. et al. “GazePointAR: A Context-Aware Multimodal Voice Assistant for Pronoun Disambiguation in Wearable Augmented Reality.” CHI 2024. DOI: https://doi.org/10.1145/3613904.3642230.
2. Liu, S. et al. “Always-On Personal Intelligence: A Roadmap Towards Continuing, Self-Evolving Loops.” Preprint, posted 9 November 2026; not peer-reviewed at the inspected version. https://www.preprints.org/manuscript/202611.0793.
3. Chen, G., Schott, A. and Zhong, L. “TypeGo: An OS Runtime for Embodied Agents.” arXiv:2607.05482, 2026. https://arxiv.org/abs/2607.05482.
4. Rose, S. et al. NIST SP 800-207, Zero Trust Architecture, 2020. https://doi.org/10.6028/NIST.SP.800-207.
5. Khronos Group, OpenXR Specification 1.1.65, 16 October 2026. https://github.com/KhronosGroup/OpenXR-Registry/releases.
6. ISO 9241-210:2019, Human-centred design for interactive systems; confirmed current in 2025. https://committee.iso.org/standard/9241-210?browse=tc.
7. ORANTHRA, docs/45_ORANTHRA_SYSTEM_ARCHITECTURE_v0.20.md; hardware/HAA-0.2/docs/architecture/HAA-0.2-master-architecture.md; hardware/HAA-0.3/diagrams/HAA03_SYSTEM_ARCHITECTURE.mmd; hardware/HAA-0.3/diagrams/IPP03_LOCAL_FASTPATH_AND_INTELLIGENCE_PATH.mmd.
8. ORANTHRA, ORANTHRA System Integration & Research Register — 22 December 2026; ORANTHRA OS Layer and SDK Architecture — 23 December 2026; ORANTHRA Eyewear Visor / Optical Platform v0.2 — 24 December 2026.
