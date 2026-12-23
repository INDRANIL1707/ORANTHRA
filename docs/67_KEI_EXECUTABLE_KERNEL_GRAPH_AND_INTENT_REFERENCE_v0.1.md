# KEI-0.1 Executable Kernel-Graph and Persistent-Intent Reference

**Status:** CPU reference model and local regression package; submitted for architecture review.  
**Evidence class:** local software unit tests and JSON Schema validation only.  
**Not claimed:** production runtime, durable distributed store, trained intelligence model, OS scheduler, hard real-time proof, hardware result or user study.

## 1. Purpose of the first executable slice

The first useful KEI prototype should not be an LLM agent calling two tools. That would demonstrate orchestration syntax, not the architecture's central proposition. The first executable boundary is the semantic and state discipline that makes model/provider replacement and cross-device continuity safe and inspectable.

This increment therefore implements three connected reference objects:

1. **Kernel contract:** semantic ports, privacy, evidence, state scope, commit semantics, temporal validity, resource estimates, locality, retention, failure policy and implementation provenance.
2. **Finite kernel graph:** typed invocation nodes and data/control edges, with deterministic DAG validation, effect/privacy ceilings and concurrent state-writer checks.
3. **Persistent intent ledger:** stable intent identity, versioned evidence and modality/device handoffs, user corrections, task/authorization/provider references and the distinction between reported and verified outcomes.

The reference is intentionally model-independent. An existing IIPE/NIRA hypothesis, deterministic algorithm, future language model or device capability may be wrapped as an implementation of a logical kernel contract. The reference does not itself infer arbitrary user intent.

## 2. Package and public API

Package: src/oranthra/kei/

| Module | Main types/functions | Responsibility |
|---|---|---|
| contracts.py | KernelContract, PortContract, ResourceProfile, TemporalContract, effect/privacy/evidence and policy enums | Typed logical definition of a bounded kernel |
| graph.py | KernelNode, KernelEdge, KernelGraph, GraphValidation, transition_invocation | Validation of one finite graph segment and invocation lifecycle |
| intent.py | IntentRecord, IntentEvent, IntentLedger, IntentStatus, IntentAuthorityState | In-memory optimistic-CAS intent continuity and audit reference |
| __init__.py | Stable package exports | Public reference API |

The code deliberately does not provide an execute() method that can perform external effects. Graph validation is separated from execution, and command authority remains in CFR/provider boundaries.

## 3. Kernel-contract semantics

A PortContract identifies a semantic type, unit, time domain, privacy class, optional coordinate frame and evidence requirement. A direct data edge is accepted only when these agree. A metres-to-centimetres, sensor-clock-to-reference-clock or coordinate-frame transformation must be represented by a real adapter kernel node with its own input/output contracts. A free-form adapter label cannot waive a type mismatch.

A KernelContract has:
- stable kernel_id and semantic version;
- functional kind;
- input and output ports;
- explicit state read/write sets and commit mode;
- one effect class;
- maximum data privacy class and optional reviewed declassification reference;
- deadline/freshness/output-TTL contract;
- evidence-labelled CPU/GPU/NPU/DSP, memory, network, power and placement estimates;
- provenance, locality and retention policies;
- invalid-input, timeout, dependency, cancellation and retry policies;
- implementation kind/version and artifact provenance.

The effect classes are deliberately restrictive:

| Effect | Contract behavior |
|---|---|
| PURE | Reads declared inputs and returns output; no state writes |
| PROPOSE_STATE_DELTA | Returns a proposed write set for an independent state manager to commit |
| PROPOSE_INTENT | Proposes an intent/task change; does not commit user intent on its own |
| REQUEST_AUTHORIZATION | Requests a specific CFR decision; cannot create a permit or invoke a provider |

There is no direct external-side-effect class. A composite graph cannot amplify authority by adding nodes. Each side effect must pass the existing authority boundary for the concrete request.

Privacy is non-escalating by default. If a kernel consumes a more sensitive input and emits a lower-sensitivity output, it must carry an explicit declassification review reference. This is a policy/provenance hook, not a claim that declassification is inherently safe.

Resource estimates are planning inputs. MEASURED is not automatically a WCET; the measurement design must establish a worst-case bound before it is used as one. ASSUMED and SIMULATED resource values remain labelled as such.

## 4. Finite graph validation

A persistent task is not represented as an infinite cyclic graph. Each activation builds a finite DAG against a named state snapshot; the persistent intent/task process checkpoints and waits for the next event.

KernelGraph.validate() checks:
1. non-empty and unique invocation identity;
2. dependency and edge endpoint existence;
3. finite acyclic dependency structure and deterministic topological order;
4. typed data-port compatibility, including unit, time-domain, coordinate frame, privacy and evidence constraints;
5. graph-level effect and privacy ceilings;
6. conflicting writes to shared mutable state;
7. duplicate edges and invalid data-edge port declarations.

Two unordered nodes that write the same mutable state key are rejected unless both writes are explicitly append-only. Otherwise, ordering must be represented in the graph so that the state manager can apply versioned compare-and-swap semantics. This is a conservative reference rule, not a general concurrency theorem.

An adapter is a graph node, not an annotation that suppresses validation. A real adapter can itself be measured, simulated or assumed, and its conversion error/uncertainty must be represented in its contract.

The invocation lifecycle separates declaration, validation, readiness, reservation, execution, output validation, proposed commit, commit and success. A running invocation cannot jump straight to success without output validation; possible external effects with missing receipts enter reconciliation rather than being silently retried.

## 5. Persistent intent and Task Capsule relation

IntentRecord is the continuity/commitment object, not a replacement for the existing Task Capsule. The record carries stable intent_id, version, state version, principal, goal, source evidence, modality/device history, corrections, Task Capsule references, commitment receipts, authorization references, provider request/receipt/result references and verified outcome references.

The reference IntentLedger supports:
- initial capture from one evidence event;
- additional modality/device evidence under the same intent identity;
- optimistic version checks against concurrent writers;
- user goal correction as a new interpreted version that requires a fresh commitment path;
- explicit commitment receipt before COMMITTED;
- CFR authorization receipt before AUTHORIZED;
- provider request identity before EXECUTING;
- an OUTCOME_UNKNOWN state when a possible side effect lacks a receipt;
- reconciliation before declaring an unknown effect failed;
- provider result and independently observed outcome references before verified closure;
- immutable-in-process version history and append-only event references.

A modality handoff changes evidence, modality and device history but does not create a new intent ID. A goal correction increments the intent/state version, retains the prior event history and returns the current version to INTERPRETED; the old commitment is historical evidence, not blanket authorization for the corrected goal.

### Important storage limitation

The current ledger is an **in-memory reference implementation**. It does not yet survive process restart, coordinate multiple devices or provide cryptographic event storage. The existing DurableJournal/DurableOutbox and provider receipt machinery are the intended integration points, but a durable adapter, replay protocol and multi-device conflict protocol are not implemented by this increment. No persistence or exactly-once execution guarantee is claimed.

## 6. Local verification

The focused package contains 37 unit/schema tests across:
- effect and state-write constraints;
- privacy declassification and privacy ceilings;
- semantic port/unit/frame/time compatibility;
- explicit adapter-node composition;
- graph dependency/cycle detection;
- effect/privacy graph ceilings;
- ordered versus unordered shared-state writers;
- invocation lifecycle and reconciliation;
- stable intent identity across modality/device handoff;
- compare-and-swap versioning and duplicate-event handling;
- goal correction and new commitment requirement;
- authorization receipts, provider requests, OUTCOME_UNKNOWN and verified outcomes;
- expiry and denied authorization;
- JSON Schema Draft 2020-12 meta-schema and positive/negative contract fixtures.

**Observed local result:** 37 tests passed with Python 3.13.5 and jsonschema 4.26.0. The Python files also parsed using Python 3.10 grammar (ast.parse(feature_version=(3, 10))). These are local authoring-environment results only. GitHub Actions and the full repository test suite were not run.

## 7. What this does not yet prove or implement

- No learned model, model routing, language model, neural decoder or speech recognizer is added.
- No autonomous kernel execution engine, model serving runtime, device broker or multi-device process migration is added.
- No direct adapter to Task Capsule, RHWCC ledger, CFR, KSOI, Federation or Sensorium is wired yet; the reference IDs are integration points, not live joins.
- No resource reservation algorithm, GPU/NPU/DSP scheduling, queue model, burst/response-time analysis or thermal admission is provided.
- No optical scene, Blender/Isaac model or physical simulation is run by this package.
- No proof of novelty, general intelligence, reduced latency, lower energy, greater task success or user benefit is asserted.

The next architectural increment should adapt this reference to the existing Task Capsule and CFR contracts, then define a minimal model-independent kernel registry and graph planner. Only after those interfaces are coherent should an LLM or other learned model be attached as a replaceable kernel implementation.
