# OPT-01 — Optical Engine Architecture and Engineering Specification

Document ORA-OPT-001 · Revision 0.2 · Proposed design space / simulation and bench specification.

## 1. Boundary and design chain

H2 is the physical image-forming path from electronically addressed source to the eye while preserving useful world transmission. It includes emitter, beam conditioning, collimator, in-coupler, waveguide, 1D/2D exit-pupil expansion, out-coupler, substrate, mechanical registration, eye-box, calibration and local display timing. Intent inference and application policy are outside H2.

RGB source/microdisplay → display driver → collection/collimation → input coupling → planar guide → X pupil expansion → optional Y expansion → output coupler/exit pupil → eye-box → pupil. Binocular implementation must calibrate per-eye geometry, colour, luminance, distortion and frame timing.

## 2. Source trade study

| Source | Advantages | Main unknowns | Role |
|---|---|---|---|
| RGB microLED | High radiance potential, emissive, compact | RGB integration, pixel yield, micro-optics, thermal density, cost | Primary research candidate |
| MicroOLED | Practical image-chain prototyping, mature near-eye modules | Eye-plane brightness after coupling, thermal behaviour, lifetime | First demonstrator candidate |
| LCoS | Resolution and illumination flexibility | Polarization/illumination optics, volume, coupling, speckle risk | Comparator |
| Scanned laser/retinal/Maxwellian | Potential compact exit pupil | Retinal exposure, scan failure, pupil-tracking safety, speckle/interlock | Excluded from first prototype |

Panel resolution alone is not the system metric. Measure source radiance, source étendue, field coverage, angular/spectral distribution, polarization, electrical-to-optical efficiency and eye-plane output after all coupling stages.

## 3. Waveguide candidates

- Geometric/reflective: potentially broadband; constrained by thickness, reflector precision, ghosts and manufacturing.
- Surface-relief grating: thin and compatible with nanoimprint/etch; RGB/angular dispersion, parasitic orders, polarization and uniformity are major constraints.
- Volume holographic grating: high selectivity; angular/spectral bandwidth and material/process stability matter.
- Polarization volume grating: polarization-dependent geometric-phase diffraction; measure full angular/polarization/spectral response.
- Metasurface/metagrating: fine phase/dispersion control; efficiency, nanofabrication tolerance and large-area yield remain open.
- SiC/high-index substrate: material platform, not a coupler family. Compare with high-index glass for index, dispersion, loss, mass, surface processing and fracture.

Do not conflate substrate material with grating architecture.

## 4. Governing physics

### Tangential momentum and k-space

For grating reciprocal vector G=(2π/Λ)ĝ and diffraction order m, tangential momentum is k_parallel,g = k_parallel,i + mG. In a 1D isotropic approximation q_g=k_parallel,g/k0=n_i sin(theta_i)+m lambda/Λ. For slab core n_c and cladding n_cl, a bound TIR ray requires n_cl < |q_g| < n_c.

A necessary first-order angular screening condition for one guided sign/order is:

2 n_i sin(Theta/2) ≤ n_c − n_cl,
Theta_max ≤ 2 asin((n_c − n_cl)/(2 n_i)).

This is a screening bound, not a complete FOV solution. It omits finite-thickness mode dispersion, vector polarization, grating anisotropy, multiple orders, output coupling, finite apertures, material dispersion and tolerance margins. A 2D grating has independent Gx/Gy vectors; supported regions must be checked for each RGB wavelength, polarization and field direction.

### Étendue and pupil capture

G=n²∫∫cos(theta)dΩdA, approximately n²AΩ for small angular extent. In an ideal lossless passive system, étendue cannot be reduced. FOV, eye-box, source area and radiance are coupled.

A first-order diagnostic for uniform pupil distribution is eta_geo ≲ A_pupil/A_eyebox. It is not a universal bound on total system efficiency: pupil steering, nonuniform output, eye position and source radiance distribution alter it.

### Radiometry and extraction

For a given wavelength, field, polarization and pupil coordinate, a first-order serial-stage budget is P_eye=P_src×eta_coll×eta_in×eta_prop×eta_xp×eta_yp×eta_out×eta_pol×eta_aperture. This is bookkeeping; a pupil-expansion network is spatially coupled because each extraction zone depletes downstream power. Use spatial propagation/power-flow modelling and validate by calibrated camera/photometer/spectrometer bench.

For an ideal N-zone equal-power extractor without intermediate loss, local extraction at zone j is eta_j=1/(N−j+1). Real extraction depends on wavelength, field angle, polarization and position; this is illustrative, not a grating prescription.

### RGB, MTF and human optics

A fixed grating vector shifts diffracted direction with wavelength. Candidate colour solutions include separate RGB plates, multiplexed gratings, PVG, achromatic metagratings and multilayer designs. 2025 single-layer achromatic metagrating and 2026 stacked VHG demonstrations are distinct lab architectures, not interchangeable product benchmarks.

Measure MTF over field and eye-box, distortion, chromaticity, contrast, ghosts, stray light, world transmission, pupil swim and binocular registration. For multi-depth design, vergence/accommodation mismatch is DeltaD=|1/d_vergence−1/d_focal|. A 2D waveguide does not solve accommodation automatically. Fixed-focus is the first baseline.

## 5. Mechanical, electrical and control boundary

Use shared datums for hinge, nose bridge, lens carrier, waveguide plane, projector mount and eye-box coordinate system. CAD, optical model, assembly metrology and calibration must use the same coordinate frame and tolerance stack.

Select display transport from the microdisplay/controller datasheet: DSI-2 where supported, otherwise vendor bridge/FPGA adapter. CSI-2 is camera ingress, not display egress. Select D-PHY/C-PHY from actual sensor/SoC datasheets, lane count, rate, EMI and routing.

The display controller/compositor shares a local frame clock. Eye/pose data are timestamped at capture. No remote inference or BCI round trip is permitted in the world-locked stabilization critical path. Tracking loss must enter a conservative non-steered mode or suppress overlay.

## 6. Provisional exploration envelope

Explore horizontal FOV 30/40/50/60 degrees; eye-box 8×6, 10×8, 12×10 mm; eye relief 15–20 mm; 90 Hz baseline and 120 Hz stretch; MicroOLED/microLED/LCoS; high-index glass/SiC/polymer; SRG/PVG/VHG/geometric/metagrating. These are exploration points, not product specifications.

Do not claim 200° FOV, “8K perceived” or a specific brightness/efficiency advantage as demonstrated.

## 7. Simulation and verification

Requirements/coordinates → material dispersion → ray tracing/aperture checks → RCWA/FDTD/FEM unit-cell simulations → slab mode/k-space analysis → waveguide/pupil power model → MTF/distortion/colour/eye-box → tolerance/thermomechanical sensitivity → sweep/Pareto frontier → coupon fabrication → calibrated optical bench → model correlation.

Use Zemax/CODE V for optical prescription/rays; Lumerical/COMSOL/validated RCWA/FDTD for grating physics; LightTools/equivalent for stray light; Python/SciPy for optimization; Ansys/COMSOL for thermal-mechanical coupling. Check licensing before commercial use.

Test IDs: OPT-T01 FOV by wavelength/polarization; OPT-T02 eye-box uniformity; OPT-T03 throughput at source/guide/output/eye plane; OPT-T04 MTF across field/pupil; OPT-T05 spectral colour map; OPT-T06 ghosts/stray light; OPT-T07 world transmission/haze; OPT-T08 thermal alignment drift; OPT-T09 eye-tracking calibration; OPT-T10 approved visual-comfort study.

## 8. Hypotheses and safety

O-H1: candidate meets preregistered field/eye-box uniformity with acceptable eye-plane throughput. O-H2: apodized expansion predicts measured uniformity within tolerance across spectral/angular grid. O-H3: thermal/tolerance sensitivity preserves alignment budget. O-H4: camera/photometer-in-loop calibration reduces residual without destabilizing display.

First prototype uses non-laser emissive sources. Any laser/retinal path requires separate safety case, independent power limiter, scan-failure interlock, eye-tracking fault response, single-fault analysis and qualified review.
