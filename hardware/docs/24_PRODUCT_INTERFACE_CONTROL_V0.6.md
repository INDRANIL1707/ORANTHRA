# ORANTHRA Product Interface Control Document — v0.6.0

**Status:** candidate interface contract for design/review; dimensions, pinouts and numeric budgets marked TBD until selected components and task. This ICD joins product design, opto-mechanics, electronics, software, datasets and verification.

## Contract rules
1. Every interface has a stable ID; source/destination; direction; units/layout; clock semantics; config IDs; failure behavior; and verification method.
2. A physical pinout, mechanical dimension, bus mode or numeric budget is not frozen until tied to selected hardware.
3. Keep four planes distinct: payload; command/control; time/event; power/reset/safety.
4. Preserve original device-local timestamps/epochs and calibration lineage. Host receive time cannot replace capture time.
5. A model output is a proposal. Only local deterministic control can turn a valid proposal into an action.

## Interface registry

| ID | Boundary | Required contract | Units / metadata | Verification |
|---|---|---|---|---|
| MECH-001 | Frame datum ↔ modules | F0 frame, datum features, mount tolerance and assembly state | mm, deg, hardware revision, transform hash | Fixture/CMM scan; reassembly; optical/camera error propagation |
| OPT-001 | Display driver ↔ optical assembly | Source profile, mode, frame sequence, brightness request | mode, frame ID, spectrum/profile and calibration IDs | Driver protocol, source stability and disable test |
| OPT-002 | Optics ↔ eye reference | Eye-plane and pupil transform, valid eye-box domain | mm, deg, cd/m², nm, instrument ID, covariance | Calibrated pupil scan, photometry/spectroradiometry, MTF |
| OPT-003 | Frame ↔ optical datum | Repeatable fiducials and optical transform | frame axes, CAL-C2 ID | Reassembly and thermal-drift test |
| CAM-001 | Outward camera ↔ receiver/ISP | Pixel format, ROI, frame counter, capture timestamp, exposure/gain | px, fps, bpp, clock ID/epoch, calibration ID | Pattern test, drop/duplicate and timestamp audit |
| EYE-001 | Eye sensor ↔ tracker | Sensor mode, illumination, pupil quality and timestamp | frame ID, clock and privacy state | Eye-box and illumination test; privacy-state audit |
| NEU-001 | Electrode/sEMG ↔ AFE | Channel map, input range, bias/reference, impedance and placement | V, Hz, Ω, channel ID, CAL-C1 | Impedance fixture, injected waveform, noise and recovery |
| NEU-002 | AFE/ADC ↔ controller | Sample counter, units, gain/filter, timestamp and overrun signal | samples/s, bits, clock epoch, firmware/config hashes | Known waveform, alias/noise, dropped sample and reset test |
| IMU-001 | IMU ↔ fusion | Axes/frame, range, ODR, saturation and local timestamp | SI units, clock ID/epoch, CAL-C2 | Rate/bias/axis fixture and time correlation |
| VID-001 | Renderer/compositor ↔ display | Buffer ownership, queue depth, deadline and scanout behavior | frames, ns/ms, memory layout | Underflow, stale pose and motion-to-photon test |
| CLK-001 | Timestamp source ↔ time service | Monotonic local tick plus transform/calibration to common reference | ticks, Hz, offset/skew/covariance, validity/epoch | Drift, reset, holdover/discontinuity fault injection |
| CMD-001 | Model/inference ↔ validator | Typed bounded proposal without hardware authority | intent, task revision, expiry, calibrated uncertainty, capability reference | Malformed/stale/unauthorized output rejection |
| CMD-002 | Validator ↔ control island | Opcode, range, resource lease, expected revision | units, deadline, reset epoch, capability, idempotency | Expiry/duplicate/timeout/lost-ack reconciliation |
| SAFE-001 | Control island ↔ source-enable/power | Independent enable/disable, fault latch and reset behavior | logic level, timeout, fault ID | Power/clock reset and stuck-enable fault injection |
| PWR-001 | Battery/supply ↔ power tree | Voltage/current/transient/brownout and calibrated telemetry | V, A, W, Wh, °C, rail ID | Load transient, brownout, overcurrent, charging and thermal test |
| THM-001 | Compute/display ↔ frame thermal path | Sensor identity, location, thermal model and measured state | °C, W, time, ambient, mounting proxy | Steady/step/solar test plus optical drift correlation |
| RF-001 | Radio/antenna ↔ frame/host | Keep-out, RF duty/power and link-loss semantics | Hz, dBm, packet age/sequence | Wearer/fixture detuning, coexistence and fallback test |
| DBG-001 | Engineering port ↔ device | Auth, safe boot state, debug map and trace export | version/hash/event IDs | Unauthorized access, disconnect and trace completeness |

## Record metadata

Sensor/derived events include schema version, immutable record ID, device/hardware/firmware/config hash, channel ID and units/layout, sample/frame counter, capture time/clock/epoch, sync-transform ID and uncertainty, CAL-C* IDs, quality flags, parent/raw artifact hash and evidence class. An action proposal includes model/code hash, task/scene revision, bounded command and units, source-event IDs, calibrated uncertainty/abstention, deadline, target/capability, idempotency token, expected hardware/reset epoch and final receipt. If a side effect may have occurred but its acknowledgement is lost, mark `UNKNOWN` and reconcile before retry.

## Cross-domain invalidation tests

- Frame revision invalidates optical/camera transforms dependent on changed datums.
- Display mode changes the optical calibration domain and power/thermal state.
- Firmware/sensor/gain/filter change invalidates the affected channel/dataset lineage.
- Clock reset creates a new epoch; no unqualified cross-clock join.
- Bulk data backpressure cannot block source disable, watchdog or cancellation.
- Model timeout, absent host, invalid schema or low-quality sensor triggers explicit fallback/abstention.
- L0 changes require ADR, migration note, golden trace and regressions.
