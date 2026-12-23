# KEI Intelligence-Kernel Contract and Composition Semantics v0.1

**Status:** formalization proposal. The schema is a contract draft, not yet a machine-checked type system or production runtime.

## 1. Why “kernel” requires a strict definition

The word kernel is overloaded. In this programme it does not mean:
- the operating-system kernel;
- a CUDA/OpenCL compute kernel;
- an autonomous agent with an independent identity and unrestricted tools;
- a workflow node whose only contract is arbitrary JSON input/output;
- a robot skill arbitrator such as the Skill Kernel in TypeGo.

A KEI kernel is a **logical, typed, bounded computational operator** whose purpose is to transform or inspect evidence/task state and return a result under explicit temporal, resource, provenance, privacy and effect constraints.

A kernel may be implemented by a model or service. That implementation is not the logical kernel definition. A replacement implementation must satisfy the same logical input/output and evidence contracts, or declare a new compatible version.

## 2. Definition

Let a kernel definition be

\[
K=(id,v,\tau_{in},\tau_{out},S,R,\Delta,E,\Pi,\Theta,F,I),
\]

where:

- \(id,v\): logical kernel identity and contract version;
- \(\tau_{in},\tau_{out}\): input and output semantic types, including units, time and frame domains;
- \(S\): state scope and declared read/write set;
- \(R\): resource demand and placement constraints;
- \(\Delta\): deadline, freshness and temporal validity contract;
- \(E\): evidence/provenance/uncertainty policy;
- \(\Pi\): privacy, locality and retention policy;
- \(\Theta\): effect class and authority requirements;
- \(F\): abstention, failure, cancellation and recovery semantics;
- \(I\): implementation identity, version and artifact provenance.

A kernel invocation is not the definition. It is

\[
\kappa=(invocation\_id,K,input\_refs,state\_snapshot,budget,expiry).
\]

A kernel result is

\[
Y=(status,value,evidence\_refs,uncertainty,state\_delta,valid\_until,provenance).
\]

The result is immutable once emitted. A later correction creates a new result linked by supersession; it does not rewrite the prior evidence.

## 3. Effect classes

Use four effect classes initially:

| Effect class | Permitted behavior | Forbidden behavior |
|---|---|---|
| PURE | Compute from declared input and snapshot; no external writes | Persistent/global state mutation |
| PROPOSE_STATE_DELTA | Return a typed proposed update against a state version | Commit without state-manager validation |
| PROPOSE_INTENT | Create/modify a provisional intent or plan hypothesis | Mark user intent committed without the required user event/receipt |
| REQUEST_AUTHORIZATION | Submit a specific operation to CFR/authority | Mint permit, bypass confirmation or execute provider effect |

No KEI kernel has a “direct external side effect” effect class. Device effects remain in the existing command runtime and provider adapters. A graph can request authorization, but it cannot convert a proposal into permission by composing additional kernels.

## 4. Kernel kinds

Initial registry labels: evidence, context, hypothesis, planning, presentation, outcome and adaptation. Labels support discovery and policy; they do not imply separate implementation classes.

A voice-transcription implementation is an AIE capability, not necessarily a KEI kernel. An NIRA decoder may be exposed through an evidence/hypothesis adapter. The task compiler may compose several kernels. A provider capability is an executable endpoint, not automatically an intelligence kernel.

## 5. Composition rules

A graph \(G_K=(V,E)\) is valid only when all of the following hold:

1. **Type compatibility:** for every edge \(i\rightarrow j\), the producer output type is accepted by the consumer input type. Incompatible units, coordinate frames, clock domains or semantic labels require an explicit adapter with its own cost and uncertainty.
2. **Temporal compatibility:** the consumer receives an input that remains within its maximum age, skew and expiry requirements. Event time and receive time are not interchangeable.
3. **Evidence preservation:** the output retains evidence references and labels direct, derived, context-conditioned and predicted stages. A source digest proves content identity, not truth.
4. **Privacy non-escalation:** composing two kernels cannot widen access, retention or remote placement beyond the applicable data and user policies.
5. **Effect non-escalation:** composition cannot grant an effect that no node is individually permitted to request. CFR independently evaluates each actual command.
6. **Resource feasibility:** all nodes fit the declared resource budget after transfer, queue, memory, scheduling and reserved headroom costs. A graph that omits a required domain is partial, not feasible.
7. **State conflict handling:** two kernels cannot commit writes to the same state key/version without a declared merge function or a conflict outcome.
8. **Failure propagation:** abstention, invalid input, expiry, trust failure or missing evidence propagates to dependent nodes. A planner cannot convert a failed upstream hypothesis into a fact.
9. **Cancellation:** cancellation propagates to descendants and outstanding provider requests. A completed external effect still requires reconciliation.
10. **Reproducibility:** every invocation records kernel version, model/provider identity, input references, configuration, resource/placement decision and output provenance.

A graph is a plan, not proof that the plan was executed or that its requested outcome occurred.

## 6. DAG per invocation; persistent process across invocations

For one bounded plan segment, use a directed acyclic graph. This gives a finite execution order and makes dependency and critical-path review tractable.

A persistent task is not an infinite cyclic graph. It is a stateful process that reacts to new evidence, outcome receipts, deadlines and user corrections. Each activation produces a finite graph against a named state snapshot; the process checkpoints its state and awaits the next event.

This separation avoids hidden unbounded recursion and makes cancellation, replay and state migration explicit.

## 7. Concurrency and state commits

A kernel reads a versioned snapshot and returns a proposed delta:

\[
\delta=(read\_set,write\_set,base\_version,proposed\_values,provenance).
\]

The state manager commits only if the base version and read dependencies are still valid. Otherwise it returns a conflict, requests recomputation or applies a specifically defined merge rule. Last-writer-wins is not a universal merge rule, especially for user intent, permission, spatial frame, calibration and action outcome state.

For concurrent kernels, distinguish:
- independent reads;
- commutative updates;
- append-only records;
- exclusive mutable state;
- provider side effects.

Only the first three are candidates for parallel commit without extra serialization.

## 8. Scheduling and placement

KSOI remains the scheduling implementation boundary. KEI provides a richer logical workload descriptor:
- deadline class and expiry;
- evidence freshness;
- criticality and optionality;
- CPU/GPU/NPU/DSP estimate and confidence class;
- memory and bandwidth demand;
- model/provider availability;
- input/output data locality;
- privacy and local-only requirement;
- thermal/power corner and recovery reserve.

An estimate labelled ASSUMED or SIMULATED cannot be treated as a hard bound. A kernel can be placed remotely only if the data-class and user policy permit it. If remote placement fails, local fallback must be explicit; no silent cloud escalation.

## 9. Lifecycle and result states

Kernel invocation lifecycle:

~~~text
DECLARED -> VALIDATED -> READY -> RESERVED -> RUNNING
                     -> REJECTED       -> OUTPUT_VALIDATED
                                         -> COMMIT_PROPOSED
                                         -> COMMITTED
                                         -> SUCCEEDED
Other terminal/non-success states: ABSTAINED, EXPIRED, CANCELLED,
FAILED, CONFLICT, RECONCILIATION_REQUIRED.
~~~

SUCCEEDED refers only to completion of the kernel's declared computation. It does not mean the user's overall task succeeded.

For external actions, preserve the separate state path:
REQUESTED -> AUTHORIZED -> SENT -> ACKNOWLEDGED -> OBSERVED/VERIFIED.
A lost receipt after possible side effect becomes UNKNOWN and must be reconciled.

## 10. Formal obligations for a useful kernel

A future implementation should provide:
- schema/type conformance;
- no undeclared state writes;
- evidence reference closure;
- output validity and expiry checks;
- resource and privacy contract enforcement;
- deterministic graph validation;
- bounded cancellation;
- state-version conflict detection;
- safe abstention when required inputs are absent;
- property-based tests for adversarial malformed and stale inputs.

Possible machine-check targets: DAG acyclicity, no direct effect edge, no authority-escalation transition, read/write conflict detection, task-identity preservation under modality handoff, and event-time freshness invariants.

## 11. What would make this abstraction useful?

KEI kernelization is not justified by having small functions. The abstraction is useful only if it provides measurable gains in at least:
- replacing a model/provider without changing task semantics;
- composing capabilities across devices under resource/privacy constraints;
- preserving user intent and evidence across handoff/interruption;
- predicting and recovering from partial kernel/provider failure;
- auditing the path from input evidence to verified task outcome.

If a simpler typed workflow/Task Capsule runtime achieves the same results with lower complexity, the kernel terminology and abstraction should be reduced or rejected.
## 12. Executable contract correspondence

The first reference implementation is in src/oranthra/kei/contracts.py and src/oranthra/kei/graph.py; machine-readable contracts are schemas/intelligence_kernel_v1.schema.json and schemas/kei_execution_graph_v1.schema.json. Incompatible unit/frame/time/semantic ports require an explicit adapter kernel node. Privacy declassification requires an explicit review reference. Mutable state writes are rejected when they are unordered, unless both are explicitly append-only. The implementation is deliberately non-executing: it validates a proposed graph but cannot invoke a device/provider or issue permission.
