# ORANTHRA v0.27 — Main Compute Puck and Federated Compute Fabric

**Architecture record:** ORA-COMPUTE-FABRIC-027  
**Status:** implementation contract/reference coordinator; hardware, provider, secure-boot, clock-sync and transport adapters remain platform work.  
**Extends:** OS v0.26 System Fabric and ComputePlacementBroker.  
**Does not supersede:** ORANTHRA eyewear visor, OIS/SIE/NIRA/GIE, HAA optical presentation, CFR authority, RT-JEPA–WSM or the existing R0/R1/R2/REMOTE tiers.

## 1. The compute puck is a first-class peer

The main compute puck is the local compute anchor for the spatial environment. It is not merely a battery, a wireless relay or an external accelerator. It is a complete compute-fabric endpoint with its own identity, operating system adapter, processor engines, memory domains, thermal/power telemetry, model residency, task runtime and secure data ingress.

The puck should normally host the low-latency fusion and predictive workload that benefits from proximity to the human and the visor:

- multimodal feature fusion and the live RT-JEPA–WSM state;
- low-latency intent/context interpretation and task continuity;
- policy-aware placement proposals and local provider orchestration;
- permitted personalized model state and local secure feature processing;
- the local event-time/clock federation for connected sensors.

It must not become a universal authority or a single point of failure. The session lease decides who currently owns an interactive session. CFR decides whether an operation is authorized. The puck can coordinate and execute permitted computation, but it cannot grant itself new authority because it is the most central node.

The visor remains an independent edge endpoint. It retains sensor acquisition, local tracking, optical presentation/scanout and the fallback needed to preserve a minimal safe experience if the puck disappears. A phone is a peer and optional gateway, not a mandatory relay. A workstation is a higher-capacity peer for heavy workloads, not the owner of the user's spatial session by default.

## 2. Logical peer arrangement

```text
                 Human / environment
          gaze · neural · gesture · voice
                         |
               +---------+---------+
               |                   |
        +------+-------+     +-----+------+
        | Eyewear visor|<--->| Compute puck|
        | OIS / SIE    |     | Local fusion|
        | ODE / scanout|     | RT-JEPA/WSM |
        | eye + IMU    |     | local memory|
        +------+-------+     +-----+------+
               |                   |
               |             +-----+------+
               +------------>| Phone      |
                             | optional    |
                             | gateway     |
                             +-----+------+
                                   |
                             +-----+------+
                             | Workstation|
                             | large model |
                             | simulation  |
                             +------------+
                                   |
                           approved remote jobs
```

This is a service topology, not a physical chain. The fabric is a directed graph. Visor-to-puck sensor data and puck-to-visor presentation data need independently measured, bidirectional routes. The phone may have a direct route to either endpoint. A workstation may be reached over Wi-Fi or Ethernet. A missing phone must not break visor↔puck operation.

## 3. Separation of responsibility

| Subsystem | Primary location | Responsibilities | Must remain independent of |
|---|---|---|---|
| OIS / SIE capture | Visor | Eye/gaze capture, optical/world observation, target evidence, source timestamps and quality | Remote model latency |
| ODE presentation | Visor | Frame scheduling, display/optical calibration, local scanout and safe hide/reflow | Puck availability for its last safe display state |
| NIRA acquisition | Sensor-side engine; preferably local secure processing | Neural signal acquisition, quality/artifact detection, calibration and derived feature emission | Unapproved raw-signal export |
| GIE / somatic / gesture | Visor or nearby sensor endpoint | Gesture and somatic evidence with event time and user-input provenance | Context prediction masquerading as a physical activation |
| Multimodal fusion | Main compute puck by default | Causal alignment, quality-aware fusion, RT-JEPA–WSM recurrent state and candidate rollouts | One transport route or a single sensor |
| Interaction/authority | OS/CFR across current session owner | Intent, target and activation separation; request-bound confirmation; capability authority | Model confidence and compute-placement decisions |
| Heavy model/scene jobs | Workstation R2 | Larger inference, scene reconstruction, simulation and batch processing | Ownership of the live user session |
| WAN/compatibility gateway | Phone (optional) | OS adapters, external network and portable compute | Required path for local visor/puck loop |

The exact engine location depends on the physical product architecture. A neural front-end can exist in the visor, puck or an attached sensor module; its acquisition and privacy contract must remain stable even if the hardware location changes.

## 4. The visor–puck interconnect is multiple contracts

Do not describe this as one generic “wireless connection.” The local interlink has three required paths:

1. **Control:** pairing/session negotiation, commands, cancellation, health, capability updates, task handoff and receipts.
2. **Data:** camera/eye/IMU/gesture/derived neural features in the visor-to-puck direction; scene/overlay/geometry and presentation resources in the puck-to-visor direction.
3. **Event-time:** source clock mapping, timestamp uncertainty, stream epoch and causal watermarks in both directions.

The v0.27 binding contract checks both directions for all three planes. The high-rate data plane is required to be a direct measured link by default. A multi-hop fallback can be admitted only under a separately declared policy and measured latency/bandwidth budget.

Candidate transports are USB-C for a wired/tethered product, Wi-Fi Direct or local Wi-Fi for high-rate wireless, and BLE for discovery/bootstrap/low-rate management. Transport support must be declared by both endpoint profiles. Actual transport opening, encryption and OS-specific peer credentials live in platform adapters.

Power is a distinct physical contract. USB-C data, USB Power Delivery, battery charging and a radio route are not interchangeable. The binding stores the declared power mode; it does not assume that the network link powers the visor or that data-link health proves power-delivery health.

## 5. Compute-fabric node contract

A NodeDescriptor answers: is this endpoint identity-verified, alive, in the correct owner domain, and reachable?

A ComputeNodeProfile answers: what hardware execution resources does it actually expose?

Each profile records:

- semantic node role and configuration epoch;
- accelerator instances: CPU, GPU, NPU, DSP, ISP, FPGA and (where actually supported) an optical engine;
- supported kernels, capabilities, precisions, runtime/ABI and maximum tensor size per engine;
- memory pools: system-unified, host DRAM, device-local, pinned/shared, secure and optical buffers;
- each memory pool's capacity/free amount, privacy ceiling, secure property, zero-copy/DMA import support and freshness;
- secure boot/execution state, local sensor ingress, local fallback capabilities;
- power mode, available power headroom, thermal headroom and profile expiry.

Do not infer capability from a chip marketing name. “NPU available” is not enough. The engine must support the kernel, precision, runtime, tensor dimensions and memory path used by the stage. A model may be in system RAM while not resident on the NPU. A tensor may be addressable by the CPU but not importable by a GPU/DSP without a copy. The scheduler therefore reasons about concrete engine and memory-domain instances.

## 6. Model residency and memory ownership

Model residency is versioned by the exact model ID, version and checkpoint SHA-256. A model is usable for execution only when it is WARM, the matching engine is available, its runtime matches the stage, its memory reservation is still valid and its checkpoint hash is exact. Model residency also carries its own privacy classification; the target memory pool must meet the stricter of the model and workload privacy classes. Resident model weights are persistent allocations. The compute-stage reservation accounts for transient workspace and does not reserve the same weight memory again on every inference.

A cold model is not a warm model. Loading is an explicit management action with a staged checkpoint, digest verification, memory reservation, initialization receipt and readiness event. A model should not be repeatedly evicted/reloaded during an active spatial session merely because another endpoint is momentarily faster.

Memory is a typed domain, not a single byte count:

- CPU-visible unified memory;
- host DRAM;
- device-local GPU/NPU memory;
- pinned/shared and DMA-importable buffers;
- secure memory;
- optical scanout or image buffers.

Zero-copy is only a local interoperability property when the platform's memory manager, IOMMU and coherency rules permit it. A process pointer must never be passed to another device as though it were a globally valid address. Cross-device buffers use leased descriptors/handles and explicit transfer or import. Buffer ownership, release fences, integrity hashes, privacy purpose and stream event-time accompany the data.

The v0.27 ComputeBufferDescriptor records the producer, owner domain, schema,
format, shape, element size, byte size, data class, privacy class, memory domain
and pool ID, secure flag, event time and uncertainty, calibration/provenance,
permission/purpose, digest, lease expiry and opaque storage handle. The
BufferTransferPlanner distinguishes local zero-copy, local copy and cross-node
data streaming. Sensitive/raw neural, ocular, camera and audio buffers require
secure source/destination memory. Raw sensor buffers remain local unless the
request has an explicit consent reference matching the descriptor's consent
record and expiry. The registry requires a host descriptor/permission verifier;
buffer metadata is not trusted merely because it came from an admitted peer.

## 7. Compute stage contract and placement

The existing ComputePlacementBroker remains the policy scorer. It already checks locality, owner domain, privacy, measured/profiled runtime, compute energy, free memory, power/thermal headroom, queueing and input/result/event-time routes.

The new ComputeFabricCoordinator applies additional hardware-level filters before asking the broker to score a stage:

1. Exact accelerator kind, kernel, precision, capability and runtime.
2. Fresh engine profile and configuration epoch.
3. Exact warm model checkpoint when required.
4. Compatible memory domain, sufficient pool capacity and privacy ceiling.
5. Secure-boot/secure-execution requirements for sensitive or biometric processing.
6. Current engine context capacity and memory reservations.
7. Existing end-to-end placement proposal from the broker.

The stage contract also carries statefulness, state schema and checkpoint references. A stateful RT-JEPA session cannot be moved by copying an arbitrary tensor to a different model version. Its handoff needs the exact model checkpoint, hidden-state schema, canonical world-state version, topology epoch, causal watermark and session fencing epoch. If those are incompatible, replay permitted evidence or cold-start explicitly; do not splice incompatible recurrent memory.

## 8. Execution lifecycle: proposal is not dispatch

The lifecycle is:

```text
Stage contract
    -> feasible placement proposal
    -> resource reservation
    -> provider verifies request and returns ACCEPTED receipt
    -> STARTED receipt
    -> SUCCEEDED / FAILED / CANCELLED / UNKNOWN receipt
    -> output-buffer validation and result admission
    -> resource release after terminal evidence
```

A placement proposal allocates nothing. A reservation is a time-bounded hold on a particular engine, memory pool, hardware configuration epoch and independently increasing reservation lease epoch. A hardware configuration epoch changes only when static accelerator, memory or runtime capability changes; routine free-memory, thermal and power telemetry can refresh within the same epoch. A new configuration epoch is blocked while provider executions on the old epoch remain unresolved. Each reservation receives a separate monotonically increasing lease epoch, so stale receipts from an earlier reservation cannot be confused with a later use of the same engine. The provider must validate the reservation and return a signed/attested receipt. Every receipt is tied to the workload, node, engine, model hash, configuration epoch, execution ID, lease epoch and idempotency key.

A timeout is UNKNOWN. UNKNOWN retains capacity until receiver reconciliation establishes whether the operation is still running or has terminated. Cancellation is a request; capacity is released only when the provider reports terminal cancellation or another terminal outcome. Duplicate receipt IDs with conflicting content are rejected. Provider identity and signature verification are injected from the host trust adapter.

Reservation IDs are idempotent only for the same stage. Reusing an ID for a different stage is a conflict. A stale plan must be revalidated against the current configuration epoch, engine load and memory pool before it can reserve.

This reference coordinator does not launch kernels. The provider adapter performs OS-specific dispatch, memory allocation, accelerator queue submission, cancellation and buffer import/export.

## 9. RT-JEPA–WSM placement by functional boundary

| Operation | Default location | Offload condition |
|---|---|---|
| Eye camera sensor readout and timestamping | Visor | Not offloaded |
| Gaze estimation / eye-state quality | Visor or local secure engine | Derived feature may be sent under a scoped contract |
| World/scene tracking and local anchors | Visor + puck fusion | Larger scene reconstruction can use workstation if a local fallback remains |
| Neural acquisition and artifact checks | Sensor-side secure endpoint | Raw sample offload prohibited by default |
| Neural embedding / intent evidence | Local secure engine or puck | Derived feature offload only with consent, calibration and transform provenance |
| Gesture/somatic feature extraction | Visor/sensor endpoint | Derived feature may be fused on puck |
| RT-JEPA–WSM recurrent fusion and prediction | Main compute puck | Phone/workstation only when state, privacy and deadline contracts are met |
| Candidate-action evaluation | Puck | Workstation for larger batches; predictions remain non-authoritative |
| Optical scene composition and scanout | Visor | Puck can prepare scene state; visor retains local frame admission |
| Large generative reasoning / simulation | Workstation | Asynchronous/queued work, checkpointed and cancellable |

The puck is the normal local execution anchor because it can host richer models than a visor while staying close to the sensors. It is not guaranteed to meet any latency target until a physical design is measured.

## 10. Puck-link health and recovery

A successful bind establishes a contract, not permanent health. The supervisor consumes measured health snapshots for control, data and event-time independently. Each plane reports forward/reverse p95 latency, available bandwidth, loss, sample count and measurement freshness. Event-time reports uncertainty separately.

The reference state machine is:

```text
BOUND -> RECOVERING -> READY
  |           ^
  +-> DEGRADED-+
       |
       +-> REVOKED
```

Any required plane outside its budget degrades the binding immediately. Recovery requires a configured number of consecutive healthy snapshots. A one-packet improvement cannot restore a session to READY. Revocation is terminal for that binding identity; reconnect requires a newly admitted/revalidated binding. The link supervisor reports connectivity health; it does not transfer session ownership or claim the task has migrated. Clock-sync and link-health evidence is accepted only through injected platform verifiers. A degraded puck link should trigger a declared local fallback or session-handoff policy; it must not silently change the session owner.

## 11. Power and thermal control

Puck scheduling must treat power and thermal headroom as dynamic state, not static product specifications.

Resource telemetry should include current/average power, power headroom, temperature by relevant thermal zone, thermal headroom, throttling state, charging mode, battery energy, fan state (if present), accelerator clock/voltage state, free memory, memory bandwidth pressure, queue depth and measurement age.

A workload may have a hard thermal/power constraint even when its p95 execution profile is fast. A burst NPU result cannot be used as a sustained performance result. The system should distinguish a short interactive burst, a sustainable local inference budget and a background training/scene-processing budget.

Power delivery telemetry is independent from compute health. A USB-C link can remain data-connected while charging negotiation fails; a wireless data path can be strong while the battery cannot sustain the workload.

## 12. Degraded operation and continuity

- Puck loss: visor retains a minimal local presentation/tracking mode; unsafe or unqualified spatial actions are hidden/disabled; a session lease is reconciled before another peer becomes owner.
- Visor link loss: puck retains permitted task state but must not pretend that gaze/eye evidence is still fresh.
- Phone loss: no effect on a healthy local visor↔puck route.
- Workstation loss: checkpointed remote work remains pending/unknown according to provider receipts; the active session stays local.
- Thermal throttle: lower model size/precision only if the new engine/runtime/model contract is validated; otherwise reduce optional workload and keep critical local tasks.
- Model unavailable: fall back to a declared model version or deterministic interaction; do not use stale hidden state from an incompatible checkpoint.
- Clock synchronization failure: stop causal multimodal fusion for affected sources; do not substitute packet arrival time.
- Data path degradation: lower feature/frame rate or use a local transform; keep the control path and health information distinct.

## 13. Direct implications for physical architecture

1. The puck needs a high-bandwidth, bidirectional visor interface. A single generic BLE connection cannot support the intended sensor/render data flow.
2. The puck needs independently accessible CPU, GPU/NPU/DSP resources and a measured memory architecture. The exact accelerator set is a hardware decision, not a software assumption.
3. Memory bandwidth and copy costs can dominate neural/spatial inference; the platform needs explicit DMA/IOMMU, cache-coherency and buffer-lifetime contracts.
4. Secure boot, key storage, protected memory and a local privacy boundary are architectural requirements for neural/ocular processing, not optional application features.
5. The thermal/power envelope must be designed for sustained inference, not only peak TOPS. Thermal-zone telemetry and power-delivery behavior affect placement.
6. A direct local link is required for the interactive sensor/render loop; phone/cloud should not be mandatory relays.
7. Session handoff and compute placement must be separate: a new accelerator can execute a task without owning the UI, and a new UI host can own the session without copying raw sensors or the previous process.
8. Hardware safety interlocks and power/reset controls are out-of-band and cannot depend on the network or model runtime.

## 14. Implementation increment

- `src/oranthra/system_fabric.py`: explicit link lookup for route-to-physical-link admission checks.
- `src/oranthra/compute_fabric.py`: hardware profiles, privacy-labelled model residency, stage compatibility, compute reservation lifecycle, provider receipt admission, per-plane bidirectional puck attachment and link-health recovery hysteresis.
- `schemas/compute_node_profile_v1.schema.json`, `compute_stage_contract_v1.schema.json`, `model_residency_v1.schema.json`, `puck_peripheral_link_v1.schema.json`, `puck_link_health_v1.schema.json`, `compute_buffer_descriptor_v1.schema.json` and `buffer_access_request_v1.schema.json`: versioned hardware, model, stage, buffer and local-link contracts.
- `schemas/system_fabric_link_v1.schema.json`: optional transport identity on measured physical links.
- `src/oranthra/os_runtime.py`: OS composition-root APIs for compute endpoint registration, model residency, planning, reservation, provider receipts, cancellation and puck binding.
- `tests/test_compute_fabric.py`, `tests/test_buffer_fabric.py` and `tests/test_os_runtime_compute_fabric.py`: model/engine compatibility, reservation and receipt state transitions, UNKNOWN retention, bidirectional puck routes, measured clock uncertainty, link health/recovery hysteresis, local zero-copy/copy and sensitive-data export gates.

All hardware/provider functions remain injected adapters. The code is not a board driver, accelerator runtime, USB-PD controller or cryptographic implementation.

## 15. Validation gates before real-device claims

1. Contract and JSON schema validation.
2. Two-process IPC and signed provider receipt tests.
3. Puck/visor direct link measurements in both directions.
4. Clock offset/drift/uncertainty over thermal and reconnect cycles.
5. Real camera/gaze/IMU/neural feature schema and bandwidth measurements.
6. Model load/residency and NPU/GPU memory-domain import tests.
7. Sustained power/thermal sweeps and queue/latency measurements.
8. Handoff under packet loss, delayed/lost receipts and stale session epochs.
9. Measured end-to-end p50/p95/p99 from capture to visible presentation, not just accelerator-kernel time.

No physical performance, battery-life, RF, thermal or cryptographic result is claimed by the reference implementation.
