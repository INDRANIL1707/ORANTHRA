# Federated OS, connectivity and runtime architecture v0.20.0

## OS direction

ORANTHRA is not a reskinned desktop OS or voice-command layer over applications. The new environment is organized around task continuity, physical/digital context, available capabilities and adaptive presentation rather than fixed app/input/screen procedures.

Do not write a new kernel first. Establish a semantic runtime above current operating systems; prove task movement, permissions, data-path performance and recovery; measure exact limitations in current OSes; then consider deeper native services, drivers or a new kernel only where a measured need exists.

## Task Capsule

A portable, versioned task record contains goal/success criteria, progress, dependencies, evidence references, relevant context, provisional hypotheses, required capabilities, permission scope/expiry, execution location/resource constraints and last verified result/recovery state. It is not a process RAM image or arbitrary app database. Providers declare what can be suspended, migrated, reconstructed or reopened.

## User-facing environment

Ambient (low-interruption/duty-cycled); intentional task; spatial/perceptual field; dense workbench; handoff; recovery. A task may have multiple presentations. Unity is semantic/task continuity, not identical UI.

## Interaction Compiler

Selects the least disruptive sufficient channel from task urgency/information density, consequence class, attention state, availability/reliability, privacy, latency, energy and thermal constraints. Output: present, ask, observe, defer or no-op. The v0.20 deterministic baseline is not a learned optimum and never executes.

## Runtime services

Task Capsule; Context/World; Device/Provider Registry; Interaction Broker; IIPE/NIRA gateway; Interaction Compiler; CFR commitment/policy; Capability Resolver; Execution Projection; Compute Broker; Memory; Security/Privacy; Observability; Optical/Spatial services. Start in-process or local; distribute only where device boundaries require.

## Connectivity planes

- Control: discovery, capabilities, permissions, task operations and status; small typed authenticated IPC/RPC.
- Data: audio, video, biosignal, tensors, camera buffers, holograms and frames; shared memory, DMA buffers, bounded rings and media transport.
- Event-time: clock mapping, timestamp uncertainty, sequence/sample indices, watermarks, replay and late-packet policy.
- Trust: device/provider identity, secure channel, capability token, expiry, data scope, provenance, privacy class and audit receipt.

## Transport map

| Boundary | Candidate | Use/caveat |
|---|---|---|
| sensor/controller | I2C/SPI, MIPI CSI, ADC/DMA, local buffers | board and firmware specific |
| wearable/phone | BLE | control/status/haptics and compressed features, not raw video/tensors |
| wearable/nearby | Wi-Fi/local IP | high-rate transfer; measure power/security/congestion |
| proximity | UWB/NFC/BLE | discovery/ranging, not authorization |
| phone/PC/station | USB-C/Wi-Fi/Ethernet/IPC | high-rate data and local compute |
| OS control | Binder/AIDL, Unix sockets, named pipes/RPC | bounded control-plane payloads |
| research capture | LSL/XDF | synchronized lab acquisition, not all production transport |
| remote | authenticated QUIC/HTTP2/gRPC-class | no reflex/safety dependence on RTT |

Reuse mature protocols. Do not invent a universal transport protocol in v0.20.

## Time and compute

Observation records include device/stream/sensor IDs, epoch/sequence/sample index, clock domain/mapping, event and arrival time, uncertainty, sample range/rate, channels/units/calibration, quality/artifacts, payload digest/reference and privacy scope. Missing samples, late data, reordering and stale calibration are explicit. LSL/XDF clock correction does not automatically correct unknown instrument delay.

Preserve R0 personal/reflex, R1 nearby/portable, R2 stationary, and optional remote resources. Placement considers deadline, energy, communication, privacy, availability and thermal; offloading does not automatically save power or latency.

## Security and compatibility

Separate observation consent, persistent storage consent and action authority. Raw biosignals/intimate sensors local-first. User controls pause/export/delete; bystander capture is a distinct privacy surface. Capabilities are scoped/expiring/revocable; external/irreversible operations require explicit commitment. Integrate current apps via semantic capability adapters, native APIs, remote bridges, virtualization/emulation when justified and future RDC backend. Do not promise arbitrary binary compatibility across different ISAs.

## Milestones

R0 local reference runtime; R1 bounded event bus/replay/clock calibration; R2 Task Capsule plus desktop provider; R3 phone/wearable bridge; R4 compute broker; R5 optical/spatial trace; R6 SDK/simulator/debugger/receipt explorer. First vertical slice is one bounded task over two endpoints.
