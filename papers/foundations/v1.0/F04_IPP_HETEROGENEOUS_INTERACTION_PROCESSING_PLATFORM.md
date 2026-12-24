# F04 — The Heterogeneous Interaction Processing Platform: Workload, Memory, Interconnect and Bounded Data Movement

**Series:** ORANTHRA Foundational Architecture Papers  
**Version:** 1.0-draft  
**Date:** 24 December 2026  
**Status:** processor/architecture proposal; not a frozen chip design, RTL implementation or measured PPA result.

## Abstract

ORANTHRA spans workloads with sharply different timing and data-movement requirements: camera/IMU acquisition, clock and calibration, spatial estimation, display late-latching, biosignal windows, audio/gesture interpretation, long-horizon intelligence, memory, task persistence and provider execution. Treating these workloads as one generic AI accelerator obscures the primary architectural problem: preserving bounded, valid data movement and service under asynchronous sources, resource contention, calibration changes, clock resets and thermal/power limits. This paper defines IPP as a heterogeneous interaction processing platform: a workload and dataflow architecture that may be implemented across CPU, GPU, NPU, DSP, ISP, AFE, FPGA and standard interconnect before any custom logic is justified. We specify workload classes, local deterministic and intelligence paths, epoch-tagged events, descriptor ownership, DMA/buffer leases, bounded traffic classes, control precedence, backpressure, memory locality, workload admission and failure recovery. A dedicated local spatial path is kept independent of remote reasoning. Candidate custom logic is limited to measured bottlenecks such as source-time capture, descriptor validation, ownership/epoch enforcement and traffic-class QoS; it is not assumed to require a separate chip. The current IPP reference is a CPU behavioral model, not RTL or a real NoC. The paper defines benchmark baselines, safety properties, performance metrics and kill criteria for the custom-hardware hypothesis.

## 1. Problem formulation

The system does not have one uniform compute workload. It has:
- hard/soft-deadline sensor acquisition and time integrity;
- local spatial state estimation and presentation;
- bursty multimodal signal processing;
- variable-rate model inference and planning;
- storage, synchronization and task persistence;
- provider calls with permission and outcome semantics.

The strongest architectural requirement is therefore not “accelerate AI.” It is to ensure that critical streams retain identity, ownership, time and a bounded opportunity to execute when unrelated work is busy, delayed, reset or faulty.

IPP is a functional architecture, not a proposed monolithic accelerator. It names the scheduling, memory, descriptor and data-movement responsibilities that may be distributed across standard components. ORANTHRA's value must be demonstrated by measured improvement against tuned software and standard IP, not by inventing a new hardware block for each subsystem.

## 2. Workload classes

| Class | Examples | Dominant constraints | Typical placement |
|---|---|---|---|
| W0 deterministic real-time spatial | camera/IMU capture, calibration validity, pose, late-latch, scanout admission | freshness, bounded tail latency, clock validity, safe fallback | Node A local CPU/ISP/DSP/display path |
| W1 acquisition and stream integrity | AFE/ADC, eye camera, mic, IMU, frame counters | sample integrity, clock/epoch, DMA ownership, EMI and power | Node A or B acquisition island |
| W2 signal/feature processing | audio front-end, gaze feature extraction, sEMG/EEG windowing | throughput, latency, quality, privacy and energy | local CPU/DSP/NPU or Node C |
| W3 multimodal interpretation | NIRA, IIPE, scene and task inference | variable latency, model memory, batching, uncertainty | Node C, with bounded local subsets only when measured |
| W4 long-horizon intelligence | KEI graph, WSM/RT-JEPA lineage, planning and model portfolio | memory, compute throughput, locality, privacy and thermal budget | Node C/D |
| W5 state/memory/federation | Task Capsule, journal, outbox, device/provider registry | durability, versioning, consistency, network failures | Node C/D, with local cache as appropriate |
| W6 provider effects | app, device, robot or machine operation | authorization, deadline, idempotency and receiver verification | owning device/provider domain |

A placement decision is a function of more than nominal FLOPs:

\[
\Pi(w)=f(D_w,L_w,B_w,E_w,\Theta_w,Q_w,\mathcal{P}_w),
\]

where \(D_w\) is deadline/age tolerance, \(L_w\) data locality, \(B_w\) bandwidth, \(E_w\) energy, \(\Theta_w\) thermal state, \(Q_w\) quality/precision constraints and \(\mathcal{P}_w\) privacy/policy constraints. The function is a scheduling problem under measured capacities and uncertainty, not a static “largest accelerator wins” rule.

## 3. Local deterministic path and intelligence path

### 3.1 Local deterministic domain

The path for spatial presentation is:

**camera/IMU capture → time/epoch/calibration → ISP/spatial front-end → pose and covariance → late-latch/compositor → scanout.**

The local path must continue when remote inference, Node C, wireless links or long-horizon models are unavailable. It must carry pose age, frame, epoch, covariance/error bound, optical validity and deadline to the presentation-admission gate. The gate chooses only explicitly permitted fallback modes or no-op.

### 3.2 Intelligence and asynchronous domain

Neural/somatic evidence, voice, gesture, gaze and task/world context are qualified and forwarded to NIRA/AIE/GIE/OIS/SIE and IIPE/KEI. Long-horizon inference can run asynchronously. It may prepare or request a presentation or action, but it must not block the local deterministic path or write raw source-enable/scanout registers.

The two paths communicate through typed state snapshots, event references and bounded plans, not through unrestricted shared mutable memory or synchronous model calls on the display deadline.

## 4. IPP data-movement contract

### 4.1 Event descriptors

An IPP descriptor should carry:
- event and source identifiers;
- source-local sequence;
- clock ID, epoch and native capture time;
- mapped-time reference and uncertainty;
- buffer identity, offset, length and generation;
- owner, producer/consumer state and lease generation;
- modality, schema version and calibration identity;
- priority/traffic class and deadline/expiry;
- privacy/security label and integrity reference.

The descriptor is metadata and ownership state, not a duplicate of the full sensor payload. The receiver validates size, alignment, generation, ownership, epoch, expiry, source and schema before consuming.

### 4.2 Buffer leases and ownership

A buffer transitions through an explicit ownership state such as FREE → PRODUCER_OWNED → READY → CONSUMER_OWNED → FREE. A lease includes generation and epoch. A late completion from an earlier generation cannot reclaim or overwrite a buffer already reallocated after reset. The design must define:
- who may allocate and release;
- whether payloads are mutable after READY;
- how cancellation is represented;
- how cache coherency and DMA completion are observed;
- what occurs after timeout, producer crash or consumer reset;
- how stale descriptors are invalidated after a clock/epoch change.

### 4.3 Bounded queues and traffic classes

Traffic classes should separate at least:
- CONTROL: reset, fault, source-disable status and bounded control receipts;
- REALTIME: spatial capture and presentation state;
- SIGNAL: audio, biosignal and interaction windows;
- BULK: model tensors, maps, assets and background synchronization.

Dedicated reserved capacity may protect CONTROL from payload exhaustion. However, unbounded strict priority can starve REALTIME and SIGNAL under a persistent interrupt/control storm. HAA-0.3 proposes bounded control precedence: after at most \(B_c\) consecutive CONTROL grants, an eligible non-control queue receives a scheduling opportunity. The current Python reference uses a default \(B_c=2\) as a behavior parameter only. It is not a product timing bound. The actual bound requires fault-arrival/service analysis and refinement into RTL or a proven scheduler.

### 4.4 Backpressure and loss semantics

A queue overflow must produce an explicit result. Depending on the source contract, the producer may pause, reject, coalesce, downsample or declare a gap. A consumer-owned descriptor is never overwritten. Sensor samples, image frames, telemetry and control events have different permissible loss behavior; one generic drop policy is not adequate.

## 5. Time and calibration as hardware data

Each acquisition island exposes its native counter, tick rate, clock domain, epoch and timestamp origin. The system records whether the timestamp is at ADC data-ready, sensor exposure start/mid/end, hardware capture or packet arrival. Only the first-class capture boundary is suitable for calibrated event-time reasoning.

Cross-clock maps expose scale, offset, residual uncertainty and validity. Reset increments the epoch and invalidates outstanding time-dependent descriptors. A host may not relabel receive time as sensor time. Wireless timing asymmetry and queueing remain part of the uncertainty budget; a generic BLE/Wi-Fi link is not assumed to be PTP-grade.

Calibration metadata is also time-dependent. An event whose spatial transform, sensor calibration or analog quality has expired must be rejected or degraded before downstream use.

## 6. Memory hierarchy and data locality

A plausible reference hierarchy is:

1. **Sensor-local FIFO/ring:** absorbs short acquisition jitter; hardware-defined sample timing and overflow behavior.
2. **DMA staging buffers:** explicit ownership and generation; no payload copies on critical paths unless measured.
3. **Local fast memory/cache:** current pose, short temporal windows, presentation plan and bounded sensor state.
4. **Shared accelerator memory:** model inputs and intermediate tensors with explicit fences and lifetime.
5. **Reservoir/system memory:** long-horizon models, world/task state, memory, maps and checkpoints.
6. **Remote storage/services:** optional task artifacts and large workloads under privacy and network policy.

The hierarchy is a workload placement model, not a commitment to a memory technology or package. HBM, LPDDR, SRAM, cache, shared virtual memory and vendor-specific on-chip fabrics are candidates to compare under bandwidth, latency, capacity, power and cost. Raw high-volume streams should not cross the control lane just because a convenient RPC is available.

## 7. Resource admission and thermal coupling

Each task advertises a workload contract:
- input data rate and burst envelope;
- compute/memory demand or measured profile;
- deadline and maximum data age;
- resource priority and preemption behavior;
- locality and privacy restrictions;
- expected power and thermal contribution;
- minimum quality or precision;
- fallback or degradation mode.

Admission must consider the concurrent workload set, not one job in isolation. Thermal state is spatially distributed: equal total energy can produce different local temperatures depending on where and when the power is dissipated. A system may admit a workload only if the predicted state and uncertainty remain within declared limits for the planning horizon. A scalar average power budget is not a substitute for a transient thermal model.

## 8. Candidate custom logic and kill criteria

Candidate custom logic is restricted to specific mechanisms:
- source timestamp/counter capture and epoch registration;
- descriptor schema/length/generation validation;
- generation-safe buffer ownership and DMA lease enforcement;
- bounded traffic-class queues and service guarantees;
- local validity/interlock gating if standard facilities cannot meet a measured requirement.

For each candidate block, the comparison is:
1. tuned CPU/DSP/ISP/NPU software implementation;
2. available standard SoC/NoC/DMA facilities;
3. FPGA or configurable logic prototype, if justified;
4. custom RTL only after the first two fail an approved workload requirement.

Stop the custom-logic path if the measured benefit in p95/p99 latency, energy, drop rate, fault recovery or determinism does not exceed implementation, verification, power, integration and lifecycle cost. Do not infer an ASIC requirement from a block diagram.

## 9. Required invariants for refinement

- No descriptor is consumed without valid ownership, generation and schema.
- No descriptor from an expired or reset epoch is silently accepted.
- No consumer-owned buffer is overwritten.
- Queue overflow produces backpressure or a declared loss result.
- A persistent control burst cannot indefinitely starve eligible non-control work.
- Hardware source-disable is independent of application-level queue arbitration.
- A stale pose/calibration/optical state cannot enter world-locked scanout.
- Model or provider failure cannot disable the deterministic local path.
- Local-only tasks cannot be placed on remote providers.
- Every external effect still requires the CommandAuthority/receiver permit path.

Python behavioral tests can test portions of these invariants; they do not establish clock-domain crossing correctness, memory coherency, bounded worst-case hardware latency, electrical source-disable timing or a formal RTL proof.

## 10. Verification and benchmark programme

Benchmark representative workloads on the same devices and with matched thermal, power and software conditions.

| Workload | Baselines | Primary metrics |
|---|---|---|
| Camera/IMU capture and pose | tuned CPU/ISP paths | age of information, drop rate, p50/p95/p99 latency, calibration error |
| Spatial late-latch | local CPU/compositor versus remote-dependent design | capture-to-photon, stale-pose rejection, frame misses |
| Biosignal/audio window processing | CPU/DSP/NPU combinations | energy/window, throughput, artifact retention, queue behavior |
| Multimodal inference | batch and streaming policies | latency, throughput, memory pressure, quality and abstention |
| Concurrent workload contention | static priority and bounded queues | starvation, fairness, backlog and tail latency |
| Reset/replay/fault | no-reset baseline and injected faults | recovery latency, invalid-descriptor rejection, data corruption |
| Locality and federation | local, nearby, stationary and remote placement | transferred bytes, energy, privacy scope, latency and task quality |

The evaluation must report hardware part numbers, driver/runtime versions, memory configuration, firmware, workload seed, trace schema, measurement instruments, thermal boundary conditions and source commits. Report repeated runs, confidence intervals and the complete tail distribution; average latency is not enough for deadline-sensitive workloads.

## 11. Current maturity and limitations

HAA-0.3 contains a CPU behavioral IPP reference, descriptor/epoch semantics, bounded control precedence and fairness tests. This is not an RTL implementation or NoC. The system co-design branch also contains component/workload registers, diagrams and reduced-order models. The current local product/hardware line records v0.6.4 requirements and acceptance tooling, but proposed thresholds remain open and zero requirements are marked closed in the inspected acceptance register.

No silicon, FPGA timing closure, measured PPA, RTL formal verification, production DMA fabric, measured end-to-end hardware latency or custom silicon advantage is claimed. Hosted GitHub Actions could not acquire runners in the latest reviewed incident; no new test pass is claimed from that event.

## 12. Conclusion

IPP should begin as a measurable data-movement and scheduling contract, not as a speculative chip. The first engineering objective is to preserve acquisition time, buffer ownership, calibration and bounded service under realistic contention while keeping the local spatial path independent of long-horizon intelligence. Custom hardware proceeds only after controlled software and standard-IP baselines expose a concrete, repeated bottleneck.

## References and source anchors

1. ORANTHRA, hardware/HAA-0.2/docs/architecture/HAA-0.2-master-architecture.md.
2. ORANTHRA, hardware/HAA-0.3/diagrams/HAA03_SYSTEM_ARCHITECTURE.mmd.
3. ORANTHRA, hardware/HAA-0.3/diagrams/IPP03_LOCAL_FASTPATH_AND_INTELLIGENCE_PATH.mmd.
4. ORANTHRA, hardware/HAA-0.3/docs/processor/IPP-05A_BOUNDED_CONTROL_PRECEDENCE.md.
5. ORANTHRA, hardware/HAA-0.3/models/ipp_reference_fabric.py and tests/test_ipp_reference_fabric_fairness.py on the HAA-0.3 branch.
6. ORANTHRA, hardware/eyewear/docs/03_MULTIPHYSICS_AND_MODEL_STACK.md and docs/08_EVIDENCE_AND_TOOLCHAIN.md on the visor branch.
7. ORANTHRA, ORANTHRA Hardware R&D v0.6.0 Product Co-Design and Architecture Lock; System Integration & Research Register, 22 December 2026.
