# ORANTHRA — Reality-Based OS and System Integration Architecture v0.26

**Programme node:** ORA-OS-026  
**Status:** architecture proposal and software reference increment; draft review only.  
**Base:** OS-layer PR #28, branch `agentic/v0.22.0-os-layer-sensorium`, commit `8a68fb82cbf82bf777805d43a61f2e8dc1176a4f30bbb2202b77a8df7ed7b4f2`.  
**Scope:** reality-state semantics, OS service composition, spatial/system integration, intelligence-engine boundaries and cross-device continuity.  
**Non-claims:** no bootable OS, production kernel, complete driver stack, cryptographic trust provider, trained NIRA/IIPE weights, physical P0 measurements, user study or safety certification is delivered by this document.

## 1. Executive design decision

ORANTHRA is a reciprocal human–world–compute operating environment. It is not a smart-glasses shell, a BCI-only product, a chatbot controlling applications, or a general-purpose OS replacement.

The OS must maintain a task-relevant, evidence-grounded model of the person, physical/digital world, active intentions, applications, devices and computational resources. It must let this state persist while interaction modalities, applications, providers and physical endpoints change.

The next OS increment is therefore a **reality and system integration runtime** above existing host operating systems. It composes the already-proposed Sensorium, spatial SDK, NIRA/IIPE, Interaction Compiler, KEI, CFR, KSOI and Federation contracts. It does not duplicate or rename them.

A new kernel is not the first milestone. First prove semantic continuity, spatial registration, permission boundaries, cross-device execution, data movement and recovery on current host operating systems. Deeper native services, drivers or kernel work must be justified by measured limitations of those hosts.

## 2. System state and world model

Retain the existing reciprocal state:

\[
S_{RHWCC}(t)=(B,W,T,M,U,P)
\]

| State component | Meaning | Examples |
|---|---|---|
| B — Body / human | Observable user and interaction state | voice, gaze, gesture, posture, somatic/neural measurements, attention evidence |
| W — World | Physical and digital environment | frames, objects, surfaces, rooms, application scenes, device locations, spatial relationships |
| T — Task | Active objectives and task continuity | goal, success criteria, dependencies, progress, expiry, recovery state |
| M — Machine | Connected execution environment | device, application, provider, model, accelerator, memory, link and resource state |
| U — Uncertainty / evidence | What is known, how it is known and how long it remains valid | event-time uncertainty, calibration, provenance, quality, confidence, covariance, freshness |
| P — Policy / permission | What may be observed, stored, transmitted and acted upon | consent, principal, capability, locality, risk ceiling, confirmation, revocation |

These are typed collections and references, not six opaque embedding vectors. They must remain inspectable and versioned.

KEI adds structures around this state without redefining it:

- Intent graph \(G_I\): goals, subgoals, dependencies, corrections, commitment status and expiry.
- Memory plane \(\mathcal M\): approved durable knowledge, task episodes, verified outcomes and user-controlled preferences.
- Kernel execution graph \(G_K\): a finite DAG for one bounded activation against a named state snapshot.
- Outcome ledger \(O\): provider receipts, independently observed results, reconciliation and task completion evidence.

The combined coordination state is:

\[
S_K=(S_{RHWCC},G_I,\mathcal M,G_K,O).
\]

The task capsule is portable task state, not an arbitrary application database or a process-RAM image. Providers declare which state can be suspended, migrated, reconstructed or reopened.

## 3. Reality-state ontology

The shared world model must distinguish at least the following record classes:

1. **Observation:** a sensor or provider measurement, preserved with native source identity, time, calibration and payload reference.
2. **Derived fact:** a deterministic or learned transform of named observations.
3. **Hypothesis:** a provisional interpretation with alternatives, model provenance and expiry.
4. **Prediction:** a forecast of future state, never silently substituted for an observation.
5. **User commitment:** an explicit user decision or correction with its own receipt.
6. **Authority:** a scoped policy/grant/confirmation state issued by the authority service.
7. **Outcome:** a provider-reported result or independently verified state change.

The evidence rail is append-only. A later interpretation or correction creates a new record linked to its inputs; it does not rewrite source evidence. The hypothesis rail may be revised by supersession, but its history remains inspectable. Authority and outcome records remain separate from both.

A spatial entity must reference its identity hypothesis, pose/frame, geometry or semantic descriptor, covariance/uncertainty, source evidence, calibration lineage, observation time and validity interval. A coordinate without a frame is invalid. A transform without calibration/version context is not a valid spatial fact.

The existing SIE/OIS implementation remains responsible for covariance-aware spatial and ocular state. This increment does not create a competing SLAM or transform library.

## 4. Evidence and semantics: non-negotiable separations

- Acquisition quality is not semantic confidence.
- Sensor confidence is not user commitment.
- A predicted target is not a verified world object.
- A model output is not an OS command.
- A command request is not authorization.
- A provider acknowledgement is not proof of the requested world-state change.
- A presentation request is not permission to energize an optical source.

In particular, HAA OCSF structured acquisition quality must not be coerced into the OS Input Event scalar confidence field. The OS must carry both according to their separate meanings and reference the source-specific quality object. No universal scalar is allowed to erase modality-specific quality, calibration, event-time uncertainty or evidence independence.

## 5. OS service decomposition

The system is organized into cooperating services. These are logical boundaries; early deployments may host multiple services in one process.

| Service | Responsibility | Existing integration |
|---|---|---|
| Platform / device adapters | OS APIs, drivers, capture, display, actuator and application bridges | Android/AOSP, Linux, Windows, macOS, iOS and embedded adapters |
| Sensorium | Event ingress, ordering, deduplication, bounded queues, freshness, privacy and provenance | OS-layer v0.22 |
| Event-time service | Clock-domain maps, epochs, uncertainty, watermarks and late-data policy | OCSF and stream adapters |
| Reality / spatial state | World frames, semantic objects, transforms, covariance, temporal validity and source association | SIE/OIS, spatial SDK, OpenUSD adapters |
| Task and intent continuity | Task Capsules, intent lifecycle, user corrections, checkpoint and recovery | RHWCC and KEI |
| Engine gateways | Typed contracts for NIRA, IIPE, AIE, GIE/CIE, OIS/SIE and ODE | Existing modality and intelligence increments |
| KEI runtime | Finite kernel graph, bounded planning and persistent task coordination | KEI-0.1 proposal |
| Interaction Compiler | Select presentation modality, timing, information density, confirmation or defer | Existing Interaction Compiler proposal |
| Optical presentation admission | Admit, reject or defer semantic presentation requests using optical state and independent interlock evidence | HAA-0.3 reference |
| Authority and execution | Capability/policy check, user commitment, permit, provider execution, receipt and reconciliation | CFR and OS command runtime |
| Compute and provider fabric | Device discovery, link selection, resource admission and placement proposals | Federation and KSOI |
| Memory and learning | User-approved durable memory, verified outcome import, model feedback and rollback | KEI memory plane |
| Observability | Trace, replay, provenance, resource telemetry, audit and fault diagnosis | CFR journal and experiment ledgers |

## 6. Layered runtime boundary

| Layer | Name | Contract |
|---|---|---|
| L0 | Physical transducers and actuators | Electrical/optical/mechanical interfaces; local hardware protections |
| L1 | Platform and endpoint adapters | Capture clocks, native APIs, drivers, buffers and endpoint identity references |
| L2 | Sensorium and event-time fabric | Typed events, source sequence, clock mapping, uncertainty, quality and bounded queues |
| L3 | Reality and task state | Spatial frames, object associations, task capsules and versioned state snapshots |
| L4 | Perception and evidence engines | Modality-specific features, reconstructions, estimates and calibrated hypotheses |
| L5 | KEI intelligence runtime | Persistent intent, finite kernel graphs and model/provider composition |
| L6 | Interaction and presentation compiler | Output selection and semantic presentation plan |
| L7 | Authority and capability services | Consent, permission, capability, confirmation and permit issuance |
| L8 | Provider execution and compute fabric | Device selection, compute placement, transport, adapter execution and acknowledgement |
| L9 | Journal, verification and learning | Receipt reconciliation, outcome verification, replay, memory update and controlled adaptation |

The OS owns stable semantic meaning and the task/intent lifecycle. Windows, Android, Linux, iOS, macOS, OpenXR, Unity, Unreal, browser windows and conventional applications are providers or projections. None is the canonical source of ORANTHRA task meaning.

## 7. Intelligence-engine boundaries

| Engine | Owns | Must not own |
|---|---|---|
| NAE / BCI acquisition | Transducer, AFE, anti-aliasing, ADC, sample clock, buffers and acquisition quality | semantic intent, commitment or authority |
| NIRA | Neural/neuromotor signal representation and task-conditioned reconstruction | unrestricted thought claims, authorization or action |
| OIS | Inward ocular and outward optical interaction sensing | action commitment or optical emission |
| SIE | Spatial frame, pose, covariance, localization and world association | semantic authority or unverified identity claims |
| ODE | Outgoing optical display path and presentation state | user intent or permission |
| AIE / GIE / CIE | Audio, gesture and conventional input evidence | persistent global task state |
| IIPE | Cross-modal interpretation, disambiguation and instruction hypotheses | unrestricted agent execution or authority |
| KEI | Persistent intention, memory references, task decomposition and kernel graph composition | direct device side effects |
| Interaction Compiler | Least-disruptive sufficient presentation/communication proposal | provider execution |
| KSOI | Machine-side resource admission and scheduling proposal | user intent, permission or OS kernel control |
| CFR | Commitment, policy, capability, risk, authorization and receipt lifecycle | model-confidence substitution |
| Federation | Provider discovery, compatibility, identity-admission inputs and state transfer | raw-stream semantics or implicit remote consent |

The distinction is architectural, not merely organizational: replacing an inference model must not change the OS command-authority contract.

## 8. The five immediate interface closures

These are the critical next gates identified by the existing ORANTHRA integration record.

**D1 — OCSF quality versus OS semantic confidence.** Preserve structured acquisition quality as its own typed object. Do not map it to, copy it into or treat it as the OS semantic confidence.

**D2 — Native capture time.** Preserve source ticks, clock domain, epoch, mapping identifier, mapped monotonic event time and uncertainty. Arrival time remains transport diagnostics. A clock reset invalidates the old epoch.

**D3 — Spatial semantics.** Preserve coordinate frame, units, transform identity, covariance, calibration lineage, per-eye provenance and validity. Reject incompatible or stale frame/calibration references rather than guessing.

**D4 — ODE versus OIS.** ODE is outgoing Optical Display Engine; OIS is Optical Interaction Sensing. A semantic presentation plan and optical-state admission contract must be distinct from raw optical controller operations. Independent hardware interlock remains authoritative.

**D5 — Cross-system identity and privacy.** Bind payload identity, provider identity, authentication state, replay policy, data scope, locality, expiry, privacy class and audit reference. Discovery or proximity alone never grants authority.

## 9. Spatial computing is a system model, not a display mode

Spatial computation must be available to applications and tasks even when no visor is worn. A world anchor, a digital object, a physical surface, a robot or a remote compute endpoint can all be referenced through typed identities and state.

The runtime maintains:

- a versioned frame graph with explicit source/target frames and transform uncertainty;
- semantic entities and identity hypotheses, with evidence references;
- time-bounded object/pose state and visibility/occlusion status;
- task-to-object and task-to-application associations;
- calibration validity and invalidation dependencies;
- a semantic presentation plan independent of compositor and optical implementation.

World-locked presentation is admitted only when the current optical state, calibration, pose epoch, target frame, timestamp uncertainty and independent interlock satisfy the request's explicit constraints. A learned model cannot repair stale optics by emitting a higher confidence score. If the optical path is inadmissible, use only an explicitly permitted fallback or defer.

## 10. Platform integration strategy

Use a semantic adapter model instead of promising binary compatibility between arbitrary operating systems or processor ISAs.

- Android/AOSP: application/service adapters, Binder/AIDL where appropriate, sensor and display APIs, USB and network bridge.
- Linux: Unix-domain IPC, device and media APIs, system services and local compute providers.
- Windows: native application and device adapters, named pipes or authenticated RPC, graphics and accelerator providers.
- macOS/iOS: platform-specific application, permission and device adapters; respect platform sandbox and lifecycle constraints.
- Embedded: MCU/RTOS or Linux endpoints expose bounded sensor, control and health contracts, not unrestricted access to ORANTHRA intent or authority state.
- Spatial engines: OpenXR and application-specific engine adapters project semantic task state; they do not become canonical world truth.

Providers declare capability IDs, schema versions, supported operations, locality, state portability, resource profile, privacy class, identity evidence, health and failure semantics.

## 11. Task continuity and cross-device interaction

A Task Capsule contains goal, success criteria, progress, dependencies, evidence references, relevant context, provisional hypotheses, required capabilities, permission references, placement constraints and last verified result/recovery state.

Handoff is semantic, not a copy of an application's RAM. A provider may declare support for:
- reopen from a stable resource reference;
- reconstruct from a Task Capsule;
- suspend and resume a provider-defined checkpoint;
- migrate a compatible computation with explicit state-transfer contract;
- reject migration and request user-visible recovery.

A task can move from desktop to phone, visor, workstation or environment without pretending that the UI or process image is identical.

## 12. Security, privacy and authority

Observation consent, persistent-storage consent, remote-processing consent and action authority are four separate controls.

Raw neural, ocular, somatic and intimate interaction data remain local-first. Remote processing requires an explicit data-scope and consent reference. No model-generated content can create a consent or confirmation receipt.

All external side effects remain in the existing command-authority path:
`evidence → hypothesis → intent → reviewed operation binding → authority → short-lived permit → receiver-side verification → receipt → reconciliation`.

The receiver must recheck provider identity, permit expiry, capability, operation schema, target scope and idempotency. A lost acknowledgement after a possible side effect remains UNKNOWN until reconciliation.

Production trust is still an adapter responsibility in this reference increment. The Python reference structures are not a cryptographic or hardware-isolation boundary.

## 13. Reliability and state consistency

Do not use universal last-writer-wins semantics for world state, intent, calibration, authority or outcomes.

Use immutable evidence references, append-only events, per-object state versions, explicit causal links, optimistic compare-and-swap for mutable snapshots and domain-specific merge functions. Conflicting observations are preserved as conflicts. User correction does not rewrite earlier evidence. Calibration invalidation propagates only through declared dependencies.

A distributed snapshot must record which endpoint versions, source clocks, calibration records, intent state and provider capabilities were observed. If the snapshot cannot be made coherent within a task's tolerance, the runtime returns a degraded or unresolved state instead of claiming global consistency.

## 14. Failure modes and required behavior

- Missing source clock map: reject or retain as unaligned evidence; never stamp with receive time.
- Invalid or stale spatial calibration: refuse world-locked presentation; do not extrapolate silently.
- Conflicting modalities: preserve competing hypotheses and request clarification or abstain.
- BCI signal dropout: emit missing-data state and revert to an explicit alternative interaction channel.
- Provider trust expiry: quarantine provider and stop new placements.
- No valid local route: fail closed for local-only workloads; no implicit cloud escalation.
- Network partition: retain local state and pending receipts; do not invent remote success.
- Stale model: route to the declared compatible model or return unavailable; never silently change task semantics.
- Optical admission failure: defer or use an explicit non-optical fallback; hardware interlock remains independent.
- Uncertain side effect: reconcile by idempotency key and provider receipt before retry.

## 15. Architecture hypotheses and falsifiers

The system may eventually demonstrate advantages in cross-modal intent continuity, low-friction human–machine interaction, context-preserving task migration, spatially grounded operations and workload-aware heterogeneous compute. These are hypotheses, not novelty claims.

Compare against: current mobile/desktop OS integration, context-aware computing, multimodal assistants, mixed-initiative HCI, BCI interaction, shared autonomy, distributed workflow engines, task-state systems, XR runtimes and device-federation frameworks.

A claimed advantage must be measured on a locked task and baseline. Examples of falsifiers:
- users must repeatedly restate task context after device handoff;
- spatial target error exceeds the matched baseline under calibrated conditions;
- fusion increases false activations at matched coverage;
- offloading worsens p95 end-to-end latency or energy per accepted result;
- provider failure loses task/receipt state;
- the runtime cannot reject stale or contradictory evidence;
- added modalities do not improve task performance enough to justify their power/privacy/calibration cost.

## 16. Current implementation and evidence boundary

This v0.26 increment adds the reference system-fabric route planner and compute-placement proposal engine, with contract tests. It does not yet connect platform transports, real device registries, signed permits, persistent remote trust or hardware timing.

The OS v0.25 branch, KEI-0.1 branch, HAA-0.3 co-design branch, spatial SDK and eyewear visor work remain separate open review lines. Their existence is not equivalent to merge or integration. The architecture must be reconciled against their exact reviewed commits before a combined product release.

**Next integration gate:** close D1–D5 in shared conformance fixtures, then run one bounded two-endpoint vertical slice with timestamped evidence, spatial target, intent hypothesis, placement proposal, authority receipt, presentation admission and verified outcome.
