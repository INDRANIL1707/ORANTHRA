# HAA-0.2 — Master Hardware Architecture

Document ORA-HAA-ARCH-002 · Revision 0.2 · 22 December 2026. Status: proposed reference architecture.

## 1. Architectural intent

ORANTHRA hardware is a distributed heterogeneous interaction platform. Each workload is placed according to timing, signal integrity, bandwidth, thermal, mechanical, privacy and reliability constraints. The hypothesis is that a common typed and synchronized information interface can coordinate multiple human-input mechanisms and optical output endpoints while allowing hardware to change independently.

The system supports optical see-through output; eye/gaze and environmental perception; EEG/EOG/sEMG acquisition; voice, gesture, touch, haptics and conventional input; local/body-worn/reservoir/workstation compute; a stable boundary to semantic runtime/IIPE; and graceful degradation with independent safety enforcement.

## 2. Physical nodes

**Node A — eyewear endpoint:** optical display channels, drivers, eye-tracking cameras/illumination, world-facing cameras, IMU, ambient sensors, audio, haptics/physical controls, local sensor hub, display compositor/pose path, PMIC and battery. Local visual stabilization survives loss of reservoir, neural module or model inference.

**Node B — body-worn modules:** detachable EEG/EOG assemblies, wrist/forearm sEMG bands and future authorized neural devices. Each module owns electrode/skin interface, AFE, ADC, clock, quality monitor, power and secure identity. Do not force all electrodes into eyewear geometry.

**Node C — compute reservoir:** IPP software reference, CPU/GPU/NPU/DSP, memory, model runtime, policy engine and orchestration. It may be pocket, belt, phone-class or docked workstation hardware; no single form factor is assumed.

**Node D — external ecosystem:** phones, tablets, PCs, workstations, displays, peripherals, robots and authorized external neural devices via standard links and capability adapters.

## 3. Logical domains H1–H8

| ID | Domain | Responsibility | Must not own |
|---|---|---|---|
| H1 | Neural acquisition | Electrode interface, AFE/ADC, contact state, sample timestamps | Final interpretation or authorization |
| H2 | Optical | Source, projection, waveguide, pupil expansion, binocular registration/calibration | Long-horizon intent |
| H3 | Spatial/perceptual HCI | Eye/world cameras, IMU, depth/ambient, VIO/pose | Action permission |
| H4 | Audio/gesture/touch/haptic | Acoustic acquisition/output and physical feedback | Incompatible command semantics |
| H5 | IPP | Stream registration, timestamping, DMA, bounded temporal association, DSP/feature plumbing, dispatch | Global bottleneck for all raw data |
| H6 | Heterogeneous compute | CPU/GPU/NPU/DSP and RT-JEPA/WSM or compact inference | Remote dependency for display stabilization |
| H7 | OCSF | Device identity, transport, time quality, envelope, QoS, security and recovery | Proprietary physical bus replacing standard links |
| H8 | Trusted action boundary | Permission, consequence, confirmation, expiry, audit and safe state | Model confidence as sole authority |

H7 and H8 are cross-cutting logical fabrics, not necessarily separate silicon blocks.

## 4. Three data paths

**Deterministic spatial path:** camera/IMU/eye observations → local time alignment → VIO/pose prediction → late-latched compositor → display timing → photons. Local to Node A. It survives inference delay, wireless jitter and Node C loss.

**Multimodal evidence path:** EEG/EOG/sEMG, gaze, voice, gesture, vision and context → modality-specific validity/quality → timestamp-aware association → calibrated intent hypotheses including NONE/ABSTAIN → semantic runtime/IIPE. Asynchronous and task-window dependent; not unrestricted thought decoding.

**Action path:** intent candidate → capability resolution → consequence/risk classification → policy/user authorization → action receipt → device/application adapter. Expired, repeated, unauthenticated or uncertain proposals are rejected or require confirmation.

## 5. Neural acquisition versus BCI

Neural acquisition is electrode interface, protection, reference/bias, anti-aliasing, simultaneous ADC, clock, buffer, contact/impedance monitor, isolation and data integrity. EEG, EOG and sEMG have different acquisition design points.

BCI is the closed-loop inference system: adapters, quality estimation, artifact covariates, preprocessing, encoders, temporal inference, personalization, uncertainty calibration, null-class rejection, feedback and typed IntentHypothesis. EEG is not synonymous with BCI. EOG is ocular electrical potential; camera gaze is optical geometry; sEMG is peripheral muscle activation.

First baseline: task-appropriate gaze + sEMG + EOG + IMU + voice/vision/context. EEG must prove artifact-controlled, held-out-session conditional value.

## 6. Optical boundary

H2 begins at source/controller electrical interface and ends at eye-box output. It contains source, collimation, in-coupling, propagation, pupil expansion, out-coupling, stray light, mechanical alignment and calibration. Eye tracking may support calibration/steering, but baseline visibility must degrade safely if tracking is lost. First-generation hardware uses non-laser emissive sources unless a separate laser safety case is approved.

Optical feasibility requires prescription/ray tracing, vector waveguide/RCWA/FDTD, tolerance analysis and a measurement bench. A block diagram is not evidence.

## 7. OCSF physical substrate

Candidate internal links: CSI-2 over selected D-PHY/C-PHY for cameras; panel-native/DSI-2/vendor bridge for display; I3C/I2C/GPIO for sensors; SPI plus DRDY/clock semantics for biosignal AFE; PDM/I2S/TDM/SoundWire for audio; AXI/NoC/DMA or vendor fabric on-chip; USB4/Ethernet at dock; Wi-Fi for suitable high-rate traffic; BLE for control/discovery/appropriate low-rate peripherals; UWB for ranging only.

OCSF defines stream identity, payload semantics, capture timestamps, clock domains, sequence, quality, deadline/expiry, transport, authentication and recovery. It does not replace electrical/link standards.

## 8. Timing

Every acquisition node declares monotonic counter, clock domain, epoch and tick rate. Capture timestamps occur at ADC DRDY, sensor frame/exposure or hardware capture boundary—not packet arrival. Cross-domain maps carry residual uncertainty. Wireless asymmetry/jitter remain uncertainty; generic Wi-Fi/BLE is not PTP-grade.

Provisional targets: same acquisition board within one sample interval; co-located sEMG/IMU ≤250 µs p95; eyewear/body event alignment ≤1 ms p95; visual stabilization instrumented capture-to-display with candidate p95 ≤20 ms. Targets, not achieved results.

## 9. IPP stance

IPP is a functional architecture, not a product chip. Implement descriptor validation, timestamp mapping, DMA/buffers, temporal windows and scheduling in software; profile; map only proven bottlenecks to FPGA. Custom silicon requires controlled net benefit against tuned CPU/DSP/NPU baselines.

## 10. Co-design and maturity

FOV, eye-box, eye relief, radiance, throughput, MTF, transmission, mass and manufacturability are coupled. Electrode geometry, contact impedance, movement artifact, channel count, analog power, EMI and comfort are coupled. Local processing, radio energy, data movement, privacy, latency and thermal are coupled.

HAA-0.2 contains specifications, analytical scripts and conceptual drawings. It does not claim physical optical measurements, fabricated neural boards, BCI human results, RF characterization, FPGA reports or production thermal tests.
