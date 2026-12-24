# F05 — Persistent Intent and Kernelized Ecosystem Intelligence for Cross-Device Task Continuity

**Series:** ORANTHRA Foundational Architecture Papers  
**Version:** 1.0-draft  
**Date:** 24 December 2026  
**Status:** research architecture proposal; current executable reference is not a production runtime and has no measured system-level advantage.

## Abstract

A system that spans wearable sensors, voice, gaze, applications, devices, robots and remote compute must preserve more than a transcript or a sequence of tool calls. It must preserve what the user is trying to accomplish, how that intent was expressed and corrected, which evidence supports it, which task state is active, which capabilities may be invoked, and whether the resulting operation was independently verified. This paper specifies Kernelized Ecosystem Intelligence (KEI) as an ORANTHRA research stream for persistent intent and typed computation across a heterogeneous environment. KEI represents work as a graph of typed kernels with explicit input/output contracts, state ownership, temporal validity, resource and locality requirements, privacy classes and effect ceilings. The graph may interpret evidence, update proposed state, plan or request a bounded operation; it cannot grant itself permission or execute provider side effects. An intent ledger preserves principal, task, evidence, hypothesis, correction, commitment, authorization, provider receipt and observed outcome as linked versions. Task Capsules remain the portable unit of task-level continuity. Memory is separated by function and authority rather than collapsed into one vector store. The paper compares KEI against prior art in always-on personal intelligence, agent operating systems, embodied-agent kernels and context-aware multimodal interfaces. The proposed distinction is the coupled contract semantics of persistent user intent, evidence-accountable kernel composition, modality/device continuity and independently verified outcome memory. That distinction is not established as novel or superior; it must survive matched experiments and stronger prior-art review.

## 1. Research objective and boundary

### 1.1 Objective

KEI investigates whether a typed, persistent kernel graph can preserve user intent and task semantics while work moves among modalities, devices, applications, compute locations and external capabilities.

The system must retain:
- the current user/task principal and scope;
- what was directly observed or decoded;
- what was context-conditioned or predicted;
- how the user corrected or committed the intent;
- the current Task Capsule and its success criteria;
- the kernel graph and implementation versions used;
- the capability and authority boundary for each operation;
- the provider receipt and independently verified outcome;
- any unresolved uncertainty, failure or UNKNOWN side effect.

### 1.2 Boundary and exclusions

KEI is not:
- a bootable operating-system kernel;
- an LLM or agent identity;
- a replacement for Sensorium, NIRA, IIPE, Task Capsule, Interaction Compiler, CFR, KSOI or Federation;
- a generic model/tool orchestration wrapper;
- a permission-bearing process;
- a physical substrate or RDC-derived machine architecture.

KEI is a system-level semantic and composition layer built over these services. It must reuse their contracts rather than duplicate them. RDC/ARC remains separate; an RDC backend can be exposed as a versioned provider with explicit state and effect contracts, but KEI does not absorb RDC theory.

## 2. Why persistence must be typed

A natural-language summary is lossy. It may conceal whether a user goal was explicit, inferred from context, corrected, superseded or actually committed. A tool-call history may show what the system attempted but not whether the external state changed. A model state or embedding may help retrieval but cannot serve as the sole authority for permission, provenance or task completion.

KEI separates:
1. **Intent:** a versioned, principal-scoped representation of the user's objective.
2. **Task:** the success criteria, dependencies, progress, constraints and checkpoint state.
3. **Evidence:** immutable source observations and accepted measurement references.
4. **Hypotheses:** decoded, inferred or predicted propositions linked to evidence.
5. **Commitment:** the user's explicit adoption of a task/intent version.
6. **Authority:** operation-specific permission and confirmation.
7. **Execution:** provider operation and delivery status.
8. **Outcome:** receipt and independent evidence that the intended external state occurred.

A later correction creates a new version and references the previous version. It does not silently rewrite historical evidence or action records.

## 3. Typed kernel model

A kernel is a bounded computation unit with a declared contract. A candidate model is:

\[
K_i=(I_i,O_i,\Sigma_i,\mathcal{E}_i,\mathcal{P}_i,\mathcal{R}_i,\mathcal{T}_i,V_i),
\]

where:
- \(I_i\): typed input ports and preconditions;
- \(O_i\): typed outputs and postconditions;
- \(\Sigma_i\): state read/write contract and ownership;
- \(\mathcal{E}_i\): maximum effect class the kernel may request;
- \(\mathcal{P}_i\): privacy and data-class ceiling;
- \(\mathcal{R}_i\): compute, memory, network and energy requirements;
- \(\mathcal{T}_i\): temporal/freshness contract;
- \(V_i\): kernel, schema and implementation version.

The kernel graph \(G=(V,E)\) composes kernels via typed edges. An edge must specify compatible type, units, clock/frame domain, provenance and lifetime. Where units, coordinate frames, clock epochs, schema versions or privacy classes differ, a named adapter is required. An implicit cast must not repair a semantic mismatch.

### 3.1 Composition rules

- A graph must be acyclic for the finite-execution DAG reference; feedback is represented as an explicit task/event transition or a separately declared recurrent service.
- Topological ordering must respect data and state dependencies.
- Multiple writers to shared mutable state require ordering, optimistic concurrency control or append-only semantics.
- Graph composition cannot increase the privacy or effect authority of any child kernel.
- A high-confidence output cannot promote an effect class.
- An untrusted or stale upstream input cannot be made trusted by composing it with a trusted model.
- Missing providers remain missing; a planner may not hallucinate an available capability.
- Resource admission must account for locality, data transfer, thermal state and deadline.
- Kernel outputs that propose external effects remain requests for CFR/CommandAuthority review.

### 3.2 Effect ceiling

A kernel contract may declare a maximum proposed effect class, but it cannot declare itself authorized. A useful separation is:

- **Read/observe:** inspect allowed data or device status.
- **Prepare:** create a draft or reversible plan without external commitment.
- **Request:** propose a scoped operation for policy evaluation.
- **Execute:** not a kernel privilege; execution occurs through a provider after a separate permit.
- **Verify:** gather independent evidence of outcome, without rewriting the original request.

The exact effect taxonomy is policy-configured and should be compatible with the CFR/CommandAuthority model. The kernel graph can reduce its requested effect or abstain; it cannot raise the authority granted by the principal/policy layer.

## 4. Persistent intent ledger

An intent record is not a single final prompt or summary. A versioned record contains:

- intent ID, version, parent/superseded version;
- principal and user scope;
- source evidence IDs and modality/device IDs;
- direct transcription or decoded signal references where permitted;
- hypothesis IDs, alternatives and inference stages;
- confidence calibration, uncertainty, quality and expiry;
- goal, success criteria, constraints and unresolved issues;
- linked Task Capsule IDs and kernel graph/version;
- user corrections and explicit commitment receipts;
- policy/authorization request and receipt IDs;
- provider request, idempotency key, receipt and outcome references;
- current status and reason for each transition.

The ledger should use append-only events for material transitions and optimistic concurrency control for competing updates. A write based on a stale version must fail, rebase through an explicit merge policy or request review; it must not overwrite a newer correction. The current KEI reference implements an in-memory optimistic-CAS intent ledger, so durable journaling and crash recovery are still open engineering work.

### 4.1 Intent lifecycle

A candidate lifecycle is:

1. CANDIDATE — inferred or expressed but not committed.
2. NEEDS_CLARIFICATION — unresolved reference, scope or conflict.
3. COMMITTED — user has adopted this intent version.
4. PLANNED — one or more kernel plans are prepared.
5. AWAITING_AUTHORITY — an operation needs permission/confirmation.
6. PERMITTED — a request-specific permit exists.
7. DISPATCHED — the provider received the request.
8. VERIFYING — receipt and independent outcome are being reconciled.
9. COMPLETED / FAILED / CANCELLED / EXPIRED / UNKNOWN.

Intent commitment is not the same as permission for every operation that a plan may contain. A user may commit to “prepare a report” without authorizing an email, purchase, file deletion or external submission that the plan might later propose.

### 4.2 UNKNOWN and reconciliation

When a request is sent and the provider may have acted but the receipt is missing, the state is UNKNOWN, not FAILED. The runtime queries provider state or an independent observer, checks the idempotency key and reconciles before retry. A provider receipt describes provider-side acknowledgment; it does not prove that the physical machine, application or world state changed as intended.

## 5. Memory architecture

Memory classes must be separated by semantics, retention and authority:

| Memory class | Contents | Authority and retention |
|---|---|---|
| Sensor buffer | Raw samples, frames and audio windows | Short-lived, local by default, modality-policy controlled |
| Interaction working set | Current interaction, unresolved references and active hypotheses | Short-lived; expires unless promoted |
| Task memory | Task Capsule, dependencies, checkpoints, evidence references and last verified result | Portable under user/task policy |
| Intent/commitment ledger | Intent versions, corrections, commitment and authority links | Durable and auditable with access controls |
| Episodic outcome memory | Attempt, provider, request/receipt and observed external result | Append-only provenance; correction creates a new event |
| User-approved semantic memory | Stable preferences, device and environment facts | Explicit scope, review, expiry and user control |
| Model/calibration state | Decoder calibration, personalized parameters, model version and drift | Separate from semantic memory; reversible and evaluation-gated |

A vector database may support retrieval but does not replace source records, timestamps, evidence lineage, access controls or version semantics.

### 5.1 Bidirectional learning and sensing

Context may guide active sensing: the system can choose to gather another modality or query a device when expected information gain justifies the latency, energy, privacy and interruption cost. The estimate is a policy heuristic until calibrated against measured information gain.

Outcomes may inform future memory and policy, but only after source and outcome provenance are verified. A failed or ambiguous provider operation must not be stored as a successful preference or durable fact.

## 6. Integration with ORANTHRA

| Component | KEI relationship | Boundary |
|---|---|---|
| Sensorium | Consumes qualified event/evidence references | Does not duplicate raw acquisition or time mapping |
| NIRA | Consumes neural/neuromotor hypotheses with stage and quality | Does not treat output as thought truth or authority |
| IIPE | Consumes fused interaction hypotheses and alternatives | Does not persist task commitment alone |
| Task Capsule | Links intent to task goal/progress/checkpoints | Does not serialize arbitrary process memory |
| Interaction Compiler | Receives task and context for modality/presentation planning | Does not execute provider effects |
| CFR/CommandAuthority | Evaluates each operation and mints scoped permits | Cannot be bypassed by kernel composition |
| KSOI/IPP | Supplies resource, execution and locality information | Resource placement is not user permission |
| Federation/provider broker | Resolves capability and provider | Receivers revalidate permits and return receipts |
| Outcome observer | Supplies independent status evidence | Does not rewrite original request or source data |
| RDC backend | Optional versioned provider contract | No transfer of RDC theory or authority by implication |

## 7. Prior art and novelty boundary

The relevant prior art is close and materially narrows any novelty claim.

- **Always-On Personal Intelligence** (Liu et al., preprint posted 9 November 2026) explicitly organizes continuous personal intelligence into Sensing, Memory and Action with bidirectional channels, including memory-guided sensing and action outcomes returning to memory. KEI cannot claim novelty for a continuing loop, persistent context or action-to-memory feedback alone.
- **TypeGo: An OS Runtime for Embodied Agents** (Chen, Schott and Zhong, 2026) describes an OS-style runtime, typed physical subsystem arbitration, task processes, preemption and asynchronous planning for an embodied robot. KEI cannot claim novelty for the word “kernel,” a resource-arbitrating skill runtime or concurrent task handling by themselves.
- **AIOS: LLM Agent Operating System** (Mei et al., 2025) addresses agent scheduling, context, memory, storage, tools and SDK services. Agent OS abstractions alone are not novel.
- **GazePointAR** (Lee et al., CHI 2024) combines gaze, pointing and conversation history to ground wearable voice queries. Multimodal spatial reference resolution alone is not novel.
- Cross-device personal assistants, task graphs, agent orchestration frameworks and capability APIs are additional product/system prior art.

A candidate distinction to investigate is the full semantic coupling of (i) versioned user intent and correction; (ii) evidence-accountable kernel composition; (iii) modality/device-independent Task Capsule continuity; (iv) optical-HCI validity; (v) per-operation authority; and (vi) independently verified outcome memory. The contribution is not established by a diagram or integration stack. Each part must beat a simpler system on matched tasks and pass a prior-art review.

## 8. Falsifiable hypotheses and evaluation

| Hypothesis | Baseline | Measures | Failure condition |
|---|---|---|---|
| H1 Intent continuity | Prompt/app-ID handoff | lost scope, correction loss, time to resume, task success | No improvement over simpler state transfer |
| H2 Evidence-accountable outcomes | Tool-call transcript or summary memory | fraction of outcomes with complete source→hypothesis→permit→receipt→observation trace | Missing lineage or unsupported success assertions |
| H3 Kernel substitutability | Monolithic workflow | contract-preserving replacement success, regression and integration cost | Replacement changes task/effect semantics or offers no benefit |
| H4 Composition non-amplification | Flat tool/agent orchestration | policy bypass under adversarial graph changes | Any composed node increases privacy/effect authority |
| H5 Cross-modal repair | Fixed modality/assistant | task recovery, abstention, correction burden, false activation | More continuity but higher error or interruption |
| H6 Memory-guided sensing | Fixed sensor schedule | information gain, energy, privacy and task latency | No measurable value after costs |

Use identical tasks and providers across baselines; hold out users, devices, environments and sessions where relevant. Include adversarial cases: stale task version, spoofed evidence, conflicting intent, model/provider replacement, provider timeout after side effect, permission revocation and task transfer across principals.

## 9. Current executable reference and gaps

The KEI branch contains a typed kernel contract and graph validator, an in-memory intent ledger with optimistic CAS, modality/device handoff, correction/versioning, commitment and authorization receipt references, provider request/result, UNKNOWN and reconciliation status, and independently observed verification references. Its recorded local authoring handoff reports 37 focused unit/schema tests passing and source/grammar checks. That is branch-local test evidence, not hosted CI or a production system result.

The current reference remains in-memory and is not fully wired to durable journal/outbox, Task Capsule, CFR, KSOI, Federation or Sensorium. It is not a trained model, production runtime, formal proof or measured user benefit. Hosted CI was not run in the reviewed compute-limited state.

## 10. Limitations and research decisions

The graph/ledger architecture risks creating more state and validation overhead than it removes. A simple task store, durable workflow engine or established agent framework may prove sufficient. Persisting too much sensor and context state creates privacy and security risk. Optimistic concurrency may not handle all distributed conflict patterns. Independent outcome verification may be unavailable for some external providers. The system needs clear rules for retention, correction, deletion, portability, multi-user separation and delegation.

KEI should remain a distinct research stream until its benefit is demonstrated. It must not be merged into the OS kernel, CFR or RDC architecture merely to simplify diagrams.

## References and source anchors

1. Liu, S. et al. “Always-On Personal Intelligence: A Roadmap Towards Continuing, Self-Evolving Loops.” Preprint, posted 9 November 2026; not peer-reviewed at the inspected version. https://www.preprints.org/manuscript/202611.0793.
2. Chen, G., Schott, A. and Zhong, L. “TypeGo: An OS Runtime for Embodied Agents.” arXiv:2607.05482, 2026. https://arxiv.org/abs/2607.05482.
3. Mei, K. et al. “AIOS: LLM Agent Operating System.” Conference on Language Modeling (COLM 2025), DOI: https://doi.org/10.52202/087201-0412. https://arxiv.org/abs/2403.16971.
4. Lee, J. et al. “GazePointAR: A Context-Aware Multimodal Voice Assistant for Pronoun Disambiguation in Wearable Augmented Reality.” CHI 2024. DOI: https://doi.org/10.1145/3613904.3642230.
5. ORANTHRA, docs/62_KERNELIZED_ECOSYSTEM_INTELLIGENCE_ARCHITECTURE_v0.1.md; docs/63_INTELLIGENCE_KERNEL_CONTRACT_AND_COMPOSITION_v0.1.md; docs/64_PERSISTENT_INTENT_MEMORY_AND_TASK_CONTINUITY_v0.1.md; docs/66_KEI_PRIOR_ART_NOVELTY_AND_TWO_LEVEL_PROOF_v0.1.md; docs/67_KEI_EXECUTABLE_KERNEL_GRAPH_AND_INTENT_REFERENCE_v0.1.md on the KEI branch.
6. ORANTHRA, docs/45_ORANTHRA_SYSTEM_ARCHITECTURE_v0.20.md and docs/61_OS_LAYER_SENSORIUM_AND_COMMAND_RUNTIME_v0.22.md.
