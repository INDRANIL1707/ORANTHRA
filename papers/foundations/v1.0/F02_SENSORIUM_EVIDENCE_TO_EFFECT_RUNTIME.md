# F02 — Sensorium and the Evidence-to-Effect Runtime

**Series:** ORANTHRA Foundational Architecture Papers  
**Version:** 1.0-draft  
**Date:** 24 December 2026  
**Status:** runtime and interface proposal; no claim of production deployment or validated human performance.

## Abstract

A multimodal system cannot safely compose voice, gaze, gesture, spatial sensing, physiological signals and application events by flattening them into a common confidence score or transcript. Each source has different measurement semantics, clocks, calibration, failure modes and privacy implications. This paper specifies Sensorium as ORANTHRA's typed event-ingress and provenance fabric and defines the runtime path from acquired samples to independently verified outcomes. Sensorium preserves native capture metadata and maps events between clocks only with explicit epoch, validity interval and uncertainty. Evidence records remain distinct from decoded, context-conditioned and predicted hypotheses. NIRA and IIPE produce task-scoped hypotheses; the Interaction Compiler proposes a sufficient, low-disruption interaction plan; CFR/CommandAuthority evaluates commitment, capability, risk, scope and confirmation; a provider receives a bounded permit and returns a receipt; and a separate observation path reconciles whether the intended outcome actually occurred. The architecture includes bounded queues, explicit backpressure, abstention, conflict, expiry, UNKNOWN reconciliation, local-only routing and privacy-preserving references. It extends the current v0.22 Sensorium proposal and v0.24/v0.25 spatial-validation line, while making clear that several production components remain unimplemented. The paper's contribution is a precise evidence-to-effect contract model and the tests needed to determine whether it reduces unsupported inference and unauthorized effects.

## 1. Problem and scope

The sensor layer, inference layer, operating system, applications and devices often disagree about time, units, identity, confidence, task scope and the authority to produce an external effect. A single assistant transcript hides these differences. A gaze ray is not a command; an EEG classifier output is not a thought statement; a language-model completion is not a signal observation; a plan is not a permit; a delivery acknowledgment is not proof of the external result.

Sensorium addresses source capture and event provenance. The broader runtime consumes Sensorium events and adds task/world state, interpretation, interaction planning, authority and reconciliation. This paper does not specify the analogue front-end design, full NIRA model architecture, optical prescription or provider-specific driver implementation. Those are owned by the neural/somatic, visor, HAA and IPP workstreams.

## 2. Event and evidence contract

### 2.1 Source event envelope

A source event minimally carries:

- globally unique event ID and source-local sequence;
- source device, sensor and modality identity;
- event type, schema version and payload reference;
- native capture timestamp, native clock ID, tick rate and epoch;
- sample/frame index and acquisition/exposure semantics;
- arrival time as a separate field;
- calibration ID and transform/frame reference where relevant;
- quality flags, uncertainty and privacy classification;
- source firmware/driver/configuration version;
- optional expiry, correlation ID and protected-artifact digest.

The event envelope does not assume that payloads share units or statistical meaning. A camera frame, a pupil estimate, an EMG window, an EEG channel matrix, a voice transcript and a mouse click retain modality-specific payload schemas. An adapter may expose a normalized higher-level representation, but the original measurement reference and transformation lineage remain recoverable.

### 2.2 Native clock and mapped time

For source \(k\), a clock mapping may be represented as:

\[
t_h=a_k t_k+b_k+\epsilon_k,
\]

where \(t_k\) is native source time, \(t_h\) is host-monotonic time, \(a_k\) models rate/drift and \(b_k\) models offset. The mapping carries epoch, fit window, residual/error distribution and validity interval. The runtime may maintain interval bounds rather than a Gaussian assumption where the residual distribution is asymmetric or heavy-tailed.

A clock reset, counter wrap, driver restart, calibration change or mapping residual excursion invalidates the old epoch for new fusion. An application must not substitute packet arrival time for device capture time. This rule is consistent with the approach documented by Lab Streaming Layer: source timestamps and clock-offset measurements are preserved, and stream synchronization is performed using explicit clock corrections rather than assuming a shared wall clock.

### 2.3 Evidence qualification

An event becomes accepted evidence only after applicable checks for:
- schema and domain validity;
- source identity and sequence progression;
- clock mapping existence, freshness and uncertainty;
- calibration epoch and transform validity;
- sample continuity, saturation, contact/lead-off and artifact state;
- freshness, expiry and payload integrity;
- declared privacy and retention policy.

Outcomes must include ACCEPT, ACCEPT_WITH_DEGRADATION, REJECT, ABSTAIN or BACKPRESSURE, with reason codes. A failed quality gate does not imply that a human did not act; it means the system does not have adequate evidence to interpret the event.

### 2.4 Hardware quality is not semantic confidence

The recovered eyewear v0.2 contract mapping identifies a concrete integration gap: the HAA OCSF Stream Envelope carries a structured quality report (valid/degraded/invalid/unknown state, multiple flags and an optional source-defined score), whereas the OS Input Event v1 schema requires a scalar confidence in [0,1]. These are not interchangeable. Sensor quality describes acquisition validity; perception confidence describes uncertainty in a derived measurement; intent confidence describes a user-interaction hypothesis; authorization remains a separate deterministic policy decision. **Never copy OCSF quality.score into OS Input Event confidence.** Preserve the structured quality report as a quality object/reference and have the OS contract owner define either a typed raw-measurement event without semantic confidence or a separate quality_ref/measurement_validity field. This is an open cross-branch contract decision, not a license to patch the unmerged OS schema silently.

Likewise, map observed_at_ns from native capture time using a versioned clock map, preserve the source clock ID/epoch/ticks, mapping ID and uncertainty, and keep arrival_time_ns as transport diagnostics. For OIS-derived gaze, retain eye-camera frame references, per-eye calibration, transform/covariance, tracker state, model/checkpoint and preprocessing hashes. The exact exit criteria are recorded in 02_NEXT_NODE_SENSORIUM_ODE_CONTRACT_CLOSURE.md.

## 3. Evidence and hypothesis rails

The runtime maintains at least two linked but non-interchangeable rails.

**Evidence rail:** immutable observations or accepted measurement references with source, event time, acquisition settings, calibration, sample range, quality, uncertainty and artifact digest.

**Hypothesis rail:** decoded symbols, recognized events, task/world propositions, intent candidates and predictions, each linked to evidence, alternatives, inference stage, model/checkpoint hash, preprocessing hash, confidence calibration and expiry.

A context-conditioned reconstruction can be useful while remaining explicitly provisional. It may propose inserted or revised tokens, but it cannot edit the recorded source sample or silently convert a language prior into an observed word. A prediction may guide active sensing or scheduling but must not be presented as an observed outcome.

For any user-visible semantic output, the runtime should be able to answer:
- Which source events support it?
- Which parts were directly decoded?
- Which parts were inferred using context?
- Which parts are predicted?
- What alternatives or conflicts were retained?
- What calibration/model version was used?
- When does the output expire or require revalidation?

## 4. Interpretation services

### 4.1 NIRA

NIRA owns modality-specific neural/neuromotor reconstruction and its evidence qualification. EEG, EOG and sEMG are separate physical channels. Optical gaze is not EOG. A face/gesture encoder is not an EEG decoder. A silent-articulation EMG result must not be described as free-form imagined-speech decoding.

The system must support task-specific outputs such as motor/gesture state, phoneme or token hypotheses, kinematic trajectories and explicit NONE/ABSTAIN. It must report participant/session split, signal-only and context-assisted metrics separately, false activation/hour, calibration, temporal drift, latency and receiver/AFE provenance. The architecture remains useful if EEG is uninformative in wearable conditions; an EEG channel must demonstrate incremental held-out value before it becomes a required product dependency.

### 4.2 IIPE

IIPE combines qualified evidence and context into cross-engine interaction hypotheses. It may propose that a spoken phrase refers to an object under gaze, or that a gesture and task state jointly indicate an interaction candidate. It must preserve source independence, alternatives, temporal alignment and conflict. Gaze indicates attention or possible referent, not authorization. IIPE does not execute commands.

### 4.3 Sensor fusion

Fusion must be task- and time-window-specific. Late-arriving evidence can revise a provisional hypothesis if the task accepts revisions; it cannot silently mutate a committed action. If two sources conflict or their uncertainty intervals do not permit a meaningful comparison, the system records conflict and asks, defers or abstains. Fusion policy must specify whether independence is assumed; repeated transformations of one camera frame do not constitute independent sources.

## 5. Intent and task state

An intent record is versioned and evidence-linked. It should include principal/user scope, intent ID/version, task/capsule reference, source evidence IDs, hypothesis IDs and alternatives, inference stage, confidence calibration, uncertainty, expiry, user corrections, explicit commitment receipts, required capabilities, policy decision, action request, provider receipt and verified outcome references.

Intent persistence is not the same as a natural-language summary or embedding. Memory classes remain distinct:

| Memory class | Contents | Default policy |
|---|---|---|
| Sensor buffer | Short-lived raw frames, signals and audio windows | Bounded, device-local, modality-specific retention |
| Interaction working set | Active turn, unresolved references and short-lived hypotheses | Expires at task/session boundary unless promoted |
| Task memory | Task Capsule, progress, dependencies and evidence references | Portable under task and principal policy |
| Intent/commitment ledger | Versioned user intent, corrections, commitment and authority links | Durable, auditable and access-controlled |
| Episodic outcome memory | Attempted operation, provider, receipt and observed result | Append-only; corrections are new records |
| User-approved semantic memory | Stable preference or environment facts | Explicit scope, review/expiry and user control |
| Calibration/model memory | Model version, personalized parameters, calibration and drift | Separate from semantic memory; reversible and evaluation-gated |

## 6. Interaction compilation

The Interaction Compiler receives a task request with information demand, consequence, deadline, attention state, privacy ceiling, interruption ceiling and acceptable channels. Each channel advertises availability, reliability, information capacity, latency, energy, interruption cost, privacy exposure, confirmation ability and accessibility constraints.

Hard constraints are applied before ranking. A candidate that violates a hard privacy, consequence or deadline constraint is infeasible regardless of a favorable aggregate score. For feasible candidates, a declared cost may be minimized:

\[
J(c\mid r)=w_R(1-R_c)+w_L L_c+w_E E_c+w_I I_c+w_P P_c+w_C C_c,
\]

where reliability, latency, energy, interruption, privacy and cognitive cost are normalized against a declared task-specific scale. Weights and normalization are recorded and sensitivity-tested. This is a reference decision model, not a claim of optimality.

Outputs are limited to a declared set such as OBSERVE, RETRIEVE, PREPARE, PRESENT, ASK, DEFER and NO_OP. The compiler does not output a provider permit. High-consequence or irreversible operations require separate confirmation and authority handling.

## 7. Command authority, provider effects and reconciliation

The command path is deliberately distinct from the inference path.

A CommandRequest identifies:
- principal and task;
- operation and target scope;
- required capability and provider constraints;
- consequence/risk class and risk ceiling;
- request ID, nonce/idempotency key and expiry;
- evidence/hypothesis references and interaction plan;
- explicit user confirmation receipt if required.

CFR/CommandAuthority evaluates current identity, permission, capability, provider trust, target scope, local-only requirements, risk class, revocation and expiry. A model-produced text assertion such as “the user confirmed” is not a confirmation receipt. The confirmation must be bound to the exact request and originate from an allowed user-interaction channel.

An execution permit is short-lived and operation-scoped. The receiver/provider revalidates identity, scope, capability, expiry, nonce and idempotency immediately before the side effect. A provider result is correlated to the request. If the delivery or effect state is ambiguous, status becomes UNKNOWN. The runtime reconciles against provider state or an independent observer before retrying. A local journal and outbox support recovery, but do not create exactly-once semantics for arbitrary external systems. At-least-once delivery plus receiver idempotency and reconciliation is the realistic default.

## 8. Bounded ingress and overload

Sensorium is a bounded producer/consumer system. Each source declares whether it may drop, coalesce or downsample samples under pressure. The runtime may reject an expired event, return backpressure, or apply an explicitly configured sampling policy. It must not overwrite consumer-owned buffers or silently discard safety/control events.

HAA-0.3's IPP reference reserves capacity for CONTROL descriptors while bounding consecutive control grants when non-control work is eligible, avoiding unbounded strict-priority starvation. The current reference uses a default maximum control burst of two as a behavioural parameter, not as a product timing requirement. Hardware source-disable and watchdog remain independent of this scheduler.

## 9. Runtime state transitions

A high-level task/operation lifecycle may include:

1. IDLE / MONITORING
2. EVIDENCE_QUALIFIED
3. INTENT_CANDIDATE
4. DISAMBIGUATION_REQUIRED
5. INTENT_COMMITTED
6. PLAN_PREPARED
7. AWAITING_AUTHORITY
8. PERMITTED
9. DISPATCHED
10. VERIFYING
11. COMPLETED / FAILED / CANCELLED / EXPIRED / UNKNOWN

The lifecycle is not a single linear state machine for every sensor event; parallel tasks and provisional hypotheses coexist. The important property is that commitment, authority, dispatch and verification remain distinct state transitions.

## 10. Security, privacy and adversarial conditions

Threat cases include spoofed or replayed events, clock manipulation, stale calibration, model prompt injection, source compromise, provider substitution, expired confirmation, duplicate action delivery, cross-user task leakage, untrusted context and poisoned persistent memory.

Controls include source identity, monotonic sequence, event expiry, clock epoch, schema validation, protected payload references, capability scoping, request-bound confirmation, receiver-side permit verification, idempotency and audit. The architecture must also defend against accidental inference escalation: a low-quality observation cannot be “rescued” by high model confidence, and a high confidence prediction cannot bypass policy.

Raw physiological and environmental data must not be retained in general logs by default. Local-only routing must fail closed rather than silently dispatching remotely. Retention, deletion and user export must be defined per memory class.

## 11. Verification plan

| Test group | Fixture | Required output |
|---|---|---|
| Clock reset and drift | Synthetic and replayed source clocks | New epoch, explicit invalidation, no cross-epoch fusion |
| Stale and future events | Injected timestamps/expiry | Deterministic reject reason |
| Sequence gap and duplicates | Replay harness | Gap/duplicate outcome without double state update |
| Sensor quality | Saturation, contact loss, artifact, dropped samples | Degradation/abstention and reason |
| Context leakage | Shuffled/mismatched task context | No unsupported insertion; separate signal/context metrics |
| Source conflict | Deliberately disagreeing streams | Conflict retained; no false consensus |
| Permit misuse | Expired, wrong-scope, replayed or revoked permit | Receiver rejects before side effect |
| Outbox crash/replay | Kill/restart at delivery boundaries | UNKNOWN reconciliation and idempotent retry |
| Local-only routing | Remove local provider; remote provider remains available | Explicit failure, no implicit cloud fallback |
| Privacy | Raw biometric/voice artifact tracing | Retention/log policy enforced |

A user study is separate from software conformance. Participant consent, task risks, data governance, held-out splits and statistical analysis must be approved before execution.

## 12. Current implementation gaps

The v0.22 line contains a user-space Sensorium/command-runtime proposal and reference code, but platform drivers and hardware I/O are incomplete. Provider trust is an injected boundary, not a production cryptographic service. Authenticated IPC, trust rotation/revocation, receiver-side permit verification, durable outbox crash/replay integration, Task Capsule storage and full CFR/KSOI/Federation integration remain outstanding. The latest reviewed records do not claim hosted CI completion or device-level execution.

## References and source anchors

1. Lab Streaming Layer, “Time Synchronization,” documentation 1.13. https://labstreaminglayer.readthedocs.io/info/time_synchronization.html.
2. BrainFlow documentation, device-agnostic biosensor acquisition and processing API. https://brainflow.readthedocs.io/en/stable/.
3. NIST SP 800-207, Zero Trust Architecture. https://doi.org/10.6028/NIST.SP.800-207.
4. ORANTHRA, docs/61_OS_LAYER_SENSORIUM_AND_COMMAND_RUNTIME_v0.22.md; hardware/HAA-0.3/docs/interfaces/OPTICAL_PRESENTATION_ADMISSION_REFERENCE.md; hardware/HAA-0.3/docs/processor/IPP-05A_BOUNDED_CONTROL_PRECEDENCE.md.
5. ORANTHRA, docs/62_KERNELIZED_ECOSYSTEM_INTELLIGENCE_ARCHITECTURE_v0.1.md; docs/63_INTELLIGENCE_KERNEL_CONTRACT_AND_COMPOSITION_v0.1.md; docs/64_PERSISTENT_INTENT_MEMORY_AND_TASK_CONTINUITY_v0.1.md on the KEI branch.
6. NEXUS, nexus-os/NEXUS_OS_README.md and NEXUS-CORE-folder/Frontier_problems.md, main branch; historical lineage, not active specification.
