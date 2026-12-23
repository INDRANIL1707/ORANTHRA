# KEI Persistent Intent, Memory and Task Continuity v0.1

**Status:** proposed state model. No production personalization or longitudinal memory is implemented by this document.

## 1. The missing continuity object

ORANTHRA already has a Task Capsule for portable task progress and a RHWCC state for body, world, task, machine, uncertainty and policy. KEI adds the missing relation between the user's intention, the evolving task graph, its authorization/commitment state and its verified outcomes.

The assistant must not infer a fresh user instruction every time the user changes modality or device. A persistent intent record is therefore the stable identity that links:
- the first evidence that suggested the intention;
- direct user wording or confirmation;
- interpretation hypotheses and corrections;
- one or more Task Capsules;
- kernel graph invocations;
- permission/commitment receipts;
- device/provider requests and receipts;
- observed completion, failure or unresolved effects;
- user-approved memory and future adaptations.

Task Capsule remains the portable task object. The Intent Record is the continuity/commitment object that may link to one or more task capsules. They are related, not interchangeable.

## 2. Intent state model

Proposed states:

| State | Meaning | Permitted next transitions |
|---|---|---|
| CAPTURED | Evidence or an explicit user request has been associated with a new intent candidate | INTERPRETED, EXPIRED, DISMISSED |
| INTERPRETED | One or more hypotheses exist with alternatives and evidence links | CLARIFICATION_REQUIRED, COMMITTED, SUPERSEDED, EXPIRED |
| CLARIFICATION_REQUIRED | The task, target, scope or ambiguity is unresolved | INTERPRETED, COMMITTED, CANCELLED, EXPIRED |
| COMMITTED | User intent is explicit enough to create/continue a task; not blanket execution authority | PLANNED, PAUSED, CANCELLED, EXPIRED |
| PLANNED | A task and kernel graph exists | AUTHORIZATION_PENDING, PAUSED, CANCELLED, REPLANNED |
| AUTHORIZATION_PENDING | One or more concrete side effects require CFR policy/confirmation | AUTHORIZED, DENIED, PAUSED, CANCELLED, EXPIRED |
| AUTHORIZED | A request-bound permit exists for a bounded operation | EXECUTING, EXPIRED, REVOKED |
| EXECUTING | A provider operation has been dispatched | WAITING, OUTCOME_UNKNOWN, RESULT_REPORTED, CANCELLED |
| WAITING | External dependency or user input is pending | PLANNED, EXECUTING, CANCELLED, EXPIRED |
| OUTCOME_UNKNOWN | A side effect may have happened but evidence/receipt is incomplete | RECONCILING, RESULT_REPORTED, FAILED |
| RECONCILING | Runtime is querying evidence/receipt before retry or further action | RESULT_REPORTED, FAILED, OUTCOME_UNKNOWN |
| RESULT_REPORTED | A provider or kernel returned a result, not yet necessarily verified | VERIFIED, FAILED, RECONCILING |
| VERIFIED | Success criteria are supported by accepted outcome evidence | COMMITTED (new subtask), CLOSED |
| FAILED | The task failed or cannot be completed under current constraints | REPLANNED, CLOSED |
| PAUSED / CANCELLED / EXPIRED / CLOSED | Explicit terminal or suspended lifecycle states | Only controlled resume/reopen transitions |

A request can be committed while some operations still await separate permission. This prevents a high-level instruction such as “prepare the report” from authorizing every email, purchase, file deletion or external submission that a plan might contain.

## 3. Evidence-to-intent provenance

Each intent version stores:
- intent ID and version;
- principal/user scope;
- source event/evidence IDs;
- modality and source-device IDs;
- direct transcription/decoded signal references where permitted;
- hypothesis IDs, alternatives and inference stage;
- confidence, uncertainty, quality and expiry;
- task goal/success criteria/scope;
- user corrections and confirmation receipts;
- linked Task Capsule IDs;
- planned kernel graph IDs;
- policy/authorization request and receipt IDs;
- provider operation and outcome references;
- current status and reason for transition.

Do not store a single final natural-language summary as the only source of truth. It hides whether content was directly observed, inferred, supplied by context or predicted.

The existing RHWCC evidence/hypothesis distinction must remain intact. Neural, biometric and raw audio payloads should be protected references rather than copied into general memory by default.

## 4. Memory is not one vector database

Separate memory by function and authority:

| Memory class | Contents | Retention/authority |
|---|---|---|
| Sensor buffer | Short-lived raw samples, frames and audio windows | Device-local, bounded, modality policy; no default durable retention |
| Interaction working set | Current conversational context, unresolved references, active task window | Short-lived; expires at session/task boundary unless promoted |
| Task memory | Task Capsule, dependencies, checkpoints, evidence references, last verified result | Portable under task/user policy; versioned and auditable |
| Intent/commitment ledger | User intent versions, corrections, commitment and authorization links | Durable record with principal and retention policy |
| Episodic outcome memory | What operation was attempted, by which plan/provider, observed effect and confidence | Append-only provenance; corrections are new records |
| User-approved semantic memory | Durable preferences, stable environment/device facts and recurring workflows | Explicit source, confidence, scope, review/expiry and user control |
| Model/calibration state | Decoder calibration, personalized parameters, model version and drift indicators | Separate from semantic memory; bounded, reversible and evaluation-gated |

A single embedding store may help retrieval, but it must not replace these typed source records, permission boundaries, time validity and update semantics.

## 5. Memory-guided sensing and outcome-guided memory

KEI should close two feedback directions:

**Memory → sensing.** Existing task/intent context may guide which sensor or modality is activated next. The Active Transduction policy in sensing.py is the starting point, but expected information gain is currently a heuristic estimate, not measured mutual information. A sensor activation decision must account for uncertainty reduction, deadline, energy, privacy, availability and user policy.

**Action outcome → memory.** A task's outcome must be linked to the previous intent, plan, kernel versions, action request, authority decision and provider receipt. Only a verified or explicitly qualified outcome may update durable facts or user preferences. A model-generated post-hoc explanation is not evidence that an action occurred.

This design addresses a documented weakness in recent always-on personal intelligence research: the reverse path from Action to Memory and the use of Memory to guide future Sensing are identified as particularly difficult loop channels. ORANTHRA should treat them as first-class interfaces and test them directly.

## 6. Cross-device continuity

A Task Capsule is portable, but opaque process memory is not. On handoff:
1. identify the stable intent/task IDs;
2. serialize the task state, dependencies, evidence references, permission references and last verified result;
3. exclude raw buffers and private process state unless the destination policy explicitly allows them;
4. transfer a versioned snapshot with source/destination identity and integrity digest;
5. validate capability, locality, privacy, expiry and state version on the receiving device;
6. resume from the last verified checkpoint, not from an unverified assumption about in-flight side effects;
7. preserve unresolved/unknown status until reconciliation.

Concurrent device updates require a consistency rule. Start with versioned optimistic commits and explicit conflicts, not a premature global CRDT. Append-only evidence and receipts can merge by identity; task progress and user intent require a declared conflict resolution or user correction.

A device change, network reconnect or model replacement must not silently create a new intent. A genuinely changed objective or scope creates a new linked intent version.

## 7. User corrections and preference learning

A correction is itself a high-value event with source, time and scope. It may:
- revise a provisional interpretation;
- supersede a kernel result;
- modify a task goal/success criterion;
- revoke or narrow a commitment;
- propose a durable preference update.

Do not treat a one-off correction as a global preference automatically. Require scope and repetition or an explicit user request; retain source and confidence; provide expiry and rollback.

No uncontrolled self-modification. Model fine-tuning, policy evolution and durable memory promotion require bounded datasets, provenance, held-out evaluation, user controls and rollback. The system must keep a clean distinction between a local task update and a global change to future system behavior.

## 8. Continuity acceptance metrics

Measure:
- task-resume success after device handoff;
- time and interaction steps needed to resume;
- lost or duplicated task/evidence state;
- intent identity preservation under voice-to-gaze, voice-to-neural and eyewear-to-desktop transitions;
- false continuation and wrong-task attachment rate;
- correction propagation latency;
- outcome-attribution completeness;
- unresolved UNKNOWN side effects incorrectly retried;
- durable-memory precision, staleness and unwanted promotion;
- privacy/locality violations.

A memory retrieval benchmark alone does not validate ecosystem continuity. The acceptance task must include interruptions, multiple concurrent goals, modality switching, provider failure and a verifiable outcome.
## 9. Executable state-reference correspondence

src/oranthra/kei/intent.py implements a local, in-memory optimistic-CAS reference for stable intent identity, modality/device handoff, version history, goal correction, commitment, authorization, provider request/receipt and verified-outcome states. The current state version increments for every accepted state transition or evidence handoff. A corrected goal returns the active record to INTERPRETED and requires a new commitment path; the old receipt remains historical. The reference is not yet durable, distributed or connected to CFR/Task Capsule; restart and multi-device consistency are still open engineering work.
