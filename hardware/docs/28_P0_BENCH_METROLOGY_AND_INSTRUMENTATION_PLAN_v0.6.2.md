# P0 Bench Metrology, Instrumentation and Traceability Plan v0.6.2

**Status:** laboratory preparation protocol. No instrument has been selected, no calibration chain has been acquired, and no physical measurement has been made. This plan is not an optical-safety assessment or certification.

## 1. Purpose and boundary

P0 is the external-workstation, external-power, rigid-fixture reference mule. Its purpose is to close one correlated physical path before trying to satisfy wearable mass, battery and thermal constraints:

**physical event → sensor capture → calibrated time/geometry state → deterministic command decision → display/optical output → measured photons and receipt.**

The bench is a metrology system as much as a product prototype. The same run must tie each reported measurand to:
- the exact device, fixture, optical assembly, sensor, firmware and software configuration;
- a defined measurand and measurement boundary;
- the working instrument and its calibration/reference chain;
- clock source, trigger, epoch and uncertainty;
- relevant geometric frames and calibration dependencies;
- uncertainty components, covariance assumptions and validity domain;
- immutable raw data and reproducible analysis.

A calibrated instrument alone does not make a result traceable or fit for purpose. Traceability applies to the measurement result, supported by a documented unbroken calibration chain with uncertainty at each link. Fitness for purpose additionally requires the resulting uncertainty to be sufficiently small for the actual requirement.

## 2. P0 architecture

The physical bench should be partitioned into five connected but independently auditable planes.

| Plane | Bench elements | Required boundary |
|---|---|---|
| Optical/mechanical | Display/source, driver, relay/coupler/guide/combiner candidate, exit-pupil fixture, artificial eye/pupil stage, datum fixture | Optical axis, eye plane, pupil coordinates, source-enable and assembly revision |
| Acquisition | Outward camera(s), IMU, optional eye sensor, neural/somatic AFE test fixture | Native sample/frame counters, exposure midpoint, source clock and calibration IDs |
| Time/trigger | Common trigger generator/distributor, reference counter/time interval measurement, device clock capture | Trigger identity, edge polarity, delay/skew calibration, epoch and uncertainty |
| Compute/control | Workstation, candidate SoC/FPGA/control island, DMA/network endpoints, deterministic command validator | Stage start/end events, queue/fence/blocking, configuration hashes, receipts |
| Metrology/electrical/thermal | Photodetector, spectroradiometer/photometer, calibrated motion fixture, power analyzer, voltage/current probes, temperature sensors, DAQ | Instrument IDs, calibration records, range, bandwidth, loading, placement and uncertainty |

Do not connect an instrument because it has a convenient connector. Its spectral/range response, bandwidth, input loading, timing behavior, sampling, dynamic range and calibration uncertainty must suit the measurand.

## 3. Instrument classes and selection requirements

No vendor or model is prescribed. Select instruments against the owner-approved requirement and uncertainty budget.

### 3.1 Optical and photometric chain

- **Photodetector / calibrated photometer:** measure source or eye-plane temporal output. Characterize spectral responsivity, linearity, dark signal, aperture, angular response, bandwidth, saturation and calibration uncertainty.
- **Spectroradiometer:** measure spectral power distribution and chromaticity over the defined pupil/field/temperature grid. Record wavelength calibration, wavelength resolution, stray-light limits, integration time, cosine/angular response and calibration date.
- **Angular/position fixture:** map horizontal/vertical field and pupil/eyebox behavior. Record stage calibration, axis orthogonality, backlash, encoder resolution, fixture repeatability and coordinate transform.
- **MTF/PSF target and camera or optical bench:** characterize image quality at the defined eye plane. Report the target, focus, sampling, contrast transfer, field points and processing method. A rendered image is not a measured MTF.
- **Independent source-disable observer:** photodiode or other appropriate sensor, separate from the control command path, to measure whether optical emission ceases under fault injection.

The reported optical field is not one scalar. Where applicable, preserve the measurement grid over field angle, wavelength, pupil position and temperature. Report the exact definition of FOV, eye relief, usable eyebox, transmission, luminance, colour, distortion and MTF. Never substitute source-driver current or nominal emitter output for eye-plane radiometry.

### 3.2 Time and trigger chain

- Common trigger source with known edge timing and fan-out behavior.
- Reference counter/time-interval measurement or equivalent calibrated timing instrument.
- Electrical probes at the source, acquisition endpoints and photodetector output.
- Device-native timestamp capture for each sensor/processor; do not overwrite native clocks with host receive time.

Measure cable/distribution delay, channel skew, threshold walk, trigger edge quality, device capture offset, drift, timestamp quantization and reset behavior. A fan-out tree with unequal cable lengths or buffers can create measurable skew. Store a calibration for every relevant trigger path.

The common trigger aligns selected physical events; it does not eliminate device clock drift. Each native clock retains a calibrated mapping, residuals, epoch, validity interval and uncertainty. A reset creates a new epoch. Cross-epoch joins are rejected until a new mapping is qualified.

### 3.3 Electrical and neural/somatic acquisition

- Calibrated waveform/function generator or equivalent source for known differential/common-mode signals.
- Precision source impedance network and safe test fixture for the chosen AFE input.
- Oscilloscope/DAQ with sufficient bandwidth, sample rate, dynamic range and calibrated timebase.
- Current/voltage/power measurement for the AFE, ADC, controller and relevant rails.

Test gain/offset, input-referred noise under declared source impedance and bandwidth, common-mode rejection under a defined fixture, anti-alias behavior, channel crosstalk, saturation and recovery, sample-counter continuity, dropped blocks, DMA ownership, clock drift and reset. This characterizes the acquisition chain; it does not establish user-level decoding or BCI performance.

Use a calibrated electrical simulator/phantom first. Human data is a separate protocol requiring appropriate ethics, consent, privacy, data governance and safety review.

### 3.4 Power and thermal chain

Measure each relevant rail with a voltage/current instrument whose bandwidth and dynamic response capture startup, transients and steady-state load. Record probe shunt burden, current-sense bandwidth, integration and synchronization with workload events.

Use appropriately calibrated contact sensors and/or IR thermography. For IR methods, record emissivity assumptions, reflected apparent temperature, viewing angle, distance, spatial resolution and surface preparation. A single package sensor is not a spatial thermal map. Temperature sensors must be located at defined optical, compute, battery, frame/temple and ambient nodes.

### 3.5 Geometry and mechanical state

Use calibrated fiducials and an appropriate coordinate metrology method (CMM, optical tracker, calibrated stage or equivalent). Preserve:
- F0/frame datum definition and revision;
- source/guide/combiner/display and eye-plane frames;
- camera/IMU and optional eye-sensor extrinsics;
- fixture/remount/hinge state;
- measurement point coordinates and covariance;
- temperature and loading state during measurement.

A static transform residual does not bound motion-induced registration error. Dynamic timing and geometry must be combined using the clock/pose uncertainty model already proposed in v0.6.1.

## 4. Calibration and measurement assurance

For every instrument or transfer standard, record:
- unique identifier and instrument configuration;
- calibration certificate/report identifier and exact reference chain;
- calibration date, validity/interval policy and environmental conditions;
- calibration points/range, correction coefficients and covariance/uncertainty;
- firmware/software and measurement mode;
- pre-run and post-run verification checks;
- acceptance/rejection state and any drift or overload observed.

Perform a pre-run check immediately before a measurement campaign and a post-run check after it, using the same defined assurance procedure where practical. If the pre/post check fails, quarantine the affected run and determine the interval over which results may be invalid. Do not retroactively label a run traceable merely because an instrument certificate exists.

CAL-C0 is instrument/reference traceability; CAL-C1 is physical channel transfer; CAL-C2 is time/geometry registration; CAL-C3 is model uncertainty calibration; CAL-C4 is user/task adaptation; CAL-C5 is environmental revalidation. Keep CMD-C0..CMD-C3 separate from these measurement levels.

## 5. Uncertainty model

For a measurand \(y=f(x_1,\ldots,x_n)\), first-order propagation is

\[
u_c^2(y)=J\Sigma_xJ^\mathsf{T}+u_{\mathrm{model}}^2,
\]

where \(J\) is the sensitivity/Jacobian row, \(\Sigma_x\) contains input variances and covariances, and \(u_{\mathrm{model}}\) is a separately justified model term. For independent inputs this reduces to root-sum-square propagation; correlated inputs require the covariance cross terms.

Classify uncertainty components by their evaluation method:
- Type A: statistical evaluation from observations or fitted models.
- Type B: evaluation using other information such as calibration reports, specifications, reference data or prior knowledge.

Type A does not mean “random error” and Type B does not mean “systematic error”; the distinction is how the component is evaluated. Correct identified biases where justified and retain the uncertainty of the correction. Record distributions/coverage assumptions when Gaussian approximation is not justified.

Report standard uncertainty and, when needed, expanded uncertainty \(U=k u_c\), with the coverage factor and rationale stated. Do not assume \(k=2\) without considering the output distribution and effective degrees of freedom. Preserve covariance between common datums, instruments, timing paths and shared fitted parameters; do not assume independence merely to simplify a calculation.

The uncertainty budget is measurand-specific. Separate budgets are needed for eye-plane luminance, spectral quantities, FOV/eyebox geometry, MTF, trigger skew, clock mapping, capture-to-photon latency, power, temperature, transform registration and AFE transfer.

## 6. P0 measurement sequence

### P0-M00 — configuration and safety preflight
Freeze task revision, fixture drawing/hash, optical configuration, hardware/firmware/software hashes, calibration dependencies, instrument ranges, safety interlocks and declared operating envelope. Keep the optical path on an artificial eye/pupil fixture. Near-eye use is prohibited until a qualified eye-safety assessment and appropriate review are complete.

### P0-M01 — reference and fixture verification
Run prechecks for all instruments. Verify frame datum, fixture alignment, stage axes, trigger fan-out and cable delays. Capture fiducials and an initial independent geometry record.

### P0-M02 — static optical characterization
Measure source stability, eye-plane radiometry, spectrum/colour, FOV and pupil/eyebox maps on a predeclared grid. Record raw samples, dark/background data, reference readings, environmental state and the complete uncertainty budget. Repeat selected points to estimate repeatability.

### P0-M03 — optical quality and assembly repeatability
Measure defined MTF/PSF and distortion fields. Disassemble/remount only under a documented procedure; repeat the datum and pupil map. Estimate within-setup repeatability separately from between-assembly variation.

### P0-M04 — native clock and trigger calibration
Capture a common trigger at every relevant endpoint. Estimate offset, skew/drift, jitter, quantization and distribution-path asymmetry. Inject clock resets and verify epoch change plus cross-epoch rejection.

### P0-M05 — acquisition-chain characterization
Inject known electrical signals into the AFE/ADC test fixture. Characterize gain, offset, noise, frequency response, anti-alias, crosstalk, saturation/recovery, sample gaps and reset. Preserve raw input/output waveforms and source calibration.

### P0-M06 — physical capture-to-photon path
Use a controlled physical stimulus/trigger observable at the acquisition boundary and an independently measured optical transition at the detector. Record every internal stage without treating software timestamps as the reference truth. Measure end-to-end latency distributions and uncertainty across workload/queue conditions.

### P0-M07 — power/thermal coupling
Run declared idle, startup, steady and burst duty cycles. Synchronize rail measurements and spatial temperature traces to the workload. Repeat at declared ambient/fixture conditions; correlate optical output and frame/eye-plane geometry drift.

### P0-M08 — overload and fault response
Inject payload bursts, accelerator/memory load, host/radio loss, stale frames, sensor saturation, queue overflow, clock reset, DMA faults and controlled brownout using the relevant safe test fixture. Observe cancellation, source disable, safe mode, command receipts and calibration invalidation.

### P0-M09 — postchecks and closure
Repeat the instrument assurance checks. Hash all raw data and derived outputs. Review failures and exclusions before any aggregation. Close the run only when instrument state, calibration lineage, software/configuration and uncertainty records are complete.

## 7. Sampling, repeatability and statistical design

Choose sample count from the required uncertainty, expected variability and desired statistical power/precision; do not select an arbitrary number of runs and call it sufficient. Randomize or block operating conditions when drift/order effects are plausible. Distinguish:
- repeated samples within one assembly;
- repeated fixture/reassembly cycles;
- repeated devices or modules;
- repeated environmental cycles;
- repeated operators or independent laboratories.

These estimate different variance components. Preserve all failures, retries, outliers and exclusions with reasons. The observed maximum over finite trials is not a deterministic worst-case bound.

For dynamic latency, report p50/p95/p99, observed maximum, trial count, uncertainty, load/thermal condition and all dropped/late events. For static maps, report the grid and per-point uncertainty, not only one global mean. For safety-related disable, separately report command-to-disable and fault-onset-to-disable; the former does not prove the latter.

## 8. Immutable run package

Each run package contains:
1. manifest conforming to hardware/schemas/p0_bench_trace_manifest.v0.6.2.schema.json;
2. instrument register and calibration certificates/references;
3. pre/post assurance data;
4. raw data with SHA-256 digest and media type;
5. configuration/firmware/software/scene/model hashes;
6. clock, trigger and coordinate/calibration records;
7. analysis scripts, pinned dependencies and generated reports;
8. measurand definitions, uncertainty budgets and exclusions;
9. trial-level result and failure receipts;
10. independent reviewer and disposition.

Never overwrite raw artifacts. Derived artifacts point to exact parent hashes and tool revisions. A file upload without the matching run manifest is not an accepted measurement record.

## 9. Acceptance and stop rules

No numerical pass threshold is invented in this document. For each measurand, the owner must define a requirement \(R\), method, coverage and decision rule before data collection. The reviewer must account for measurement uncertainty when deciding conformity; a result whose uncertainty straddles the acceptance boundary is not an unqualified pass.

Stop a run and quarantine affected results if:
- an instrument is outside calibration validity or fails pre/post checks;
- trigger/timebase or coordinate calibration is invalid;
- the device configuration differs from the manifest;
- detector or ADC saturation/clipping invalidates the measurand;
- a reset/overrun/overflow destroys required provenance;
- the safety fixture/interlock is not in its declared state;
- raw data cannot be linked to the exact analysis and calibration parents.

## 10. References and limits

- NIST, “Metrological Traceability: Frequently Asked Questions and NIST Policy,” https://www.nist.gov/metrology/metrological-traceability. Traceability is a property of a measurement result and requires a documented calibration chain with uncertainty; it does not by itself establish fitness for purpose.
- NIST Technical Note 1297, “Guidelines for Evaluating and Expressing the Uncertainty of NIST Measurement Results,” https://www.nist.gov/pml/nist-technical-note-1297. It distinguishes Type A and Type B by evaluation method and addresses combined/expanded uncertainty.
- NIST Technical Note 2156, “Metrological Traceability Frequently Asked Questions and NIST Policy,” DOI: https://doi.org/10.6028/NIST.TN.2156. It describes pre- and post-measurement checks and documentation of transfer measurements.
- ORANTHRA hardware experiment protocol v0.5 and optical engine requirements/test matrix v0.5 remain applicable and are extended, not replaced, by this document.

This is a protocol proposal. It does not claim an accredited laboratory, NIST-traceable measurement, qualified eye-safety procedure, selected instrument, completed P0 campaign or measured product result.
