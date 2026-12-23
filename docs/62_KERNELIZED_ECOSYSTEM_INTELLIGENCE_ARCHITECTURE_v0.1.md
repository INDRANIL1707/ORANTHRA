# ORANTHRA Kernelized Ecosystem Intelligence — Architecture v0.1

**Programme:** KEI-0.1  
**Status:** foundational architecture proposal for review; not an implemented or validated intelligence system.  
**Parent integration baseline:** v0.22 Sensorium / OS-layer command runtime.  
**Research boundary:** ORANTHRA product architecture; RDC/ARC remains a separate foundational research programme connected only through versioned compute/runtime contracts.

## 1. Architectural thesis

ORANTHRA needs one persistent intelligence environment that can understand and continue a user's intentions across modalities, devices, applications and physical contexts. The system should not become a collection of disconnected assistants: a voice assistant, a BCI assistant, an eyewear assistant, a desktop agent and a phone agent that each rebuild context and restart task execution.

The proposed Kernelized Ecosystem Intelligence (KEI) layer coordinates a persistent intent/task state with a composable set of bounded intelligence kernels. A kernel is a typed unit of computation with explicit state, evidence, resource, temporal, privacy and effect contracts. A kernel may call a model, deterministic algorithm, existing ORANTHRA engine, hardware provider or external capability. It is not itself an autonomous assistant, an operating-system kernel, a CUDA kernel or a command authority.

KEI is the persistent ecosystem-level coordinator. It receives hypotheses from existing modality and interpretation engines, maintains task and intention continuity, decomposes objectives into a typed kernel graph, selects where computation should run, invokes interaction compilation, requests permissioned actions through the existing authority boundary, observes the actual result and feeds verified outcomes back into memory.

The product proposition is not “one model that does everything.” It is a stable semantic and state architecture that allows replaceable models, engines and devices to cooperate without losing intent, evidence, authority or outcome state.

## 2. What already exists — do not duplicate it

The v0.20–v0.22 repository already contains the following architectural foundations:

| Existing subsystem | Current responsibility | KEI relationship |
|---|---|---|
| AIE | Audio capture, sample assembly, DSP features and voice evidence | Voice input kernels consume its typed evidence; KEI does not recreate an ASR/audio frontend |
| GIE/CIE | Gesture and conventional input adapters | Input evidence and interaction events |
| OIS/SIE | Ocular/gaze and spatial transforms, covariance and frame semantics | Spatial target, pose and uncertainty context |
| NAE/NIRA | Neural acquisition and neural/somatic reconstruction | Optional intent hypotheses with signal-quality and abstention semantics |
| IIPE | Multimodal hypothesis scoring and interaction interpretation | Hypothesis source; not the persistent ecosystem planner |
| RHWCC / coupling ledger | B/W/T/M/U/P reciprocal state, evidence/hypothesis rails and Interaction Compiler | Shared state and interaction-selection foundations |
| Task Capsule | Portable task goal, success criteria, progress, evidence, dependencies, capabilities and permissions | Existing portable task-state object; extend only through versioned schema change |
| CFR / command authority | Commitment, policy, risk, capability and receipt boundary | KEI may request authorization; it cannot mint its own authority |
| KSOI scheduler | CPU reference for resource-aware task dispatch | Scheduling backend; KEI supplies typed workload and continuity semantics |
| Federation | Provider admission and state-transfer integrity | Device/provider discovery and portable execution |
| v0.22 Sensorium / OS layer | Clock-aware event ingress, privacy, provider routing, command permits and audit | Lower-level event and guarded-command substrate |
| HAA-0.2 | Proposed physical optical, neural, connectivity and IPP architecture | Hardware boundary and eventual physical endpoint contracts |

The central missing layer is not another modality engine. It is the persistent cross-device intention model, the kernel definition/composition contract, the ecosystem task runtime, and the closed loop that attributes verified outcomes to prior decisions.

No existing subsystem should be renamed as KEI. IIPE is not the whole assistant; NIRA is not an authority engine; KSOI is not the intelligence model; the Sensorium is not the persistent task brain; and the optical engine is not merely a screen.

## 3. Position in the full system

KEI is a semantic execution and continuity layer above evidence acquisition and below policy-gated external effects.

~~~text
 HUMAN / ENVIRONMENT / APPLICATION / DEVICE EVENTS
         |       |       |       |
       VOICE    GAZE    GESTURE  NEURAL/SOMATIC
        AIE     OIS/SIE   GIE     NAE -> NIRA
         \       |       |       /
          \---- typed evidence / hypotheses ----/
                         |
              SENSORIUM / EVENT-TIME FABRIC
          provenance, quality, epochs, privacy,
               bounded ingress and freshness
                         |
            RHWCC STATE + INTENT LEDGER
          B / W / T / M / U / P + task capsules
            persistent goals and commitments
                         |
             KEI KERNEL GRAPH RUNTIME
       kernel registry -> task decomposition ->
       graph composition -> placement -> execution
                         |
             INTERACTION COMPILER / UI PLAN
        optical | spatial | voice | haptic | phone
                  desktop | environment
                         |
               CFR AUTHORITY BOUNDARY
          grants, consequence, confirmation,
               expiry, permit and receipt
                         |
          FEDERATION / DEVICE CAPABILITY BROKER
          local | eyewear | phone | reservoir |
                workstation | remote provider
                         |
            OBSERVED OUTCOME / RECONCILIATION
          task verification -> durable journal ->
            memory update -> future sensing/plan
~~~

The optical path and local spatial stabilization remain a deterministic, latency-bounded subsystem. KEI may request semantic scene changes or presentation plans, but a long-running model invocation must never sit in the capture-to-photon stabilization critical path.

## 4. Persistent ecosystem state

Retain the existing reciprocal state:

\[
S_{\mathrm{RHWCC}}(t)=(B,W,T,M,U,P).
\]

- B: observed human/body state and modality evidence.
- W: world and environment state, spatial frames and object associations.
- T: active task goals, dependencies, progress and success criteria.
- M: devices, applications, providers, capabilities and compute availability.
- U: evidence provenance, confidence, uncertainty, event time and calibration validity.
- P: consent, identity, permission, policy and authority.

KEI adds three explicit structures without redefining those six components:

1. **Intent graph** \(G_I\): user goals, subgoals, constraints, dependencies, priority, expiry, corrections and current commitment state.
2. **Memory plane** \(\mathcal M\): versioned working context, task episodes, user-approved durable knowledge, outcome records and calibration references. Raw sensor payload remains in protected source stores and is not silently copied into general memory.
3. **Kernel execution graph** \(G_K\): typed invocations and dependencies for the current task/process, tied to a particular intent and state snapshot.

The combined state is therefore \(S_K=(S_{\mathrm{RHWCC}},G_I,\mathcal M,G_K,O)\), where O is the outcome/reconciliation ledger.

## 5. Intelligence kernel: working definition

A KEI intelligence kernel is a bounded, versioned computation that consumes typed evidence and/or a declared state snapshot and returns a typed result, hypothesis, proposed state delta, interaction plan or request for authorization.

It has an explicit input/output contract, read/write scope, effect class, temporal/freshness contract, resource profile, evidence policy, privacy boundary, failure semantics and implementation provenance.

It does not acquire authority by being composed into a graph. Its output does not become a command merely because a downstream kernel accepts it. The command-authority and device execution boundary remains CFR plus the receiver-side provider checks.

A kernel can be implemented by:
- a deterministic function or algorithm;
- an existing ORANTHRA engine;
- a learned model or model ensemble;
- a hardware/firmware adapter;
- a remote provider with declared locality and trust;
- a composite kernel graph exposed as one reusable capability.

Kernel identity is logical and stable across device placement. A specific implementation is a replaceable realization of that logical definition.

## 6. Kernel classes and composition

The initial functional classes are deliberately small:

| Class | Purpose | Example |
|---|---|---|
| Evidence | Validate, transform or summarize measured evidence without rewriting its source | signal-quality, event-time alignment, audio feature extraction |
| Context | Propose updates to world, task or machine state | spatial association, device capability context |
| Hypothesis | Produce a provisional interpretation with alternatives and uncertainty | IIPE intent candidate, NIRA neural hypothesis |
| Planning | Decompose an intent into a task/kernel graph | multi-step workflow decomposition, resource-aware placement proposal |
| Presentation | Propose the least-disruptive communication channel and content | optical overlay, voice response, haptic cue |
| Outcome | Compare expected and observed effects and produce a reconciliation record | completion observer, provider-receipt verifier |
| Adaptation | Propose bounded changes to model/policy configuration from reviewed outcomes | calibration update proposal, user-approved preference update |

These are functional labels, not separate agent species. A kernel may carry more than one label if its contract and failure boundaries justify it. Do not proliferate classes for naming convenience.

## 7. User-intent lifecycle

A neural event, voice transcript, gaze fixation or gesture is evidence—not a committed instruction.

The lifecycle is:

1. **Observed:** one or more modality events enter Sensorium with source, time, calibration, quality and privacy.
2. **Interpreted:** IIPE/NIRA or other engines produce one or more evidence-linked hypotheses.
3. **Resolved:** KEI associates the hypothesis with the current intent graph, task and world state; ambiguity may require a question.
4. **Committed:** the user intention is explicit enough to create/update a persistent task or commitment. Commitment is distinct from permission to perform every operation needed by that task.
5. **Planned:** KEI composes a graph of kernels and required provider capabilities.
6. **Authorized:** CFR evaluates the particular operation, principal, scope, consequence, expiry, locality and confirmation requirements.
7. **Executed:** a provider receives a bounded request/permit and returns an acknowledgment.
8. **Verified:** an observer or trustworthy provider receipt establishes the actual effect. A model's narrative is not completion evidence.
9. **Updated:** the Task Capsule and intent graph advance; outcome memory stores what happened, what was inferred and what remains unknown.

Intentional continuity is maintained across modality changes. A user may start a task by voice, refine the target with gaze, correct it through neural/somatic input and complete it on a desktop. Those events may contribute to the same intent, but they retain distinct provenance, timestamps and uncertainty.

## 8. The ecosystem assistant as a continuing loop

KEI operates in three modes:

- **Reactive:** responds to explicit input and current task state.
- **Continuing:** maintains bounded task state, deadlines, reminders, pending dependencies and recovery across sessions/devices.
- **Proactive:** surfaces a suggestion or activates optional sensing only when an explicit policy and expected-benefit rule permit it.

Always-on does not mean unrestricted recording, invisible inference or autonomous external action. Sensor activation, durable memory, remote processing and proactive intervention require their own privacy, consent, energy and interruption budgets.

The system should close both directions that are often weak in persistent assistants: memory should guide what to sense next, and verified action outcomes should update memory. The action-to-memory link must include attribution: which intention, evidence, plan, kernel versions, policy decision, provider receipt and observation produced the outcome.

## 9. Runtime and compute placement

KEI should not assume the eyewear endpoint runs the full model, nor that a phone is always the central node.

Each invocation is placed using:
- deadline and input freshness;
- model/runtime availability and measured service distribution;
- data locality and privacy classification;
- memory/bandwidth and transfer cost;
- power and thermal state;
- provider trust, reliability and heartbeat;
- recovery and portability cost.

Candidate execution locations are eyewear-local deterministic controller, body-worn/somatic node, phone, portable reservoir, workstation and authorized remote provider. The local device retains capture integrity, safety-related behavior, immediate cancellation, display stabilization and policy-critical checks as required by its architecture. Remote models may propose; receivers recheck authority and expiry at the point of effect.

## 10. System invariants

**KEI-I01 — evidence/hypothesis separation.** No kernel may rewrite measured evidence as inferred state. A hypothesis always references the evidence and model version that produced it.

**KEI-I02 — stable intent identity.** A modality or device handover does not create a new intent unless the goal or scope actually changes.

**KEI-I03 — no authority amplification.** Composition cannot increase a kernel's effect class or grant permissions. Authorization is checked for each side effect at the receiver boundary.

**KEI-I04 — outcome truth.** Intended completion, provider acknowledgment and independently observed completion are separate states.

**KEI-I05 — bounded temporal validity.** Every input, hypothesis, graph and command has a validity/freshness contract. Stale results cannot silently control the present.

**KEI-I06 — privacy monotonicity.** A composed graph cannot widen data access or retention beyond the most restrictive applicable contract without an explicit authorized transition.

**KEI-I07 — modality replaceability.** The intent/task representation does not depend on one sensor, model vendor or device form factor.

**KEI-I08 — safe local degradation.** Failure of a model, phone, network or optional modality cannot disable independent platform safety or deterministic local display stabilization.

**KEI-I09 — conflict visibility.** Conflicting evidence or state writes remain explicit conflicts; the runtime does not select an arbitrary winner.

**KEI-I10 — recoverable execution.** The runtime distinguishes not-started, in-flight, acknowledged, verified and unknown external effects; it does not promise exactly-once effects without provider guarantees.

## 11. Research hypotheses

- H-KEI-01: a persistent intent graph plus portable Task Capsules reduces task re-interpretation and state loss during modality/device handover relative to independent per-device assistants.
- H-KEI-02: typed kernel contracts reduce integration defects and make capability replacement more reliable than untyped agent/tool chaining.
- H-KEI-03: outcome-attributed memory improves future task recovery and personalization over summaries that omit the causal decision/effect chain.
- H-KEI-04: coupling optical presentation feedback to the same task/intent state reduces interruption and correction cost compared with a display treated as a passive notification endpoint.
- H-KEI-05: a model-independent kernel graph runtime can choose among local and remote implementations while maintaining privacy, freshness and outcome invariants.

Each hypothesis must be compared with a simpler baseline and can be rejected. No novelty, efficiency or performance advantage is asserted by this architecture document.

## 12. Boundary and unresolved decisions

This proposal does not yet specify a universal model, a final kernel ontology, a database, a distributed consistency protocol, a device trust root, a chip partition or a final optical component.

Open decisions include:
- what minimum semantic state defines an intent independently of its natural-language phrasing;
- which memory classes are portable and which remain device-local;
- how partial user commitments are represented;
- which kernel state may be checkpointed/migrated;
- how conflicting kernels negotiate shared read/write state;
- which operations require one confirmation per action versus one bounded task-level grant;
- what continuity guarantees are feasible during complete disconnection;
- what model/routing policy is allowed to adapt automatically;
- which measurable properties justify the word “kernelized” over a conventional typed workflow runtime.

The first implementation must be small enough to inspect and formalize, but broad enough to test persistent intent and state continuity rather than merely running a toy chain of functions.

## 13. Evidence status

The v0.22 Sensorium, interaction, IIPE/NIRA, coupling, scheduler, federation and runtime modules are software reference implementations with CPU-level tests and explicit limitations. HAA-0.2 remains a proposed hardware architecture. The repository's paper programme and verification plan explicitly identify experiments that have not been performed. KEI-0.1 is therefore a research specification, not a tested user product, a trained model or a verified system.
## 14. Executable reference increment

The first CPU reference is described in docs/67_KEI_EXECUTABLE_KERNEL_GRAPH_AND_INTENT_REFERENCE_v0.1.md. It defines typed kernel contracts, finite graph validation, a restricted invocation lifecycle and a versioned persistent-intent ledger. The reference is model-independent and does not execute external effects. The intent ledger is currently in-memory; integration with the repository durable journal, Task Capsule, CFR and Sensorium is a distinct next increment. Local focused tests and schema validation are evidence of this implementation slice only, not a production or hardware result.
