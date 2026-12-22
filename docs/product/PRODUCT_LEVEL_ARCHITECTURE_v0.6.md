# ORANTHRA Spatial-Computing Eyewear — Product-Level Architecture v0.6.0

Status: candidate engineering reference architecture, not approved product requirements or fabrication release. Scope is the ORANTHRA hardware product stream and is distinct from umbrella RDC/ARC/RCPA-MF theoretical-computing research.

## 1. Executive decision

Recommended sequence: P0 calibrated bench reference → P1 host-assisted monocular engineering mule → P2 binocular spatial-compute only after measured interface budgets close. Keep external host/neckband and bench power as first-class architecture options until local compute, battery, thermal and mass assumptions are proven. This is a risk-reduction recommendation, not a claim that monocular is intrinsically superior.

The key architectural observation is that an eyewear frame is both an enclosure and a metrology structure. Optical pupils, guide/combiner datums, outward cameras, IMU axes, optional eye-camera transforms, neural sensor placement, antenna keep-outs, cable bend/flex, thermal paths and centre of mass depend on the same mechanical state and repeatable assembly.

## 2. Product tiers

| Tier | Use | Core partition | Exit gate |
|---|---|---|---|
| P0 bench reference | Prove timing, calibration, command and optical path | External workstation/supply, rigid optical and sensor fixtures, deterministic local controller | Capture-to-photon trace, calibrated optical map and repeatable result after reassembly |
| P1 host-assisted monocular | Integrate packaging and task interaction under power/mass constraints | One near-eye channel, required cameras + IMU, local control island and modest SoC; heavy models and/or battery may be external | Matched baseline task; measured motion-to-photon, rail load, thermal, registration, and sensor-quality tests |
| P2 binocular spatial | Higher-end spatial display/eye-tracking target | Dual matched optical paths, paired sensors, local pose/render where timing requires, host assist if viable | Approved requirements close on actual hardware and multiple operating corners |

P0 is not a wearable product. P1 and P2 are exploratory profiles, not requirements.

## 3. Hardware/software partition

- Optical: display/source/driver; illumination, collimation or pupil formation; input coupling; guide/combiner; extraction and pupil expansion; eye-box reference; independent source disable.
- Mechanical/metrology: controlled bridge and lens datums; hinge and flex tolerances; repeatable sensor mounts; service access; thermal interfaces; antenna exclusion zones; mass moments; versioned coordinate frame.
- World sensing: outward cameras and IMU; optional depth/proximity; timestamped frame/sample counters and calibration IDs.
- Inward sensing: optional eye cameras and illumination; include privacy/indicator semantics, eye-safety review and data-governance controls.
- Neural/somatic sensing: contact/transducer; analog reference/protection and front-end; anti-alias; ADC/sample clock; buffer/DMA; signal-quality and preprocessing; task-conditioned decoder; interaction policy.
- Real-time control island: capture counters and epochs; watchdog; command schema/freshness/range/capability checks; source enable; fault latch; health and receipt journal. It remains independently safe when OS/model/host/network is absent.
- Application compute: visual tracking, pose, scene state, renderer, interaction model and task specialists; choose local SoC/DSP/GPU/NPU placement only after latency, memory traffic, sustained power and thermal measurement.
- External compute: phone/workstation/neckband/cloud may support heavy inference, training and content, but must not be required for local source disable or critical stabilization.
- Connectivity: four logical planes—payload, command/control, time/event, power/reset/safety. Keep bulk payload off the command lane. Clock joins preserve capture clock, epoch, mapping ID and uncertainty.
- Evidence/data: immutable raw artifacts and hashes; calibration/config/firmware/model/scene provenance; grouped dataset splits matching the generalization claim; test scripts and receipts.

## 4. Frame coordinates and transform lifecycle

Define a right-handed frame F0 on the bridge/mechanical datum only after the mechanical fixture owner approves axes. Every sensor/display transform records source and destination frames, calibration ID, covariance, hardware/geometry revision, validity domain and invalidation triggers. The CAD visualization in this release uses provisional dimensions only.

A frame, hinge, optical module, camera mount, firmware mode, sensor placement, gain/filter, clock reset or thermal excursion may invalidate some dependent transforms/calibrations. Never reuse a transform solely because the module serial number is unchanged; make its validity depend on the actual relevant configuration and environment.

## 5. Optical-engine/product co-design

Keep candidate families open until a task and numerical requirements are chosen: birdbath/reflective combiner; reflective/geometric waveguide; surface-relief diffractive guide; spatially varying metasurface; 1D geometric guide with freeform/pupil-splitting engine; volume holographic/engineered grating; or video-passthrough as a distinct product topology.

Every optical decision couples source/driver power, spectrum/polarization, FOV, eye relief, usable 2D eyebox, eye-plane luminance, transmission/ambient contrast, resolution/MTF, distortion, stray/ghost effects, thermal drift, mechanical tolerance and manufacturability. Rendered geometry is not diffraction physics or photometric evidence. The system must use a solver appropriate to the selected mechanism and calibrate it against pupil-position scans and real measurements. Source enable remains local and fault-safe.

## 6. Neural/BCI product strategy

For a first consumer/prosumer experiment, compare conventional input and IMU against a low-burden somatic modality such as sEMG when a task hypothesis supports it. Add EEG only if a measured task advantage justifies the acquisition burden. sEMG is peripheral neuromotor sensing, not cortical BCI. Invasive recording/stimulation remains a separate clinical and regulatory programme.

Signal acquisition quality is separate from task inference, model confidence, user intent and authority to act. Test input-referred noise vs source impedance, dynamic range, common-mode rejection, anti-alias, crosstalk, saturation/recovery, dropouts, motion and RF/display artefacts, clock stability and placement variability. Report false activation rate, abstention, cross-session/device/user performance, calibration burden and end-to-end latency, not only window-level accuracy.

## 7. Four-plane connectivity contract

1. Payload: image, tensor, audio and biosignal buffers carry shape/layout, units, source interval, content digest, ownership/lease and reset epoch.
2. Command/control: typed bounded instruction, configuration, cancellation, capability, health and receipt messages with reserved capacity.
3. Time/event: original capture time, clock ID, epoch, transform revision, uncertainty, sequence and trigger/cause relation. Host receive time is recorded separately.
4. Power/reset/safety: brownout/reset, watchdog, interlock, source-enable and fault-latch behavior are deterministic and locally enforced.

Candidate links include MIPI CSI-2 for supported camera endpoints, DSI-2 or a display bridge for local display, SPI/I3C for lower-rate sensor/control, qualified local synchronous interfaces for sample acquisition, USB4 or defined tether for lab expansion, BLE for low-rate peripheral/status, Wi-Fi for optional host compute, and Ethernet/IEEE 802.1AS-capable endpoints for fixed synchronized rigs. A standard peak-rate claim is not application bandwidth, bounded latency or proof that endpoint devices support the selected mode.

## 8. Co-design accounting and detected conflicts

Raw active display rate is number of eyes × width × height × refresh × bits/pixel. Camera and neural flows are computed separately. Capacity estimate equals raw rate times assumed overhead divided by target utilization. This excludes protocol effects not explicitly modelled. Internal image memory traffic must count repeated reads/writes/copies rather than only interface input/output.

First-order runtime is nominal battery Wh × usable fraction × DC/DC efficiency divided by sum of rail loads. Required nominal Wh is target runtime × rail load divided by usable fraction and conversion efficiency. Mass estimate based on pack specific energy omits BMS, enclosure, wiring, aging and operating derating.

Under the illustrative profile assumptions, P1 has 6.1 W rail load, 4 Wh pack, 2-hour target and 100 g target mass. Modelled runtime is about 27.7 minutes; the simple energy estimate for two hours is about 17.33 Wh and the resulting mass is about 161.8 g. Its unmeasured provisional latency allocation sums to 21 ms against 20 ms. P2 assumes 10.35 W and 8 Wh and shows a similarly strong conflict with the 2-hour/120 g pair. These results are scenario-driven contradiction tests, not measurements or performance predictions.

## 9. Calibration, verification and data

CAL-C0 reference instrument and traceability; CAL-C1 physical channel transfer; CAL-C2 clock/geometry registration; CAL-C3 model uncertainty calibration; CAL-C4 user/task adaptation; CAL-C5 environmental invalidation/revalidation. CMD-C0 through CMD-C3 remain the separate command-authority levels.

The vertical slice must correlate raw capture, clock mapping, calibration and geometry revisions, task/pose, command proposal/guard/receipt, measured optical output, rail loads and temperature. Inject host loss, stale timestamps, reset, buffer overflow, AFE saturation, calibration invalidation, thermal rise and source-disable faults. Preserve failures and raw hashes. A dataset split follows the claim: subject, session/day, device, placement, scene family or time block. Random windows from one recording are not independent evidence for cross-session claims.

## 10. Three-stage design lock and owner choices

Freeze L0 semantic/evidence interfaces after owner review; freeze L1 numerical budgets only after the chosen task and calibrated virtual-to-bench trace close; freeze L2 physical components and manufacturing geometry only after repeated measurements, uncertainty/tolerance analysis, DFM/DFT, reliability and cost review.

Owner decisions still required: first proof task and context; bench/wearable/hybrid target; monocular/binocular plan; FOV/eyebox/eye relief/brightness/transmission; runtime/mass/power/thermal targets; initial neural/somatic modality; available host/SoC/FPGA/AFE/ADC/display/camera boards; calibration instruments and human-data governance.

No trained intelligence model, final optic prescription, BOM, PCB layout, fabrication drawing, optical-safety classification, human study or physical product performance result is included. Model integration remains a future dependency; no model output may bypass local deterministic action authority.