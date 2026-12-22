# ORANTHRA Hardware Architecture Review — v0.5.0

**Status:** source-controlled review brief; engineering proposal, not a frozen product specification. **As of:** 22 December 2026.

## 1. Design thesis and freeze strategy

ORANTHRA should be developed as a calibrated spatial-HCI system, not as disconnected display, BCI, connectivity and AI demos. Its acceptance metric is a correct task completed with bounded latency, tolerable false activations, known uncertainty, recoverable faults and measured power/thermal cost. The product architecture is the coupled path from transducer and optical output through analogue/digital electronics, clocks, memory, transport, inference, interaction choice and a protected execution boundary.

Use three lock levels. **L0 — semantics/evidence:** freeze units, frame/clock conventions, event/command/measurement schemas, provenance classes, raw-data immutability, calibration references, engine-of-record and hardware authority. **L1 — interface budgets:** freeze channel/rate/latency/jitter/eye-box/FOV/power envelopes only after one chosen end-to-end use case closes with margin. **L2 — parts and geometry:** freeze waveguide/source, electrodes/AFE/ADC, FPGA/SoC, PHY, PCB, enclosure and suppliers only after correlated virtual-to-bench evidence and design-for-test/manufacture review. Freeze contracts fast; do not freeze an unmeasured component to satisfy a calendar.

## 2. Optical-engine architecture

The path is `source/display -> illumination/relay -> pupil-forming optics -> in-coupler -> waveguide/combiner -> pupil expansion/out-coupler -> eye box/eye pose -> observed virtual image`. A complete design includes source drive, colour/spectrum, polarization, coupler efficiency, propagation loss, pupil replication, stray-light/ghost paths, mechanical datums, eye relief, pupil swim, eye tracking, thermal path and source-enable interlock.

Keep at least three candidates until an actual user/task envelope is chosen: (A) birdbath/reflective combiner as a comparatively direct baseline; (B) diffractive or geometric waveguide for thin wearable packaging; (C) volume-holographic or other engineered coupler as a research option. Video passthrough is a different system architecture, not an equivalent combiner. The trade study must state FOV (H/V/diagonal), eye relief, usable 2D eye box, pixels-per-degree/MTF, distortion, luminance at the eye box, ambient contrast, colour/brightness uniformity, transparency, eye-tracking compatibility, power, face/temple heat, mass, alignment tolerance and manufacturability.

Do not compare unlike metrics: luminance (cd/m²), illuminance (lux), luminous flux (lm), radiometric power (W) and a dimensionless optical-efficiency metric are different. Store the measurement plane, spectral response, aperture, eye-pose, ambient condition, exposure and instrument uncertainty. Calibration should sweep a calibrated camera/photometer through x/y/z and eye rotation, using flat fields, grids, greys/colour ramps, edges, point/line patterns and near/far targets. Repeat after reassembly and over temperature and multiple units. Compare predicted-versus-measured residuals with uncertainty; a Blender render, USD stage or CAD cross-section cannot establish diffraction efficiency, MTF, eye safety or a prescription.

A render may show packaging and field-of-view envelope, while optical performance needs an architecture-appropriate ray/wave model (possibly grating/RCWA/FDTD capability) and calibrated bench correlation. The exact optical solver is intentionally unselected until the optical topology and license budget are decided. The optical source-enable must fail safe locally; loss of tracking, thermal fault, controller crash or model/network failure must not leave an uncontrolled source enabled. Map applicable IEC and risk standards only once the actual source, intended use and jurisdiction are known.

## 3. Neural-acquisition and BCI engine

Separate five functions: (1) electrode/sensor and skin/contact interface; (2) analogue protection/reference, low-noise differential AFE/PGA and anti-alias response; (3) ADC, timestamp/sample counter, DMA/ring buffer and integrity; (4) signal-quality/preprocessing/representation; (5) task-conditioned BCI/interaction inference. A sixth, independent command/safety gate controls whether a model proposal can cause an effect. Neural signal quality is not user intent, model confidence is not calibrated probability by default, and predicted intent is not permission.

For a first consumer/prosumer experiment, compare sEMG + IMU and a conventional input baseline (touch/keyboard/voice/gaze as relevant); add EEG only if the task provides a reason to expect benefit over peripheral/somatic sensing. sEMG is neuromotor, not cortical BCI. Intracortical/ECoG acquisition and stimulation must be a separate clinical/regulatory workstream, not assumed in the consumer design.

A 24-bit converter does not promise 24 effective bits or usable neural SNR. Measure input-referred noise versus bandwidth and source impedance, input range, common-mode rejection under realistic electrode mismatch, gain/offset/linearity, crosstalk, alias rejection, saturation/recovery, clock accuracy, sample drops, motion and mains/RF artefacts, electrode/contact variation, source/ground/return coupling, display/radio interference, temperature and power. Use a known electrical injection/source-impedance fixture before collecting people. Keep raw bytes and original sample indices; derived filtered/normalised features must carry the processing hash and parent record IDs.

The dataset split must match the generalization claim: hold out people for cross-subject, sessions/days for cross-session, device serials for cross-device, placements/donnings for re-donning, scene/asset families for simulation, and time blocks with a real gap for forecasting. Random windows from one continuous recording are not an independent test. Report false activations/hour or task, sensitivity and specificity when labels support them, task completion, abstention coverage, signal quality, sample loss, calibration burden, inference latency, across-user/session/device dispersion and confidence intervals. Consent, purpose limitation, privacy and access rules precede human collection. BIDS EEG and NWB are candidate format anchors, not proof a dataset is representative.

Each acquisition block carries channel map, ADC/gain/filter configuration, firmware hash, sample range, clock ID/epoch, timestamp uncertainty, dropped/duplicate counts, calibration bundle IDs, contact quality, raw SHA-256, units/layout, environment and label/event lineage. Each inference record carries model/input hashes, task and context, output hypothesis, uncertainty-calibration version, quality/abstention reason, latency and expiry. No model-generated command bypasses local authority.

## 4. Connectivity and timing fabric

Use four logical planes, possibly multiplexed physically:

1. **Payload:** camera frames, optical sensor data, neural blocks, tensors, rendered frames and assets. Describe shape, layout, units, interval and digest; use leased immutable/out-of-line buffers for bulk data.
2. **Command/control:** small task/descriptor/configuration, capability, cancellation, health, receipt and recovery messages. Protect this lane from bulk queue starvation.
3. **Time/event:** device-local monotonic ticks, capture point, clock identity, epoch, sync-transform ID, uncertainty, sequence and trigger/cause marker. Never overwrite original timestamps with host receive time.
4. **Power/reset/safety:** reset and brownout, watchdog, source-enable, power-domain health, fault latch and safe-state path. Network “connected” status is not evidence that power/interlocks are safe.

Budget raw payload first: `R_raw = channels * sample_rate * bits_per_sample`; image payload is `width * height * fps * bits_per_pixel`. Then include protocol framing, encoding, blanking, CRC/FEC, metadata, compression, bursts, DMA and target utilization. A rough buffer-stall limit is `T_stall = buffer_bytes * 8 / consumed_bits_per_second` before reserved space/metadata. Worst-case queueing, p95/p99 latency, timestamp uncertainty, reset epochs, clock drift, link loss and backpressure matter as much as peak throughput.

MIPI CSI-2/D-PHY/C-PHY are candidates for supported local sensor links; DSI-2/DisplayPort bridges for display; A-PHY for qualified longer-reach automotive-style sensor links if the endpoints/cable/profile actually support the intended mode; PCIe for local accelerators subject to DMA/IO coherency, board SI/PI, power and routing; USB4 for lab/external expansion; Ethernet/802.1AS endpoints for a fixed synchronized bench when measured need warrants it; BLE for low-rate peripheral data only with bounded stale-data behaviour; Wi-Fi/cloud is optional and never a required reflex path. Standards maxima do not imply application throughput or deterministic deadlines. See official [MIPI A-PHY](https://www.mipi.org/specifications/a-phy), [PCIe 7.1](https://pcisig.com/specification/pci-express-base-specification-revision-71), [USB4](https://usb.org/usb4), and [IEEE 802.1ASed-2026](https://standards.ieee.org/ieee/802.1ASed/11749/) references; confirm exact endpoint silicon and support before selection.

For every clock join, retain a calibrated mapping plus uncertainty and validity interval. On reset/step/holdover failure, roll to a new epoch and mark cross-epoch ordering ambiguous unless a valid mapping exists. Test source reset, time-master loss, asymmetry, drift, queue saturation, dropped frames, descriptor reuse, stale buffers and lost acknowledgement after a possible side effect. The latter is `UNKNOWN` until reconciled, never blindly replayed.

## 5. Virtual graphics and physics

Use OpenUSD as composition/interchange and stable scene identity, not as a physics solver. Blender authors/inspects geometry and visuals; Isaac Lab/Isaac Sim runs the selected task/robot physics and learning backend; Unreal may host interactive real-time presentation. Every experiment manifest pins source/asset hashes, units/frames, engine and exact backend, integrator/timestep/substeps, contact/friction models, sensor/noise models, seed, rendering settings, timebase, outputs and authority by state variable. PhysX/Newton/other backend outputs are not presumed equivalent. CAD/rendering, circuit, optical diffraction, neural analogue acquisition and robot physics validate different physical quantities.

Recommended fidelity ladder: M0 schemas and task contract; M1 analytic/synthetic golden trace; M2 analog/circuit model; M3 geometry/ray-optics; M4 thermal/structural/EM analysis; M5 RTL/formal checks; M6 integrated digital-twin co-simulation; M7 instrumented bench; M8 replicated user/task comparison. Advancement requires a stated exit criterion; passing M1 is not evidence for M7. The target toolchain is version-pinned in `toolchain/toolchain.lock.yaml`; Blender 5.2.5 LTS is the proposed production baseline with 5.3.0 as compatibility probe, OpenUSD target 26.11.1 and Isaac Lab 3.0.x as the task framework. In the current authoring runtime Blender, Isaac Lab/Sim, a standalone USD runtime/parser, FreeCAD/Gmsh, circuit simulators, HDL/formal and OpenROAD were not installed; scene scripts are supplied but those engines are not claimed to have run.

## 6. Calibration and dataset contract

The shared hierarchy is `CAL-C0` reference instrument/traceability; `CAL-C1` physical channel transfer; `CAL-C2` clock/geometry/registration; `CAL-C3` model probability/uncertainty; `CAL-C4` user/task adaptation; `CAL-C5` environment-driven invalidation/revalidation. Command authorities are a separate namespace `CMD-C0..CMD-C3`. A higher calibration level cannot substitute for a missing lower one. Each record stores kind/level, instrument IDs and traceability reference, device/firmware/config/geometry hash, measurand/units, range, coefficients and covariance, uncertainty components/correlation, raw parent hash, method, validity, status, reviewer role and re-calibration triggers.

For `y=f(x)` with covariance `Sigma_x`, first-order standard uncertainty is `u_c^2 = J Sigma_x J^T`. Preserve covariance terms; do not simply RSS correlated errors. Use Monte Carlo for nonlinear/non-Gaussian propagation where tails/thresholds matter. The CPU-only demonstration uses a deterministic synthetic affine fixture to test fit and schema behaviour; its coefficients are not hardware specifications. Raw records remain immutable; derived records are linked by hash and transform version. Keep evidence class (`analytic`, `synthetic`, `simulated`, `public_imported`, `measured_bench`, `measured_user`, `derived`, `independently_reproduced`) distinct from verification state.

## 7. Experiment programme and rapid publication

First owner decision: choose one vertical slice and a numerical requirements envelope. A practical proof task is a low-risk hands-free pointer/selection or guided assembly scenario where sensor events are time-aligned with a spatial scene and an optional low-complexity display. Run matched baselines: conventional input; single modality; sensor fusion; static vs adaptive interaction policy; model/offline and model-unavailable modes; CPU-only software reference versus hardware path. Declare task, sample size/seeds, exclusions, metric boundaries, split strategy, statistical plan and kill criteria before tuning. Keep the final test set locked; preserve negative results.

Minimum first cycle: calibrate injected electrical test source and ADC path; capture immutable raw stream and quality metrics; fit/verify calibration with residual/uncertainty; validate clock and event alignment; build a stable OpenUSD task scene; replay deterministic traces; run a bench correlation; inject stale timestamp, buffer overflow, link loss, reset and unsafe output faults; compare accepted-task quality and total system cost. Optical work adds pupil sweep, photometry and thermal repeatability; neural work adds no-neural/sEMG/EEG baselines plus cross-session evaluation; connectivity work adds end-to-end latency tails, clock error and backpressure measurements.

Ship quickly in two tracks: (A) publish the architecture/design-study paper now with all claims clearly labelled and a reviewed source list; (B) freeze L0 schemas and start the calibrated vertical slice. Publish a methods/data protocol after calibration and a performance paper only after repeatable matched-baseline measurements and independent reproduction. The current package passes local software/contract/synthetic tests, but it does not contain measured optical/neural/network hardware results or a trained intelligence model.

## 8. Immediate owner decisions

1. First proof task and user environment.
2. Product topology: wearable, bench/robot spatial station, or hybrid.
3. Initial modality and a success metric against conventional input.
4. Optical mode/FOV/eye box/eye relief/brightness/power target.
5. Target SoC/FPGA/AFE/ADC development hardware and metrology available.
6. Latency and false-activation bounds, safety class and failure fallback.
7. Human dataset governance and publication/privacy boundary.

The intelligence model is deliberately an integration dependency, not guessed here. Once the actual artifacts are supplied, map its roles to the versioned state/inference contract; keep inference proposals separate from hardware authority and benchmark the toned-down deployment model against the same held-out, calibrated task suite.
