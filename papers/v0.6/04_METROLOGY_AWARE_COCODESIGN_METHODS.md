# Metrology- and Thermal-Aware Co-Design of Spatial-Computing Eyewear

**Status:** methods and architecture paper draft v0.1. No physical product result, novel optical component, neural decoding performance or hardware advantage is claimed.  
**Programme:** ORANTHRA Hardware R&D v0.6.x, aligned with the ORANTHRA v0.20 platform and the v0.21 RHWCC–RDC organisation bridge.

## Abstract

Spatial-computing eyewear couples optical, mechanical, sensing, timing, power, thermal and interaction subsystems through a common physical assembly. Component-wise design can miss correlated changes: frame flex or temperature can perturb both optical and sensor-to-world registration; clock skew becomes spatial error during motion; display, cameras and compute compete for battery, thermal and link budgets; and reassembly can invalidate calibration without changing a module serial number. This paper proposes a metrology-spine method for product-level co-design. It represents datums, sensors, optical references, clock domains and calibration records as a typed dependency graph; propagates transform and time uncertainty with explicit covariance; models thermal state as a spatial network that conditions geometry validity; and evaluates product profiles through critical-path timing, per-link capacity, duty-cycle energy and staged hardware gates. A P0 calibrated bench reference, P1 host-assisted monocular mule and conditional P2 binocular progression are specified as a falsifiable engineering sequence. Existing scenario arithmetic exposes conflicts in illustrative P1/P2 profiles, but the numbers are assumptions, not measurements or requirements. The contribution is a proposed integration and verification method whose utility must be compared against simpler configuration/calibration management and validated on a physical bench.

**Keywords:** near-eye display; spatial computing; metrology; optical calibration; sensor fusion; clock synchronization; thermal drift; interface control; hardware/software co-design.

## 1. Introduction

A near-eye computing system has no single isolated “optical subsystem” or “sensor subsystem.” The mechanical bridge and frame define a shared reference for guide/combiner position, exit pupil, outward cameras, inertial axes, optional eye cameras and user-facing transducers. These channels are connected to analogue and digital acquisition, compute, transport and rendering pipelines. The displayed image is only correct if these paths remain geometrically and temporally consistent at the eye.

A static transform measured on a fixture does not by itself guarantee a world-registered overlay after remounting, hinge cycling, thermal rise or clock reset. Nor does a nominally fast inference engine guarantee low motion-to-photon latency: exposure, readout, queueing, sensor fusion, prediction, rendering, scanout and uncertainty in cross-device time all contribute. A single scalar “temperature” and an aggregate bandwidth figure are inadequate representations of local physical constraints.

The v0.6 product architecture therefore treats the frame as both enclosure and metrology structure, keeps external host/power options open, and stages P0 bench, P1 host-assisted monocular and P2 binocular hardware. The aim of this paper is to formalize the coupling and make the design process reproducible rather than to select a final commercial part topology.

## 2. Related work and evidence boundaries

Near-eye optical results demonstrate that different architectures occupy different regions of the FOV/eyebox/thickness/efficiency space. Yun et al. report a metasurface dual-layer waveguide prototype with 30° FOV, an 8 × 8 mm² eyebox, 1.5 mm thickness and a reported average luminance efficiency of 1,938 nits/lm. These values belong to that prototype and measurement definition, and do not imply a wide-FOV consumer-ready solution. Chen et al. report a five-channel 2D pupil-expanded waveguide with 109° diagonal FOV, 10 mm eye relief, a 6.2 × 6.2 mm² exit pupil and 54% pupil uniformity. These architectures and metrics are not directly comparable without matching luminance plane, spectrum, efficiency definition, pupil geometry, eye relief, image quality and conditions.

Somatic interaction work also shows the need to define the task and sensing modality. SilentWear reports a restricted eight-command silent-speech task using 14 differential EMG channels; its reported inter-session accuracy is lower than its cross-validated condition, and it reports low inference energy/latency for its MCU implementation. This is evidence for an edge somatic baseline, not continuous unconstrained speech or arbitrary thought decoding. Imagined-speech EEG reviews identify protocol, prompt/label, acquisition and cross-user/session generalization as major difficulties. Therefore a consumer receiver must separate EMG silent articulation, EEG imagined speech, motor imagery, gesture and conventional input in both protocol and claims.

The relevant literature is not proof of ORANTHRA performance. All product profiles in the current co-design branch are explicitly labelled assumptions/derived scenarios. No physical optical, neural, power, thermal, mechanical or RF measurement is included.

## 3. System and calibration model

### 3.1 Assembly and metrology graph

Represent the physical assembly as a directed graph \(G_m=(V_m,E_m)\). Vertices are physical datums, sensors, optical surfaces, display references, electrical acquisition boundaries and thermal measurement sites. An edge is a calibrated relation between named coordinate frames, not an unqualified rigid connection.

A calibration record for an edge stores

\[
\mathcal C_e=(id,F_a,F_b,T_{a\leftarrow b},\Sigma_T,
clock/epoch,CAL\_id,h_{geometry},h_{config},V,I).
\]

The fields include the transform, covariance, clock relation, calibration identifiers, geometry/configuration hashes, validity domain and invalidation triggers. A dependency graph links immutable raw instrument records to physical channel transfer, time/geometry registration, model calibration and task adaptation. This enables a local change to invalidate only calibration descendants dependent on the changed hardware or environment.

### 3.2 Rigid-transform uncertainty

For \(T_{A\leftarrow C}=T_{A\leftarrow B}T_{B\leftarrow C}\), assuming left perturbations in the parent frame and twist order translation followed by rotation, a first-order covariance is

\[
\Sigma_{AC}\approx \Sigma_{AB}
+\operatorname{Ad}(T_{AB})\Sigma_{BC}\operatorname{Ad}(T_{AB})^T
+\Sigma_\times+\Sigma_\times^T.
\]

The cross terms cannot be discarded when a shared fixture, datum, instrument or fitted parameter creates correlated errors. A different perturbation convention requires a different derivation. This paper proposes the convention as an interface choice; physical calibration must estimate its covariance and residuals.

### 3.3 Clock uncertainty as spatial error

For device-local ticks \(\tau_i\), use a calibrated mapping \(t_H=\alpha_i\tau_i+\beta_i\), including epoch, validity, residual statistics and covariance. With \(q=[\tau_i,1]^T\),

\[
u_t^2\simeq q^T\Sigma_{\alpha\beta}q+
u_{residual}^2+u_{quantisation}^2.
\]

A reset creates a new epoch. Receive time is not capture time. In motion, timing uncertainty becomes spatial uncertainty: \(\delta x\simeq v\delta t\) and \(\delta\phi\simeq\omega\delta t\) to first order. Hence sensor-to-eye alignment cannot be certified by a static RMS transform residual alone. The uncertainty budget must include camera/IMU/eye/display registration, exposure midpoint, capture-to-render delay, scanout and motion prediction, while retaining correlations.

## 4. Thermal memory and geometry validity

A first-order passive thermal network is

\[
C\dot\theta=p-(D_h+L_g)\theta,
\]

where \(\theta\) is the vector of node temperatures, \(C\) heat capacity, \(p\) dissipated power, \(D_h\) ambient leakage and \(L_g\) the thermal conductance Laplacian. The linear model is a local approximation: real airflow, radiation, contact resistance, user heat and temperature-dependent material properties need measurement or a higher-order model.

Within a qualified range, a local mechanical/optical deformation can be represented as

\[
\delta\xi=H_\theta(\theta-\theta_0)+\epsilon_{model}.
\]

The sensitivity matrix \(H_\theta\) must be identified from measured temperature and geometry traces. Its covariance is propagated into the registered optical/sensor transform. Temperature is therefore not merely a comfort or shutdown variable: it may invalidate a CAL-C2 transform or CAL-C1 optical/electronic transfer. This is the product-level analogue of RDC's thermal-memory proposition, without claiming that the RDC physical substrate has been implemented.

Optical performance is a field over angle, wavelength, pupil position and temperature. A minimum scalar luminance or FOV number cannot establish image quality across the eye box. Measure \(L_{eye}(\alpha,\beta,\lambda,p,T)\), MTF/PSF, distortion, colour, transmission, eye relief and pupil uniformity over a defined grid and qualified thermal envelope.

## 5. Product profile accounting

A simple battery estimate is

\[
E_{pack}\ge \frac{\int_0^{T}P_{rails}(t)dt}
{\eta_{DC/DC}f_{usable}},
\qquad
m_{pack}\ge E_{pack}/\sigma_{pack}.
\]

This accounting omits ageing, cold derating, pulse power, reserve, thermal throttling and duty-cycle uncertainty. It should be replaced by measured per-rail traces and a qualified pack model.

The v0.6 P1 profile assumes 6.1 W at the rails, a 4 Wh pack, 0.8 usable-energy fraction, 0.88 conversion efficiency and 220 Wh/kg. The resulting estimate is about 27.7 minutes runtime and 17.3 Wh for two hours; the estimated total mass is about 161.8 g against a 100 g scenario target. The stage allocation totals 21 ms against a 20 ms scenario budget. This is a warning, not a measured product failure: critical-path stages may overlap, so hardware-triggered end-to-end traces and dependency semantics are required.

The P2 scenario assumes 10.35 W rails and 8 Wh battery, implying about 32.6 minutes runtime and 29.4 Wh for two hours; estimated total mass is about 234.7 g against a 120 g scenario target. Its nominal stage allocations total 16 ms against a 20 ms scenario budget, but the favourable latency allocation does not resolve its energy, mass and thermal conflicts.

Raw display, camera, eye-camera, biosignal and IMU rates are separate physical flows. Summing them does not produce a single bus requirement. Each link needs its own endpoint interface, protocol overhead, blanking/packetization, coding/FEC, burst behavior, DMA and memory-copy model, queue latency, and headroom. P0/P1/P2 profiles are design scenarios, not approved requirements or measured data.

## 6. Proposed verification sequence

**P0 bench reference:** external workstation and supply, rigid optical/sensor fixtures, common hardware trigger, repeatable pupil/photometry map, source-disable controller and raw trace capture. Verify timing, geometric calibration, channel transfer, power and recovery.

**P1 host-assisted monocular mule:** one display channel, local deterministic control island, required outward cameras and IMU; keep heavy inference and external battery on a host/neckband option until measured limits justify frame-local placement. Compare conventional control before adding sEMG/IMU or eye cameras.

**P2 binocular spatial:** paired optical paths and sensors only after P1 closes its calibrated interface budgets, assembly repeatability, thermal drift and task-level acceptance gates.

Required fault injection includes remount/reassembly, hinge flex, thermal gradients, camera obstruction/saturation, eye sensor remount, electrode contact degradation, AFE saturation, clock reset, DMA overwrite, bulk-data congestion, host/radio loss and brownout. Local source disable, watchdog and safe state must work with OS, model and host absent.

## 7. Evidence and lock gates

Use R for approved requirement, H for hypothesis, A for assumption, M for measurement and S for source claim. Preserve immutable raw artifacts and hashes, device/firmware/config/scene/model version, calibration lineage, uncertainty, exclusion criteria and reproduction command.

L0 freezes interface semantics after review: units, frames, clocks, calibration IDs, command boundaries, authority and failure states. L1 freezes numerical channel budgets only after one selected task and correlated virtual/bench trace close. L2 freezes parts, geometry, supplier and manufacturing design only after repeated calibrated evidence, uncertainty/tolerance and DFM/DFT review.

## 8. Falsifiers and limitations

The metrology-spine method is not justified if it fails to improve stale-calibration rejection or recovery compared with simple versioned configuration checks; if its added instrumentation/maintenance cost outweighs measurable task benefit; or if the estimated thermal/geometry model fails to predict held-out temperature cycles. Product architecture names and the six-part RHWCC representation do not establish novelty.

No physical performance, safety, comfort, battery life, optical quality, neural benefit or hardware advantage is claimed here. The paper remains a methods proposal.

## References

1. Yun et al., “Metasurface waveguides for all-day augmented reality glasses,” *Nature* 659, 640–646 (2026), https://doi.org/10.1038/s41586-026-11277-x.
2. Chen et al., “Penta-channel waveguide-based near-eye display with two-dimensional pupil expansion,” *Displays* (2025), Article 102999, https://doi.org/10.1016/j.displa.2025.102999.
3. Spacone et al., “SilentWear: an Ultra-Low Power Wearable System for EMG-based Silent Speech Recognition,” arXiv:2603.02847 (2026), https://arxiv.org/abs/2603.02847.
4. Tang et al., “Sensing technologies for silent speech interfaces,” *Nature Sensors* 1, 16–26 (2026), https://doi.org/10.1038/s44460-025-00010-2.
5. Keerthana et al., “Decoding of Imagined Speech Using EEG: An Overview of Techniques, Applications, and Challenges,” *IEEE Access* 14 (2026), https://doi.org/10.1109/ACCESS.2026.3708197.
