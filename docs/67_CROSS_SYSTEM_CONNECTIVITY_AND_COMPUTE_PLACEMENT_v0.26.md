# ORANTHRA — Cross-System Connectivity and Compute Placement v0.26

**Document:** ORA-CONN-026  
**Status:** architecture and policy reference; no production transport or hardware timing claim.  
**Scope:** endpoint federation, link planes, event-time consistency, resource admission, R0/R1/R2/remote compute placement and task handoff.

## 1. Objective

Connectivity is not a cable choice or a generic message bus. It is the system contract that allows heterogeneous sensors, the eyewear visor, phone, desktop, workstation, appliances, robots and optional remote providers to exchange evidence, task state, compute work and verified outcomes without losing semantics, timing, privacy or authority.

ORANTHRA uses mature platform and network transports. It does not invent a universal transport protocol. Every transport is an adapter beneath the semantic contract.

## 2. Logical planes

| Plane | Payload | Service requirements | Must not carry |
|---|---|---|---|
| Control | discovery, capability negotiation, command request, cancellation, task operation, health state | small typed messages, authenticated, bounded, idempotency-aware | camera frames, raw biosignals, large tensors |
| Data | camera/audio/biosignal blocks, tensors, scene buffers, spatial maps, model payloads | high bandwidth, bounded queues, explicit ownership, integrity, backpressure | authority decisions disguised as payload |
| Event-time | clock mapping, epoch, source tick, timestamps, uncertainty, sequence, watermark and replay metadata | ordered per-source semantics, clock-map validity, late-data policy | fabricated receive-time replacement |
| Management | configuration, telemetry, diagnostics, firmware/software version and provider lifecycle | scoped access, audit, rate limits, version compatibility | implicit permission to observe or execute |

Trust and identity are cross-cutting admission requirements for every plane, not a substitute for plane separation.

**Power, reset and emergency-stop remain independent physical/safety paths.** The network fabric may report their state but cannot be the sole means of invoking them. They must not depend on the general control queue, host scheduler, remote provider or model inference.

## 3. Endpoint admission lifecycle

An endpoint moves through a typed lifecycle:

`DISCOVERED → DESCRIBED → IDENTITY_VERIFIED → CAPABILITY_NEGOTIATED → TIME_QUALIFIED → ADMITTED → DEGRADED / QUARANTINED → REVOKED`.

Admission requires:
- stable endpoint and owner-domain identity;
- host-supplied identity/attestation result with validity interval;
- protocol and semantic schema compatibility;
- explicit operation/capability declaration;
- privacy and data-class admission;
- payload size/rate and resource limits;
- heartbeat and health evidence;
- event-time quality where time-aligned tasks require it;
- revocation and expiry handling.

Discovery, BLE proximity, UWB range, Wi-Fi association or a device being paired do not grant authority.

The v0.26 `SystemFabric` accepts descriptors from the trust/provider adapter and requires live identity, fresh heartbeat and authenticated link properties. It does not itself implement certificate validation, TLS, key storage, attestation or revocation distribution.

## 4. Transport allocation

| Boundary | Candidate transport | Intended role |
|---|---|---|
| sensor ↔ MCU/SoC | SPI, I²C, ADC/DMA, MIPI CSI/DSI, board-specific high-speed links | acquisition, display and local control |
| local process ↔ process | shared memory, bounded ring, Unix-domain IPC, Binder/AIDL, named pipes | local data and control; use OS-specific adapter |
| visor ↔ phone | BLE | discovery, low-rate control/status, haptic and bounded feature summaries |
| visor ↔ nearby compute | Wi-Fi/local IP or USB-C | high-rate media/tensor transfer where measured power permits |
| phone ↔ workstation | USB-C, Wi-Fi, Ethernet | task and compute handoff, bulk data |
| stationary nodes | Ethernet and local fabric | high-throughput compute/data |
| lab acquisition | LSL/XDF and hardware triggers | research synchronization and raw capture, not assumed production transport |
| remote provider | authenticated QUIC/HTTP2/gRPC-class transport | asynchronous/permitted workloads; never a reflex or safety-critical dependency |

Transport selection is per endpoint, workload, payload size, power state, congestion and trust profile. Protocols are candidates; final selection requires endpoint-level tests and licensing/implementation review.

## 5. Stream descriptor and event-time integrity

Every stream block or payload reference carries:
- endpoint, device, sensor and stream identity;
- stream epoch and monotonically increasing sequence/sample index;
- source-native tick/time and clock domain;
- clock-map identifier, mapped monotonic event time and uncertainty;
- arrival time as a separate diagnostic;
- sample range, sample rate, channel map and SI units;
- calibration and configuration fingerprint;
- acquisition-quality reference and explicit gap/artifact state;
- privacy/data-class label, retention scope and payload digest/reference;
- expiry, correlation and causal predecessor references where applicable.

A stream epoch changes on clock reset, source restart or invalidated mapping. Sequence gaps, duplicates, late packets and sample discontinuity are observable results, not implicit interpolation. Interpolation is a named transform with its own method, uncertainty and provenance.

For cross-device fusion, mapped clock uncertainty and expected motion-induced error must fit the task's explicit bound. Arrival-time alignment is not accepted as a substitute for capture-time alignment.

## 6. Queueing, control precedence and overload

Bulk payloads must not exhaust the control path. The candidate IPP reference separates bounded control and payload descriptors and reserves capacity for cancellation, reset/fault receipts and critical control.

Strict unbounded priority can starve capture, rendering or signal service during a sustained control/fault storm. Use a bounded control burst parameter and ensure an eligible non-control descriptor receives a scheduling opportunity after at most that configured burst. The actual bound must be derived from fault/service analysis and verified in the hardware implementation.

All queues are bounded. Producers receive backpressure or a declared modality-specific degradation instruction. Consumer-owned descriptors are never overwritten. Hardware source-disable remains outside this software queue and arbiter.

## 7. Cross-system payload strategy

Prefer the narrowest safe representation:
1. local reference or shared-memory buffer when producer and consumer share a host;
2. DMA-backed buffer with explicit owner, lifetime and fence semantics when hardware shares an addressable path;
3. compressed feature or semantic summary when it preserves the target task and evidence;
4. authenticated media/tensor stream for cross-device high-rate data;
5. object-store/reference transfer for long-lived asynchronous assets.

Do not serialize raw payloads through control RPC. Do not assume a shared pointer is portable across processes, devices or ISAs. A payload reference is meaningful only with storage owner, access scope, lifetime, digest, format/schema and revocation rules.

## 8. Resource reservoirs and compute tiers

| Tier | Role | Preferred workloads | Constraints |
|---|---|---|---|
| R0 — personal/pocket/device | capture, low-latency inference, local intent checks, immediate fallback and privacy-preserving state | signal quality, fast NIRA heads, local spatial stabilization, local command preparation | battery, thermal, memory and limited accelerator throughput |
| R1 — nearby/portable | phone/neckband/portable compute | multimodal fusion, moderate perception, cached models, local task orchestration | wireless power, link congestion, portability and thermal limits |
| R2 — stationary | desktop/workstation/local server | large models, scene reconstruction, dense rendering, complex task graphs, dataset preparation | availability, user-domain security, data transfer and compute contention |
| Remote — optional | approved remote compute | offline training, large batch analysis and explicitly permitted non-critical tasks | explicit data permission, privacy, WAN latency, provider trust, cost and revocation |

R0/R1/R2 are resource roles, not fixed product form factors. An endpoint may expose several resource profiles. Remote is an explicit extension, never the automatic fallback for a failed local placement.

## 9. Workload contract

Every schedulable kernel invocation declares:
- stable workload and logical kernel IDs/version;
- source endpoint and owner domain;
- required capabilities and ABI/schema versions;
- input/output payload size and storage references;
- privacy class, locality and explicit remote consent reference if applicable;
- effect class (pure, propose state delta, propose intent, request authorization);
- deadline, evidence freshness and cancellation semantics;
- memory, compute, bandwidth, power and thermal demand;
- runtime/energy profile and evidence class;
- checkpoint/restart semantics and idempotency behavior.

No model is permitted to write its own capability, risk level, privacy class, resource budget or placement policy into a workload request. Those fields are bound by reviewed runtime contracts.

## 10. End-to-end placement model

Placement evaluates the complete path, not just accelerator inference time.

[
T_{e2e,p95}=T_{queue,p95}+T_{encode}+T_{up,p95}+T_{compute,p95}
+T_{down,p95}+T_{decode}+T_{verify}.
]

[
E_{total}=E_{compute}+E_{tx}+E_{rx}+E_{memory}+E_{conversion}+E_{recovery}.
]

A placement candidate must satisfy policy and resource constraints:

[
T_{e2e,p95}leq D_{remaining}, qquad
M_{peak}leq M_{free},
]

[
E_{total}leq E_{budget}, qquad
P_{average/peak}leq P_{headroom},
]

plus thermal headroom, current provider availability, privacy clearance, live trust, route availability and workload capability.

The decision score ranks only already-feasible candidates. The reference broker uses normalized latency, energy, memory pressure, locality and estimate-evidence terms. These are engineering preferences, not a mathematical proof of globally optimal placement. Weights must be tuned against measured task outcomes and energy, not chosen to make remote compute appear superior.

A hard real-time deadline may not be admitted using an ASSUMED execution profile. A PROFILED estimate is distinct from a direct MEASURED run and retains its evidence class. If the execution profile is not sufficiently characterized, the result is PROVISIONAL or rejected according to the workload contract.

## 11. Offload rules by workload class

| Workload | Preferred placement | Remote policy |
|---|---|---|
| capture, cancellation, hardware safety, display stabilization | device-local R0 | forbidden as a dependency |
| rapid BCI signal-quality and immediate null/abstain | R0, optional R1 assist | raw signal stays local by default |
| interactive intent fusion | R0/R1, R2 if measured deadline and data scope permit | explicit consent and fallback required |
| large scene reconstruction / non-critical perception | R1/R2 | possible for permitted derived data |
| long-running task planning | R1/R2 with Task Capsule checkpoints | possible only within owner/privacy policy |
| dataset training and offline evaluation | R2 or explicit remote GPU | dataset license, consent, retention and access must permit it |
| physical actuation or irreversible operation | local authority and receiver-side checks | model placement never authorizes the effect |

## 12. Locality, data minimization and no silent escalation

Raw neural, ocular and intimate biosignals are local-first. A remote route requires an explicit, scoped permission reference and secure link admission. The permission must state which data class and task are allowed. A general user account or cloud login is not sufficient.

For a local-only or owner-only workload, loss of a local route returns a visible no-feasible-target result. The runtime does not silently widen locality, serialize an unapproved raw stream or select a remote provider.

Data reduction must preserve task semantics. If a remote kernel receives derived features instead of raw waveforms, the transform identity, evidence references and information loss/uncertainty must accompany the derived payload.

## 13. Task handoff and checkpoint semantics

Cross-device task handoff transfers a versioned Task Capsule and explicitly portable references/checkpoints. It does not migrate arbitrary process memory.

A provider's portability declaration must state:
- suspend/resume/reconstruct/migrate support;
- state schema and version;
- checkpoint content and compatibility;
- external resources or leases that cannot move;
- outstanding operations and idempotency keys;
- last verified outcome and unresolved operations;
- revocation, expiry and cancellation semantics.

A stateful KEI task remains a persistent process whose individual activations produce finite DAGs. Each DAG has a named state snapshot, expiry and cancellation path.

## 14. Federation lifecycle and recovery

Endpoint failure, network partition and lost receipts must be explicit state transitions. Control-plane requests use idempotency keys; provider side effects are at-least-once unless the receiver proves stronger semantics. A timeout after send is not proof of failure. Reconcile by request identity and provider receipt before retrying a non-idempotent action.

On link degradation:
- stop admitting new work that violates link or freshness limits;
- preserve source evidence and pending state locally where permitted;
- cancel or checkpoint work only according to declared provider semantics;
- retry only idempotent or reconciled operations;
- re-evaluate placement against current profiles;
- never convert UNKNOWN outcome into COMPLETED without independent evidence.

## 15. Reference implementation in this increment

- `src/oranthra/system_fabric.py`: endpoint/link descriptors, plane-specific route planning, trust/heartbeat/link freshness checks, bounded payload admission and route metrics.
- `src/oranthra/placement.py`: runtime profiles, provider resource snapshots, locality/privacy gates, upload and return route checks, p95 deadline/energy/resource checks and placement proposal.
- `tests/test_system_fabric.py`: directed route selection, local route, insecure link rejection and power/safety non-routability.
- `tests/test_placement.py`: local measured proposal, hard-deadline rejection of assumed profiles and explicit remote-consent gate.

The modules are policy references. They do not open network sockets, transfer payloads, implement cryptography, reserve device memory, invoke KSOI dispatch or execute a kernel. Production transport and scheduler adapters remain separate integration work.

## 16. Quantitative validation programme

Measure by endpoint pair, plane, direction, payload size and thermal/power corner:
- p50/p95/p99 one-way and round-trip latency;
- effective throughput and goodput;
- packet loss, reorder, duplicate and retry rate;
- timestamp offset, drift and uncertainty;
- energy per transferred byte and per accepted task;
- queue occupancy, control burst and fairness;
- thermal impact and sustained throughput;
- secure-session setup, renewal and revocation latency;
- checkpoint, restart, idempotent replay and outcome reconciliation.

Report the complete task boundary, including serialization, host queue, memory copy, accelerator conversion, calibration, scheduling and verification. A fast accelerator kernel is not a system result when transport and host overhead erase its advantage.

## 17. Acceptance gates

1. Contract/schema validation and deterministic route tests.
2. Two-process local IPC with bounded queues, cancellation and replay.
3. Phone/desktop or wearable/phone bridge with identity and capability negotiation.
4. End-to-end clock-map verification using hardware or common-event references.
5. Upload/return path and compute-placement measurements at R0/R1/R2.
6. Local-only and remote-consent fault tests; no silent escalation.
7. Task Capsule suspend/reconstruct and provider-loss recovery.
8. Signed/receiver-verified production permit integration and independent side-effect reconciliation.

No hardware timing, secure transport implementation or resource reservation pass is claimed in v0.26.
