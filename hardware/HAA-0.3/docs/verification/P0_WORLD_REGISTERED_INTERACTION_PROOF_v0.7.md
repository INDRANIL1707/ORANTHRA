# P0-PRF-01 — World-Registered Interaction: Virtual-to-Physical Proof Protocol v0.7

**Status:** proposed first integrated proof task; task and acceptance thresholds require owner approval.  
**Evidence class:** test design only. No Blender, Isaac, optical solver or physical bench execution is claimed.  
**Safety boundary:** artificial eye/pupil fixture only. No near-eye human operation until an independent optical-safety assessment and applicable regulatory review.

## 1. Question the experiment must answer

Can the integrated optical/HCI system maintain a world-registered visual presentation under controlled head/device motion with lower registration error and acceptable end-to-end latency than a conventional head-/screen-locked presentation, while remaining correctly inhibited when pose, clock, calibration, optical state or thermal validity is lost?

The proof is not “does a 3D marker render?” It is whether a physical display presents content in the correct frame, at a bounded age, against independently measured geometric and temporal references, through a known optical path.

## 2. Selected P0 vertical slice

**Task:** display one high-contrast fiducial/reticle anchored to a calibrated target in a static laboratory scene while a rigid headform/device fixture follows a controlled six-degree-of-freedom or reduced angular trajectory.

Initial P0 simplification:
- external workstation and power supply;
- one outward camera and one IMU with native timestamp/counter capture;
- one candidate optical output channel and display controller;
- rigid device/headform fixture with defined F0 datum;
- calibrated motion stage or optical tracker providing independent pose reference;
- artificial pupil/eye-plane fixture;
- photodetector for physical output-transition timing;
- optional second camera for target/overlay registration measurement;
- independent source-disable observer/interlock.

The first pass can use a reduced angular trajectory if the full six-degree-of-freedom fixture is not available. Any reduction must be explicitly declared and must not be presented as full head-motion qualification.

## 3. Competing conditions

| Condition | Presentation mode | Purpose |
|---|---|---|
| C0 | fixed screen/head-locked reticle | conventional baseline and optical-path control |
| C1 | world-registered reticle using camera/IMU pose and local late-latching | candidate integrated architecture |
| C2 | deliberately stale/uncertain pose or invalid calibration injected | verify correct degradation/inhibition, not visual quality |

C0 and C1 must use the same optical assembly, display mode, fixture, brightness target and measurement geometry wherever possible. C2 is a fault condition, not a performance contestant.

## 4. Hypotheses and falsifiers

**H1 — registration:** C1 reduces target-relative angular registration error over the declared motion envelope compared with the best valid C0 baseline, after accounting for measurement uncertainty.

**H2 — temporal integrity:** C1's measured capture-to-photon distribution and pose age satisfy the owner-approved task envelope; output does not silently use stale or cross-epoch pose.

**H3 — degradation correctness:** invalid clock, stale pose, calibration invalidation, optical state fault or interlock inhibition causes a declared non-world-locked fallback or no-op before an invalid overlay is presented.

**H4 — thermal/mechanical stability:** measured thermal and reassembly changes either remain within the approved registration budget or trigger the required calibration invalidation and requalification.

Reject or narrow the architecture hypothesis if C1 does not outperform the simpler baseline after uncertainty, if latency/pose-age tails exceed the task envelope, if the method improves only simulator metrics, or if the added sensors/calibration burden outweighs the measured task benefit.

## 5. Level V — virtual/executable proof

The virtual level is a controlled model/replay proof, not a direct physical experiment.

### V1 geometry and scene
- Use the parametric P0/P1 envelope and a defined F0 datum.
- Compose camera, IMU, target, eye-plane, optical output and moving fixture in a versioned scene.
- Retain asset hashes, scene units, coordinate frames, material assumptions and transform covariance.
- Blender may be used for assembly geometry, hinge animation and visualization; it is not an optical diffraction solver.

### V2 sensor and motion replay
- Generate or import a deterministic trajectory with source counters/timebase and reference pose.
- Replay camera/IMU events with declared noise, drift, exposure interval, dropout and reset scenarios.
- Use a robotics simulation engine only for the aspects it can model; Isaac is not an optical propagation solver.

### V3 runtime/dataflow
- Execute the same typed event and presentation contracts used by the local reference path.
- Validate source timestamp, epoch, pose covariance, plan expiry, target frame and optical state.
- Inject sensor gaps, pose delay, wrong epoch, calibration invalidation and workload contention.
- Compare C0 and C1 against the same scene/trajectory.

### V4 model correlation preparation
- Export predicted registration residual, pose age, capture-to-photon stage schedule, geometry drift and thermal node state.
- Freeze assumptions and predicted distributions before direct measurement.
- Treat synthetic values as synthetic; do not tune model parameters to the physical run and then call the same run an independent validation set.

**Virtual-level exit:** a deterministic replay produces identical state decisions for identical inputs, all invalidation cases behave as specified, and the virtual prediction package is frozen for comparison. It does not prove optical throughput, eye-box, physical photon latency, mechanical fit, signal quality or safety.

## 6. Level P — direct physical bench proof

### P1 instrument chain
- calibrated motion/angle reference or tracker for fixture truth;
- camera/IMU native timestamp and trigger capture;
- hardware trigger distributor and calibrated channel skew;
- independent photodetector observing actual eye-plane optical transition;
- optical/registration measurement camera or calibrated angular target apparatus;
- per-rail voltage/current/power measurement;
- spatial temperature sensors at display/optical module, compute island, bridge/temple and ambient nodes;
- instrument pre/post assurance records and run manifest.

### P2 measured boundaries
1. reference fixture motion to sensor exposure midpoint;
2. sensor exposure to validated pose and covariance;
3. pose publication to presentation admission;
4. admission/late-latch to display scanout;
5. scanout to detector-observed photons;
6. reference target to measured eye-plane overlay angular residual;
7. thermal and mechanical state to registration residual and calibration validity.

Use one trace ID across events, but preserve native clock, epoch and clock-mapping uncertainty. Measure trigger path distribution/cable skew. Host receive time is not sensor capture time.

### P3 experiment sequence
1. verify fixture, F0 datum, optical axis and eye-plane alignment;
2. perform pre-run instrument assurance checks;
3. calibrate native clocks/trigger offsets and confirm epoch transitions;
4. measure static target/overlay alignment and photometric state;
5. run C0 with controlled fixture motion;
6. run C1 with identical trajectory and target;
7. inject bounded motion-speed/acceleration changes, camera dropout and IMU bias/drift;
8. inject stale pose, clock reset, calibration invalidation and optical/interlock fault;
9. repeat after controlled thermal stabilization and documented reassembly;
10. perform post-run checks, hash raw data and close the manifest.

Do not select sample count by convenience. Derive it from measured repeatability, target uncertainty, desired precision and a pre-registered statistical decision rule. Preserve all rejected, dropped, late and failed trials.

## 7. Metrics

| Metric | Definition / boundary | Evidence needed |
|---|---|---|
| Angular registration error | target-relative angular difference between requested world anchor and measured eye-plane output | calibrated pose/target/eye-plane geometry with covariance |
| Capture-to-photon latency | detector photon transition time minus declared sensor capture event | calibrated hardware trigger/timebase and photodetector |
| Pose age at display | display submission time minus pose source time plus uncertainty | source-time mapping, epoch and decision time |
| Clock/trigger uncertainty | mapped time offset/skew and uncertainty at each endpoint | reference counter/time interval measurement and trigger calibration |
| Late/stale presentation rate | fraction of plans rejected or presented outside freshness/deadline envelope | immutable decision/event log |
| Tracking dropout and recovery | missing/invalid pose intervals and requalification duration | native sample counters and pose-quality receipts |
| Optical state validity | quality, calibration, scanout and interlock state per frame | OpticalStateReport plus independent interlock observation |
| Power/energy | rail energy per accepted task and idle/burst/sustained profile | synchronized voltage/current trace |
| Thermal registration drift | transform/overlay residual versus spatial temperature state | calibrated thermal and geometry measurements |

Report p50/p95/p99, observed maximum, trial count, uncertainty, dropped/late outcomes and operating condition. An observed maximum is not WCET.

## 8. Acceptance and stop rules

No numerical threshold is frozen in this protocol. Before collection, the owner must approve:
- the motion envelope and reference frame;
- target angular-error tolerance;
- maximum pose age, clock uncertainty and capture-to-photon deadline;
- minimum success fraction and confidence/uncertainty decision rule;
- optical-quality and interlock validity;
- thermal operating limits and registration invalidation rule.

Stop/quarantine if instrument pre/post checks fail, calibration chain is invalid, native clock epoch is unknown, raw data cannot be bound to the manifest, device configuration differs, optical detector saturates, the artificial-eye fixture is outside the declared geometry, or source-disable/interlock is not independently verified.

## 9. Scope separation

This protocol does not prove:
- waveguide diffraction efficiency, polarization, eyebox, MTF or full-field optical prescription;
- neural decoder performance or user intent accuracy;
- general HCI usability or human comfort;
- battery-runtime compliance;
- manufacturing yield, fatigue or lifetime;
- integrated AI benefit or novelty by itself.

Those require separate sub-proofs tied to the same configuration and evidence lineage.
