# IPP-01 — Information Processing Processor: Architecture and Proof Plan

Document ORA-IPP-001 · Revision 0.2 · Proposed microarchitecture; no custom silicon claim.

## 1. Definition

IPP is a temporally aware stream-processing/coordination architecture between acquisition engines and heterogeneous compute. It performs stream registration, sample/metadata integrity, time alignment, bounded buffering, low-level transforms and dispatch. It does not replace CPU, GPU, NPU, DSP or intelligence runtime. First implementation is software reference. FPGA is justified only after profiling proves a bounded hardware bottleneck.

## 2. Inputs and outputs

Inputs: camera/eye-camera frame descriptors and buffer references; IMU/gaze/audio/biosignal blocks; OCSF envelopes, time maps and uncertainty; calibration/device capability; deadline/privacy/quality; accelerator completion/resource telemetry.

Outputs: validated typed blocks; synchronized window references with uncertainty; derived features; queue/quality/gap/fault events; accelerator descriptors; BCI/IIPE modality evidence; compositor state only via local deterministic path.

## 3. Block architecture

Physical/DMA ingress → format/length/version validation → descriptor + timestamp engine (clock-domain maps/epoch/uncertainty) → DMA/bounded buffer manager → per-stream graph (DSP, vector/matrix, feature, spatial/temporal association, quality/missing-data propagation) → temporal window/state manager → QoS scheduler/dispatch (MCU/DSP, CPU, NPU/GPU, remote reservoir subject to deadline/privacy) → typed evidence/features/completion.

The graph is asynchronous and backpressured. A single global FIFO is prohibited; slow model inference cannot block IMU ingestion or optical timing.

## 4. Functional blocks and failure behavior

- Ingress adapter: validates device/stream, framing, schema and length; rejects malformed or unsupported mandatory versions.
- Timestamp unit: maintains capture counter, source-domain map, epoch and uncertainty; marks time degraded after reset/map expiry.
- Descriptor engine: checks modality, format, dimensions, rate and calibration revision.
- DMA/buffer manager: bounded rings, ownership/refcounts/fences; backpressure or class-specific drops; never overwrite unread biosamples.
- Transform array: filtering, decimation, FFT/vector and feature kernels; report version/overflow.
- Temporal associator: joins by capture window and uncertainty; refuses fusion if timing uncertainty exceeds task threshold.
- Quality engine: propagates gaps/contact/image quality; degrades or abstains rather than synthesizes confidence.
- State/window store: bounded retention and explicit eviction.
- Scheduler: deadline, resources, privacy, data age, calibrated runtime, energy and fallback requirements.
- Completion/fault unit: idempotent completion/cancellation/reset; no stale command resurrection.

## 5. Memory and data movement

Keep high-rate streams in bounded rings; avoid repeated serialization/copies. Use scatter/gather DMA and shared-memory refs with explicit ownership/cache coherency. Preserve raw biosignal provenance for replay/audit subject to privacy/retention. Compress/ROI camera data according to task. Isolate display/pose, biosignal, control and bulk inference queues. Define cache alignment, DMA coherency and barriers before SoC/FPGA implementation.

## 6. Scheduling

Each graph node declares deadline/expiry, resources, privacy class, source age, calibrated runtime, energy/confidence and fallback. Solve constrained placement over energy while enforcing p95 deadline, privacy eligibility and per-device power/thermal limits. Preserve Pareto frontier; a weighted sum over incommensurate latency/energy/privacy/risk can hide unsafe tradeoffs. Compare static placement and HEFT/list scheduling before learned online placement.

## 7. Real-time separation

- Local deterministic visual lane: tracking, pose and compositor; no remote inference dependency.
- Asynchronous evidence lane: biosignal windows, voice, vision features and intent; retain provenance and reject stale outputs.
- Command/authorization lane: intent to policy/execution; idempotency, expiry and consequence class required.

RT-JEPA/WSM and compact models are compute clients. Predictions/features return with model version, data age and uncertainty; they cannot bypass trust or force compositor waits.

## 8. Implementation sequence

IPP-SW: descriptor validation, timestamp mapping, bounded rings, graph scheduler, loss semantics, stream quality and reference transforms.

IPP-FPGA: select one profiled workload (multi-stream timestamp/descriptor processing, deterministic DMA, fixed-point filter bank or transform). Measure throughput, p50/p95/p99 latency, logic/DSP/BRAM, board power and integration complexity. Compare against tuned CPU/DSP on identical inputs and clocks.

IPP-ASIC: only propose if software/FPGA evidence shows repeated bottleneck and plausible net benefit after memory, interconnect, verification, package, power and ecosystem costs.

## 9. Verification

IPP-T01 descriptor malformed/unknown-field property tests; T02 sequence gap/ring overflow; T03 epoch reset/stale map; T04 bounded queue saturation/isolation; T05 synthetic multi-clock offsets/drift; T06 p50/p95/p99/worst-case/deadline; T07 DMA lifetime/fence/concurrency; T08 energy per sample/frame/task; T09 unauthorized/malformed/replay; T10 FPGA versus CPU/DSP same workload.
