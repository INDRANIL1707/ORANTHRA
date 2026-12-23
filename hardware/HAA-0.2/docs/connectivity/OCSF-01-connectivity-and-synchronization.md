# OCSF-01 — ORANTHRA Connectivity and Synchronization Fabric

Document ORA-OCSF-001 · Revision 0.2 · Logical protocol/interface proposal.

## 1. Purpose

OCSF is a logical fabric over standard electrical and radio interfaces. It defines device identity, stream description, capture-time preservation, quality/deadline propagation, priority/loss semantics and secure recovery. It is not a new physical bus and does not replace MIPI, SPI, I3C, SoundWire, AXI/NoC, USB4, Ethernet, Wi-Fi or Bluetooth.

## 2. Layer model

| Layer | Function | Candidate implementation |
|---|---|---|
| L0 physical | Electrical/radio medium, connector, impedance, antenna, power | D-PHY/C-PHY, PCB pairs, USB-C, RF |
| L1 link | Framing, lane/packet transfer, local error/flow control | CSI-2, DSI-2, SPI, I3C, SoundWire, USB, Ethernet |
| L2 time | Capture-time, clock-domain, mapping, uncertainty | Hardware counter, frame sync, PTP/802.1AS where suitable, wireless two-way sync |
| L3 stream/session | Device/stream ID, modality, payload, calibration, sequence | OCSF envelope/session |
| L4 QoS | Deadline, priority, buffering, loss/expiry and reliability | Per-stream scheduler and bounded queues |
| L5 trust/policy | Authentication, encryption, authorization, replay/expiry, privacy | Secure element/TEE, mutual authentication, signed update |
| L6 capability | Discovery, features and adapter | Device registry and semantic-runtime adapter |

## 3. Internal physical/link map

| Producer → consumer | Candidate link | Data | Control |
|---|---|---|---|
| World/eye camera → ISP | CSI-2 over selected D-PHY/C-PHY | Pixel/frame packets | I3C/CCI/GPIO sync |
| IMU → sensor hub | I3C or SPI | Samples/FIFO | Interrupt/config |
| EEG/EOG AFE → MCU | SPI + DRDY/clock | ADC words | Register/fault |
| sEMG AFE → MCU | SPI or validated serial | ADC words | Register/interrupt |
| Microphones → audio DSP | PDM/I2S/TDM/SoundWire | Audio stream | Bus configuration |
| Sensor hub/IPP → CPU | SoC NoC/AXI/DMA or vendor fabric | Buffers/descriptors | MMIO/interrupt |
| IPP → DSP/NPU/GPU | DMA/shared memory/AXI-Stream where supported | Features/tensors | Queue completion |
| Display controller → microdisplay | DSI-2 or vendor bridge | Video/command | Frame sync/reset |
| Reservoir → PC/dock | USB4/Ethernet | Bulk/display/engineering data | Discovery/policy |
| Eyewear ↔ reservoir | Wi-Fi generation chosen by SoC support and tests | Compressed video/features/model data | Secure session |
| Body-worn ↔ eyewear/reservoir | BLE control/telemetry; local acquisition remains local | Features/status/low-rate samples | Pairing/firmware |
| Proximity | UWB if required | Ranging | Secure ranging |

Select exact PHY generation, lanes, rate and routing only after chosen sensor/SoC/panel datasheets and board stack-up are known. A published standard version does not imply selected silicon implements it.

## 4. Clock architecture

Each independently clocked node declares clock_domain_id, clock_epoch, monotonic tick rate/counter width, capture timestamp source, reference-time map, offset, drift and uncertainty. Do not compare timestamps across domains without mapping; packet arrival is not capture time.

For source counter c_s, local affine map is t_ref=a_s c_s+b_s+epsilon_s. Open a new clock epoch on reset/frequency discontinuity; do not rewrite sample history. Wired Ethernet/TSN may use IEEE 802.1AS-2025/1588 where supported. Wireless uses two-way exchange and drift estimation; asymmetry/jitter remain uncertainty. Generic Wi-Fi/BLE is not PTP-grade.

Provisional targets: same ADC board within one sample interval; co-located sEMG/IMU ≤250 µs p95; eyewear/body event alignment ≤1 ms p95; camera/IMU uses exposure/frame timestamps; display/pose is measured locally per frame. These are targets, not achieved results.

## 5. Stream envelope

OCSF v0.1 JSON Schema includes schema version, device/stream IDs, modality, sequence, capture ticks/domain/epoch/uncertainty, calibration/firmware revision, format/rate/channel count, quality state/flags, deadline/expiry, payload transport/encoding/size/buffer reference/checksum and optional authentication metadata. Large payloads use bounded transport frames or trusted local DMA/shared-memory references; avoid repeated camera copies.

## 6. Traffic classes and loss policy

- C0 visual stabilization: local, highest priority, bounded latest-state queue; discard stale pose rather than replay.
- C1 command/control: reliable, ordered, authenticated, unique action ID and expiry; idempotent execution.
- C2 biosignal samples: ordered, sequence/gap accounting; never silently interpolate missing samples.
- C3 inertial/gaze/perception: deadline-aware queue, coalesce only where valid, report drops.
- C4 bulk visual/model: congestion-controlled; adaptive compression/ROI; stale frame drop allowed if task permits.
- C5 telemetry: best effort; preserve fault/security events.

C4 bulk transfers must not starve C0 or C2.

## 7. Wireless and dock strategy

Wi-Fi: high-throughput eyewear/reservoir; localize pose/display; test body blockage, antenna detuning, contention, retries, jitter, thermal rise and energy per task. Wi-Fi 7 does not guarantee deterministic glasses latency.

BLE: pairing, discovery, control, telemetry and appropriate low-rate peripherals; not raw uncompressed camera/display.

UWB: ranging/proximity only when there is a defined requirement; not high-throughput data.

USB4/Ethernet: engineering, docking, workstation, high-bandwidth test path and HIL.

## 8. Energy and offload

For C cycles and B bytes, first-order screen is E_local=P_local C/S_L; E_offload=P_tx B/R + P_idle C/S_R + E_setup. Offload only if energy, deadline and privacy constraints pass. The model omits radio tail/wakeup, retransmission, compression, memory movement and contention; measure them.

## 9. Security and recovery

Mutually authenticate devices; encrypt sensitive streams; bind device ID to hardware identity where available; sign firmware; check sequence/epoch against replay/rollback; enforce per-stream scope/retention; keep raw neural streams local by default; allow revocation; distinguish authenticated sensor from authorized action source; reject malformed, expired, downgraded or ambiguous data.

On link loss: mark link/time degraded, stop remote scheduling, preserve local visual path, mark missing samples, reject expired commands, rediscover/authenticate, re-estimate clock/calibration and resume only after identity/version/time are valid. Never replay old commands after reconnect.

## 10. Verification

OCSF-T01 physical link integrity/BER; T02 camera ingress/DMA and drops; T03 display timing/frame miss; T04 multi-clock offset/drift/uncertainty; T05 wireless p50/p95/p99/loss/goodput/energy/thermal under body blockage; T06 QoS contention under saturated C4; T07 drop/reconnect and stale-command absence; T08 authentication/replay/downgrade/malformed/revoked-key; T09 biosignal PSD with camera/DSI/Wi-Fi/BLE active.
