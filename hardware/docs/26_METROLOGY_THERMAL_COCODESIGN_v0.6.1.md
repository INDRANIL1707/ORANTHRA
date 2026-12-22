# Metrology- and thermal-aware product co-design v0.6.1

**Status:** proposed method and interface supplement. Not an approved requirement, calibrated physical model, optical design lock, safety case or fabrication release.

## 1. Design thesis

An eyewear frame is not merely a mechanical enclosure. It is a common metrology structure for the optical exit pupil, display/combiner, outward camera(s), IMU, inward eye sensor, somatic transducer placement, antenna geometry, cable routing and thermal path. A flex, hinge motion, remount, thermal gradient or assembly revision can perturb several transforms together.

The system must therefore maintain a **metrology spine**: a versioned dependency graph connecting physical datums, sensor and display frames, clock domains, calibration records, uncertainty/covariance, configuration hashes and environmental validity. This graph is part of the product architecture and runtime state—not a spreadsheet added after packaging.

## 2. Typed metrology graph

Let the mechanical/product assembly be a directed graph

\[
G_m=(V_m,E_m)
\]

where each vertex is a physical datum, sensor, optical surface, display reference, electrical acquisition boundary or thermal measurement site. An edge records a calibrated relation, not an assumed rigid connection. A calibration edge stores

\[
\mathcal C_e =
(\mathrm{id}, F_a,F_b,T_{a\leftarrow b},\Sigma_T,
\mathrm{clock/epoch},\mathrm{CAL\ id},h_{\mathrm{geometry}},
h_{\mathrm{config}},\mathcal V,\mathcal I)
\]

where \(T_{a\leftarrow b}\in SE(3)\), \(\Sigma_T\) is covariance under a declared perturbation convention, \(\mathcal V\) is the validity domain and \(\mathcal I\) is the set of invalidation triggers.

A corresponding dependency graph \(G_c\) connects raw instrument/reference records to physical channel transfer, clock/geometry registration, model calibration and task/user adaptation. A changed parent record does not automatically invalidate every descendant: it invalidates precisely those dependent records whose assumptions or geometry intersect the changed configuration. The invalidation decision itself must be deterministic and auditable.

### Transform uncertainty

For a composition

\[
T_{A\leftarrow C}=T_{A\leftarrow B}T_{B\leftarrow C},
\]

with left perturbations expressed in the parent frame and twist order translation then rotation, the first-order covariance is

\[
\Sigma_{AC}\approx
\Sigma_{AB}
+\operatorname{Ad}(T_{AB})\Sigma_{BC}\operatorname{Ad}(T_{AB})^T
+\Sigma_{\times}+\Sigma_{\times}^{T}.
\]

The cross-covariance terms are retained when common datums, instruments, fixtures or calibration observations induce correlation. Setting them to zero is justified only by an independence argument. This equation is not transferable to another left/right perturbation or twist convention without re-derivation.

## 3. Time and geometry are coupled

Each sensor's native tick \(\tau_i\) is mapped to a reference time by a calibrated affine model

\[
t_H=\alpha_i\tau_i+\beta_i.
\]

The mapping record includes epoch, validity, residual distribution and parameter covariance. For \(q_i=[\tau_i,1]^T\),

\[
u_t^2 \simeq q_i^T\Sigma_{\alpha\beta}q_i+
u_{\mathrm{residual}}^2+u_{\mathrm{quantisation}}^2.
\]

A clock reset creates a new epoch; it cannot be hidden by changing the affine offset. Receive time is not capture time.

For a moving eye/head, timing uncertainty produces geometric registration error. To first order, translation and rotation mismatch scale with motion and temporal skew:

\[
\delta x\simeq v\,\delta t,\qquad
\delta\phi\simeq\omega\,\delta t.
\]

Thus a low-RMS static calibration can still yield a visibly wrong world-locked overlay during motion. The full error budget combines transform covariance, clock-map uncertainty, capture/exposure timing, display scanout and motion-model uncertainty, including shared covariance where appropriate.

## 4. Thermal memory is an optical/mechanical calibration input

A scalar “device temperature” is inadequate when the source, display, temple, battery, compute package, hinge and guide/combiner occupy different thermal locations. A first-order passive network is

\[
C\dot{\theta}=p-(D_h+L_g)\theta,
\]

where \(\theta\) is the vector of node temperatures, \(C\) heat capacity, \(p\) dissipated power, \(D_h\) ambient heat leakage and \(L_g\) a thermal conductance graph Laplacian. This reference assumes a locally linear passive network; temperature-dependent material properties, airflow, radiation, contact resistance and wearer heat require a more complete model or measured residual.

Within a qualified operating region, local structural deformation may be approximated as

\[
\delta\xi=H_\theta(\theta-\theta_0)+\epsilon_{\mathrm{model}},
\]

where \(H_\theta\) is identified from instrumented thermal/geometry measurements. The induced transform covariance is propagated with the Jacobian and model residual. It must not be filled with guessed material coefficients and called a calibrated result.

The optical transfer is itself a field over geometry and environment, for example

\[
L_{\mathrm{eye}}(\alpha,\beta,\lambda,p,T),\qquad
\operatorname{MTF}(f_x,f_y,\alpha,\beta,p,T).
\]

Measure eye-plane luminance, colour, distortion, MTF and eyebox coverage over a pupil-position grid and relevant temperatures. A thermal excursion that moves the datum or shifts the pupil map invalidates the dependent CAL-C2/CAL-C1 result; a model-confidence threshold cannot repair a physical registration failure.

This connects the product work to RDC's thermal-memory direction: the resource state must preserve spatial and temporal heat distribution, not only total energy consumed. The scalar energy/peak-temperature precheck in the v0.21 organisation proposal is a feasibility screen, not robust thermal MPC.

## 5. Power, mass, bandwidth and latency accounting

For a measured or explicitly assumed duty-cycle trace \(P_{\mathrm{rail}}(t)\), a first-order battery requirement is

\[
E_{\mathrm{pack}}\ge
\frac{\int_0^{T_{\mathrm{run}}}P_{\mathrm{rail}}(t)\,dt}
{\eta_{\mathrm{DC/DC}}\,f_{\mathrm{usable}}},
\qquad
m_{\mathrm{pack}}\ge E_{\mathrm{pack}}/\sigma_{\mathrm{pack}}.
\]

This neglects ageing, cold-temperature derating, pulse limits, converter transients, reserve policy and charging constraints. Those terms must enter the later pack model.

The current P1/P2 values remain scenario assumptions. Under P1's stated assumptions (6.1 W rail load, 4 Wh pack, 0.8 usable fraction, 0.88 DC/DC efficiency, 220 Wh/kg), the arithmetic implies approximately 27.7 minutes runtime and about 17.3 Wh for a two-hour target; the estimated complete mass is approximately 161.8 g against a 100 g scenario target. Its nominal stage allocations sum to 21 ms against a 20 ms scenario budget. Whether this is a true critical-path violation depends on overlap/dependency semantics; only instrumented end-to-end traces can decide.

Under P2's assumptions (10.35 W rail load and 8 Wh pack under the same derating/efficiency assumptions), the arithmetic implies approximately 32.6 minutes runtime and about 29.4 Wh for two hours; estimated mass is approximately 234.7 g against a 120 g scenario target. The allocation sum is 16 ms against a 20 ms scenario budget, which does not resolve its battery/mass/thermal problem.

These outputs are derived scenario arithmetic, not predictions or physical measurements. The raw pixel, camera, biosignal and IMU rates are separate interface flows. Their sum is not a single-bus rate. Each edge requires endpoint-specific protocol, line blanking, compression, packetization, coding/FEC, DMA/memory-copy, burst, queue and headroom accounting.

For latency, instrument the actual causal path

\[
L_{\mathrm{capture\rightarrow photon}}=
t_{\mathrm{scanout}}-t_{\mathrm{capture}}
\]

on a common calibrated timebase and report the distribution (p50/p95/p99/max), uncertainty, queue tail, dropped/late frames and motion error. Sum stage allocations only where the stage dependency graph proves serial execution; otherwise model parallel branches, fences, queues and scanout separately.

## 6. Architecture and staged hardware strategy

- **P0 bench reference:** external workstation and supply, rigid optical fixture, camera/IMU/eye datums, calibrated pupil/photometric scan, hardware trigger/GPIO and independent source-disable controller. Prove timing, calibration and fault semantics before optimizing mass.
- **P1 host-assisted monocular mule:** one optical channel, local deterministic control island, required world sensing and IMU; host/neckband or external battery for noncritical heavy inference until rail, thermal, mass and end-to-end timing data justify placement.
- **P2 binocular spatial system:** dual matched optical paths and paired sensors only after monocular evidence, thermal/mechanical datum repeatability, eye-box and registration budgets close.

The recommendation is a staged risk-reduction path, not a claim that monocular is intrinsically the winning consumer product. Keep reflective/birdbath, geometric/reflective waveguide, surface-relief diffractive, metasurface, holographic and video-passthrough candidates in a matched task trade study. Video-passthrough is a different product topology, not a drop-in combiner.

## 7. Calibration and failure handling

Keep calibration evidence and command authority separate:

- CAL-C0 instrument/reference traceability.
- CAL-C1 physical channel transfer.
- CAL-C2 clock/geometry/registration.
- CAL-C3 model probability/uncertainty.
- CAL-C4 bounded user/task adaptation.
- CAL-C5 environmental invalidation/revalidation.

CMD-C0–CMD-C3 remain a separately defined command-authority namespace. An increased CAL level never grants action permission.

Required injected faults include frame/hinge reassembly, thermal gradients, camera obstruction/saturation, eye-camera remount, electrode impedance/contact drift, AFE saturation, clock reset/holdover loss, DMA overrun, bulk-payload congestion, host/radio loss, brownout and stuck source-enable. Safe local disable and control must remain functional with OS/model/host absent.

## 8. Evidence, lock gates and falsifiers

Classify each result as analytic estimate, synthetic fixture, simulation, public/imported data, measured bench, measured user/pilot, derived or independently replicated. Keep R (owner-approved requirement), H (hypothesis), A (assumption), M (measurement) and S (source claim) as distinct labels.

- L0: freeze semantics, units, frame/clock conventions, calibration lineage, authority and fault schemas after review.
- L1: freeze numerical budgets only after one selected task and correlated virtual/bench traces close with margin.
- L2: freeze parts, optical prescription, PCB, geometry and suppliers only after repeated calibrated measurements, uncertainty/tolerance analysis, DFM/DFT and reliability review.

The method is falsified as a useful addition if its calibration dependency graph does not improve stale-transform rejection or recovery over a simpler versioned configuration scheme, or if the additional instrumentation and state-maintenance cost outweighs its measured reduction in optical/task error. A product architecture is not a hardware novelty claim.

## 9. Immediate work packages

1. Freeze one task and conventional baseline before choosing sensor or display targets.
2. Instrument the P0 time/trigger chain and produce capture-to-photon distributions.
3. Build the mechanical/metrology dependency graph and automate CAL-C2 invalidation.
4. Characterize optical output, pupil map and frame datum drift over temperature and reassembly.
5. Measure per-rail power profiles and duty cycle; replace constant-load battery arithmetic.
6. Compare conventional input against sEMG/IMU only if that task requires it; evaluate across participant/session/donning/device and report null false activations.
7. Update P1/P2 profiles using measurements and uncertainty, then run the next sensitivity sweep.
