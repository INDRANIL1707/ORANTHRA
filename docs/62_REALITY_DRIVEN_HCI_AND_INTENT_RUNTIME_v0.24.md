# ORANTHRA OS Layer — Reality-Driven HCI and Intent Runtime v0.24

**Status:** Proposed OS-layer reference increment; review-only until merged and independently validated  
**Research cut-off:** 23 December 2026  
**Scope:** OS semantics, interaction UX, spatial/multimodal evidence, policy boundary, and ecosystem projection. The SDK, RDC/ARC research, Cosmos, firmware, native sensor drivers, bootable kernel, and physical-product qualification remain outside this increment.

## 1. Architectural direction

ORANTHRA should not define HCI primarily as a collection of screens, windows, pointers, controller profiles, or XR sessions. Those remain useful *projections*, not the canonical model. The OS should represent what a person is attending to, what they are trying to accomplish, which real or virtual entity they mean, the evidence supporting that interpretation, the permitted effect, and the independently observed outcome. A display, spatial overlay, audio cue, haptic response, head/body-relative control, conventional window, or legacy application surface is selected according to task, context, environment, and user settings.

This is a systems architecture proposal, not a claim that the underlying scientific problems have been solved. Research supports multimodal grounding and spatial context while identifying difficult issues around timing, privacy, misactivation, calibration, and interaction cost. The runtime therefore makes ambiguity and uncertainty first-class and keeps interpretation separate from authority and execution.

**Canonical flow:** signal acquisition → time/provenance normalization → world/entity/task context → intent hypotheses → disambiguation or preview → authority policy → capability-bounded execution request → independent outcome observation → user-visible resolution.

The flow must not be shortened merely because a model sounds confident.

## 2. Two intelligence layers, one coherent experience

### 2.1 Interaction / Presence Model

This is the face and collaboration layer. It conducts dialogue, listens to the user, explains interaction state, helps formulate goals, asks clarifying questions, presents previews, exposes alternatives, and communicates progress or recovery. It may use voice, spatial UI, text, audio, haptics, gaze-contingent feedback, or conventional surfaces.

It emits semantic proposals—not grants, execution permits, or claims of verified success. “I understood” is a communication event, not proof that a target was resolved. “Done” must not be presented until the appropriate outcome contract is satisfied.

### 2.2 Kernelized Intelligence

This is the task and command reasoning layer. It decomposes objectives, builds typed plans or execution graphs, maintains task/intent continuity, reasons about dependencies, selects candidate capabilities, schedules work, and interprets provider results. It is intended to work above particular device APIs and model implementations.

It does not become a security kernel because it is called a kernel. It must not grant itself authority, reinterpret confirmation, or perform unmediated side effects. Each requested effect crosses the OS policy boundary.

### 2.3 OS semantic boundary

The OS defines the semantic ABI between human collaboration, kernelized intelligence, context services, application adapters, compute backends, and device/provider execution. It owns stable meaning and enforceable transitions even as models, sensors, providers, operating systems, networks, or compute substrates change.

Minimum boundary records:

- **IntentHypothesis:** objective and candidate operation, candidate/parent identity, parameters, evidence references, producer/version/run provenance, expiry, and declared risk. It has no authority field.
- **IntentEvidence:** event/source identity, modality/channel, semantic role, candidate, event time and uncertainty, validity window, quality, provider confidence, provenance, and applicable action/target/frame/calibration fields.
- **SpatialTargetReference:** stable semantic identity, affordances, source evidence, privacy/lifecycle state, and optional qualified frame binding. It is not a duplicate scene graph or a raw screen coordinate.
- **IntentAssessment:** ready-for-authority, needs-disambiguation, incomplete, or abstain, with reason codes and evidence references.
- **AuthorityDecision / ExecutionPermit:** policy-side records scoped to principal, capability, target, risk, expiry, request, locality and required confirmation. These are never minted by the intent arbiter.
- **ExecutionReceipt / OutcomeEvidence:** provider acknowledgment and separately observed state change, with idempotency and reconciliation references. Dispatch alone does not prove completion.

The JSON Schema Draft 2020-12 contracts are a language-neutral first version, not yet a complete cross-language ABI or compatibility guarantee. Contract fields and invariants must be versioned.

## 3. Proposed OS planes

| Plane | Responsibility | Required invariant |
| --- | --- | --- |
| L0 — Capture/adapters | Acquire voice, gaze, optical/camera, IMU, gesture, EMG, neural/physiology, touch, keyboard, pointer, environment, application and system events | Adapter identity, clock domain, permissions and calibration are explicit |
| L1 — Time/provenance/quality | Map timestamps to a declared monotonic domain; retain uncertainty, freshness, privacy and calibration epochs | Never replace unknown event time with receive time |
| L2 — Sensorium | Bounded per-source/per-channel ingress and immutable observations | Backpressure, duplicate, conflict, stale, expired and oversized events are observable |
| L3 — World/entity/task context | Relate observations to frames, semantic targets, user/body/head/world anchors, affordances, apps and tasks | Coordinates without valid frame/calibration evidence are not safe targets |
| L4 — Hypothesis/assessment | Ground command, target, activation and context; preserve competing candidates | Do not add confidence scores into a global scalar; ambiguity requests repair or abstention |
| L5 — Interaction compiler/experience state | Select the least disruptive presentation, preview intent, clarify, and expose progress/recovery | Feedback precedes activation where appropriate; cancellation remains available before unsafe effects |
| L6 — Authority/safety policy | Check principal, capability, target, risk, trust, locality, freshness, confirmation and expiry | Model output never grants authority; missing proof denies |
| L7 — Compute/provider broker | Select provider and execution placement; check capabilities, schema and resource/locality constraints | Compute location cannot widen permission; local-only cannot silently fall back remotely |
| L8 — Receipt/recovery/audit | Journal decisions, correlate requests and receipts, reconcile timeouts, replay evidence and support corrected intent | Unknown outcome stays unknown until reconciled; completion requires independent outcome evidence |

These are logical boundaries, not mandatory processes or chips. Components can be co-located or isolated according to latency, resource and privilege needs. The semantic contract—not a particular language or process topology—is the stable connective layer.

## 4. Reality-driven HCI: semantics before pixels

### 4.1 A target is an entity, not a cursor coordinate

A spatial target uses a stable semantic reference. It may represent a physical object, virtual object, spatial region, interaction surface, environmental feature, application/document entity, task, or affordance. Its anchor may be:

- **World-anchored**, valid while world tracking and map identity remain valid.
- **Body-relative**, tied to an explicit body frame.
- **Head-relative**, attached intentionally to the head frame for near-field or accessibility-oriented presentation.
- **Task-relative**, tied to an application object or workflow rather than physical coordinates.
- **Surface-relative**, projected into a conventional display/window/application viewport.

A spatial binding records frame identity, calibration epoch, event time, timestamp uncertainty, measurement uncertainty and lifecycle. If pose is stale, calibration changes, or the frame cannot be mapped, mark it degraded/lost/unresolved and request fresh evidence or use only a declared safe fallback. Never silently reuse stale world coordinates.

### 4.2 Projection choice, not compulsory immersion

The interaction compiler selects among spatial presence, world-registered overlays, head/body-relative controls, audio/haptic responses, conventional windows, and 2D fallback. A user should not need an immersive scene for a task that is clearer or safer in a window. Conversely, a reality-aware action should not be reduced to a flat surface merely because a legacy app model expects a screen.

OpenXR is an important XR interoperability boundary for runtime, tracking, actions and rendering. It is not the full ORANTHRA OS architecture: it does not define ORANTHRA task memory, multimodal ambiguity policy, cross-device intent continuity, capability authority, audit/reconciliation or Synest projection semantics. WebXR, Android XR, visionOS and OpenUSD are likewise platform/scene integration inputs, not the canonical ORANTHRA mental model.

## 5. Typed multimodal evidence

| Signal | Intended evidence role | Restriction |
| --- | --- | --- |
| Voice/language | Objective, command content, clarification and reference resolution | ASR confidence does not prove target identity or consent for a high-risk effect |
| Gaze | Attention and candidate referent | Looking is not automatically selection, activation or confirmation |
| Gesture/hand pose | Pointing, manipulation or deliberate activation when defined for that user | Recognition is a hypothesis; occlusion, fatigue and movement variability matter |
| sEMG/somatic | Intentional muscle activation or subtle alternate motor input | Peripheral muscle signals are not brain activity; per-user calibration and quality gates are required |
| EEG/BCI | Qualified neural evidence for a bounded decoder/task | No universal intent oracle; invalid or artifact-contaminated evidence must abstain |
| Optical/head pose/IMU/map | World state, motion and target registration | Geometric pose is not intent; stale/uncertain pose cannot masquerade as current truth |
| Touch/keyboard/pointer/physical button | Direct input and alternate activation/confirmation | Keep as first-class pathways, not obsolete fallbacks |
| Application/task context | Candidate interpretation, task continuity and affordances | Context cannot manufacture consent or override a contradictory direct instruction |

The reference roles are command, target, activation, context and neural evidence. A role is assigned by a typed adapter; every derived observation retains source event and model/version provenance.

The configurable IntentPolicy names required roles, maximum event-time skew, maximum evidence age, confidence floors per role, minimum distinct channel count, and whether degraded evidence is allowed. It does not install universal product thresholds. Distinct channels mean diversity of input channel types, not proven statistical independence.

Do not sum gaze, voice, EMG, BCI and context confidence into one scalar. Validate evidence quality, age, expiry and event-time uncertainty; assess each candidate; detect action/target/frame conflicts; enforce role coverage and temporal/channel policy; then return a reasoned status. A future probabilistic model may sit behind a separately evaluated contract but must not erase provenance or bypass hard invalidity gates. Provider confidence is not a calibrated probability unless separately demonstrated on a relevant held-out population/domain.

Temporal intervals incorporate timestamp uncertainty. Target bindings preserve frame and calibration identity. This reference treats differing target frame/calibration pairs as unresolved; it does not silently perform transforms. A calibrated transform service must return its own provenance, validity and uncertainty if integrated later.

If a person says “open that” while gaze supports several eligible objects, show a compact clarification and accept voice, pointing, direct selection or user-configured alternatives. If evidence is stale or invalid, ask for fresh input rather than silently choosing the least-bad candidate.

Keep these distinctions explicit: attention candidate ≠ selected target ≠ activation/commitment ≠ authorization ≠ dispatch ≠ verified completion.

## 6. Intent runtime and experience state

The v0.24 reference in src/oranthra/intent_runtime.py is pure logic. It is not a recognizer, trained model, scheduler, trust implementation, or device executor.

Assessment statuses:

- **ready_for_authority:** configured evidence gates pass for one candidate. This is not permission.
- **needs_disambiguation:** action/target conflict or unmapped target frame/calibration needs user or adapter resolution.
- **incomplete:** required role/channel evidence is missing without a stronger conflict/temporal abstention condition.
- **abstain:** evidence is unusable, stale, invalid, future-dated beyond the uncertainty interval, expired, temporally incompatible, or evidence identity has been reused with different content.

The single-candidate API refuses to select arbitrarily when given multiple candidates; the multi-candidate API returns per-candidate assessments and marks materially competing candidates for disambiguation.

The ExperienceStateMachine models a user-facing lifecycle: IDLE → ATTENTION_CANDIDATE → INTENT_CANDIDATE → CLARIFICATION_REQUIRED or PREVIEWED → AWAITING_AUTHORITY → EXECUTING → VERIFYING → COMPLETED / FAILED / UNKNOWN, with CANCELLED where safe and meaningful. Exact transitions are enforced by a transition graph and compare-and-swap version. Stale writers and illegal transitions fail closed.

COMPLETED requires independently observed outcome evidence. A timeout after an external call may have taken effect becomes UNKNOWN, not FAILED; it cannot be silently marked complete or blindly retried. Reconciliation evidence must establish external state before the system resolves the uncertainty. Undo/cancel availability depends on the provider’s declared semantics; the UI must not promise it without evidence.

Every meaningful transition has a user-facing feedback contract: subtle attention feedback; clear target preview; concise clarification; pending/authority/confirmation state; a cancellation affordance; useful progress; success only after verification; and recoverable error/unknown language. “Notified,” “accepted,” “dispatched,” and “verified” are different states.

## 7. Security, privacy and trust

Provider authentication and operation authorization are separate. Network location or device ownership does not imply trust. The receiver revalidates the permit immediately before an external effect.

1. Models, perception decoders, apps and adapters propose; they do not grant authority.
2. Sensitive, physical-world, high-impact and irreversible actions require policy-defined confirmation bound to the exact request, principal, target and validity window. A model-generated “yes” is not a confirmation receipt.
3. Grants are least-privilege, capability-scoped and bound to principal, target/provider, operation, risk, expiry and locality.
4. Local-only requests fail closed if no eligible local provider is available. No implicit cloud fallback.
5. Confirmation does not replace trust, grant, target validity or device-side enforcement. Authorization does not prove effect success.
6. Process sensitive gaze/neural/physiology data locally where feasible. Ordinary logs should reference access-controlled artifacts instead of storing raw streams.
7. Retention, export, training use, cross-device sharing and remote inference are explicit policy decisions. Provide understandable controls and inspectable history subject to applicable safety/legal obligations.
8. Denial, cancellation, revocation, stale calibration, clock discontinuity, backpressure, provider loss and unknown outcome have named states and reason codes.

The in-process Python reference is not a security boundary. Production requires authenticated IPC, receiver-side permit verification, revocation, process/OS isolation, idempotent effect handling and tested trust. Hashes aid integrity and traceability but do not prove truth.

## 8. Synest projection and compute neutrality

Synest is the project’s working term for a projection/compatibility boundary that maps existing protocols, app semantics and host environments into ORANTHRA’s native semantic operation model. It is not a claim about a specific future computer, new physical substrate or scientific discovery.

Each adapter declares capabilities, identity/trust assumptions, authority model, latency/freshness, side-effect semantics, state ordering, cancellation, error modes, locality and privacy. Projection preserves or explicitly narrows:

- operation meaning and semantic target identity;
- principal identity and capability/permission boundary;
- types, units, coordinate frames and calibration references;
- state ordering, freshness, correlation and task identity;
- idempotency, cancellation, timeout, error and unknown-outcome semantics;
- privacy class, retention and locality;
- provenance needed to audit outcomes.

If a mapping cannot preserve an invariant, it declares degradation and the OS selects a safe fallback or refuses the operation. A projection must not increase capability beyond the originating app, user grant or provider contract. The deterministic local safety path remains independent of long-horizon assistant inference or remote compute placement.

Keep high-throughput audio, video, neural and pose streams separate from the semantic control plane. Transport can change without changing intent meaning.

## 9. Experience quality and evaluation plan

Judge the consumer/prosumer experience as a single end-to-end system, not isolated model accuracy or rendering quality. Core quality attributes are predictability, low interaction burden, no surprise activation, spatial comfort, accessibility plurality, recoverability, understandable privacy, cross-device continuity and graceful degradation. Do not require gaze, voice, gesture or BCI for every user/task; retain conventional input and output routes.

Use ISO 9241-210 human-centred design throughout. WCAG applies to compatible web/surface UIs but does not by itself qualify spatial, gestural or neural interaction. Evaluate with users across ability, movement, environmental and experience differences, not only developers in a clean lab.

Proposed matched comparisons: C0 conventional 2D/windowed; C1 gaze-only; C2 voice-only; C3 gaze + voice grounding; C4 gesture/sEMG; C5 bounded BCI/EEG task if justified; C6 multimodal compositions with explicit conflict repair; C7 the same semantic task across Synest app/device/backend projections. Pre-register tasks, hypotheses, exclusion criteria and analysis; counterbalance order; test held-out participants and real environmental variation; protect participants and data.

Measure task success/partial success, false and missed activation, target errors, clarification/repair rate and duration, cancel/undo success, task-switch cost, comfort/workload, accessibility autonomy, event age/freshness, temporal alignment, spatial registration, p50/p95/p99 capture-to-feedback latency, stream loss/backpressure, power/thermal where relevant, privacy exposure/retention, and the rate/duration of external outcomes left UNKNOWN.

No numeric thresholds are fixed here. Owner-approved requirements must be tied to rationale, uncertainty budget, safety analysis and measured baselines. Synthetic logic tests do not prove physical latency or user benefit.

## 10. Acceptance and limitations

Implemented in this reference increment:

- [x] Evidence roles, freshness, uncertainty, provenance and channel identity.
- [x] Deterministic assessment with disambiguation, incomplete and abstain outcomes.
- [x] Multi-candidate path that does not silently select an arbitrary candidate.
- [x] Versioned experience-state transitions, stale-writer detection and explicit unknown outcome.
- [x] JSON Schema 2020-12 contracts and tests rejecting extra authority fields.
- [x] Local focused tests: 31 passed; compileall passed.

Still open:

- [ ] Integrate assessment with OS authority and durable journal/outbox.
- [ ] Run full repository suite and Python support matrix; no hosted CI was run for this increment.
- [ ] Add replayable recorded streams, pinned manifests and real dataset benchmarking.
- [ ] Test provider-side authenticated IPC, permit verification and interrupted side-effect reconciliation.
- [ ] Conduct accessibility/human-factors studies with consent.
- [ ] Measure physical capture-to-feedback, registration, energy and thermal behavior.

This is a user-space reference increment and OS contract proposal, not a bootable OS, isolation boundary, firmware, driver, trained multimodal model, validated BCI decoder, cryptographic trust stack, complete ecosystem, or hardware-qualified product. It does not duplicate the separately owned SDK or claim that a future non-conventional computer has been designed or demonstrated.

**Decision:** advance stable, compute-neutral semantic contracts and a projection boundary now; evolve drivers, scheduling and native substrate only when measured requirements justify them. Keep external standards as adapters and preserve the boundary between human meaning, model proposals, OS policy, provider effects and independently observed outcomes.
