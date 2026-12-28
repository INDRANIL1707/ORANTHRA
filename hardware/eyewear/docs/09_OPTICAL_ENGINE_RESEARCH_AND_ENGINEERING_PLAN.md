# ORANTHRA ODE / OIS — Optical Engine Research and Eyewear Engineering Plan

**Document:** ORA-OPT-009  
**Revision:** 0.3 research programme  
**Date:** 2026-12-28  
**Status:** active engineering research plan; not a frozen product specification, optical prescription, manufacturing release, safety classification, or measured product result.  
**Parent workstream:** ORANTHRA Eyewear Visor / ODE-OIS physical architecture v0.2 (PR #34).  
**Related work:** HAA-0.2 OPT-01; HAA-0.3 integrated co-design (PR #30); ODE grating feasibility (PR #10).

---

## 0. Executive engineering position

ORANTHRA should treat near-eye optics as a programmable, measurable optical system integrated into a wearable mechanical instrument. The system is not defined by a microdisplay, metasurface, or waveguide in isolation. Its useful output is the light field delivered into a permitted eye-position and task envelope, with known radiometric, spectral, spatial, temporal, and safety properties.

The design programme has two distinct optical engines:

- **ODE — Optical Display Engine:** creates and transports the synthetic image field from source/modulator to the eye.
- **OIS — Optical Instrumentation System:** measures the user's eyes and the external scene using inward-facing and outward-facing optical sensors, with IMU and timing support.

ODE and OIS share mechanical datums, calibration lineage, temperature, eye geometry, timing and frame-state dependencies. They do not share one performance metric or one inference responsibility. The OIS observes gaze and scene geometry; it does not decide intent or authorize an action. The ODE receives typed presentation requests; it does not receive raw neural signals, arbitrary phase commands or natural-language instructions.

### Principal decisions retained

1. Keep the image source, image modulator, relay optics, coupler, substrate and pupil-expansion architecture as independently selectable functions. Vendor integration does not erase these physical distinctions.
2. Keep at least three architectural branches alive until they are compared at the same measurement plane and task envelope: (A) practical reference combiner, (B) thin waveguide, and (C) computational/holographic or active-pupil research.
3. Make the first physical optical breadboard non-laser, monocular, externally powered and externally computed. Use an artificial eye/pupil fixture and independent source-disable.
4. Do not freeze a waveguide technology, material, emitter, prescription, battery, PCB or production geometry from a render or analytic screen.
5. Keep the local capture-to-pose-to-compositor-to-scanout path and independent source-disable on Node A. Node C and network services may provide slow perception, planning and inference but must not be required for deterministic visual stabilization or safe shutdown.
6. Treat the roughly 200-degree ambition as a long-horizon field-of-regard / workspace-coverage objective until a more precise definition is approved. It is not a current optical-FOV claim.

---

## 1. System boundary and physical decomposition

### 1.1 ODE image path

The ODE function chain is:

1. **Image source / illumination:** produces optical energy with a defined spectrum, radiance, polarization and spatial/angular distribution.
2. **Image modulation:** encodes a raster, amplitude/phase pattern or scanned image. It may be part of an emissive panel or a separate SLM.
3. **Source drive and stabilization:** controls timing, current/voltage, spectrum and thermal operating state within validated limits.
4. **Collection and conditioning:** captures source étendue; controls divergence, polarization, pupil shape and unwanted modes.
5. **Projection / relay:** maps the source or modulator plane into an input pupil accepted by the combiner or guide.
6. **In-coupling:** injects permitted angular/spectral/polarization components into the transport element.
7. **Propagation / folding:** transports the field through a geometric guide, TIR slab, holographic volume, diffractive guide or other optical structure.
8. **Pupil expansion:** replicates or redistributes the exit pupil in one or two dimensions, potentially with spatially varying extraction.
9. **Out-coupling / combining:** directs the synthetic field toward the eye while preserving the chosen real-world viewing path.
10. **Eye-box / pupil interface:** presents an image over the defined eye-position and eye-rotation domain.
11. **Retinal image and perception:** determines the final resolved, contrast-bearing image, including visual acuity, ocular aberration, accommodation and binocular effects.

The reference chain is not necessarily a sequence of physically separate components. A freeform element, metasurface or integrated photonic module may combine several functions. The functional responsibilities and losses must nevertheless remain separately measurable.

### 1.2 OIS sensing path

The incoming optical measurement system is divided into:

- **OIS-EYE:** eye-facing cameras, illumination, filters, apertures, baffles, eye model, pupil/corneal-feature reconstruction and gaze uncertainty.
- **OIS-WORLD:** outward-facing mono/stereo cameras, optical filters, exposure, distortion calibration and scene feature measurements.
- **OIS-INERTIAL:** IMU measurements, clock/capture alignment and sensor-to-frame calibration.
- **OIS-CAL:** per-sensor intrinsics/extrinsics, eye-to-frame and camera-to-frame transforms, calibration epochs, covariance, quality and validity domain.
- **OIS-OBSERVABILITY:** tests whether the available measurements can distinguish eye rotation, eyewear slippage, head motion, illumination changes and scene motion.

OIS emits observations and estimates with capture time, calibration ID, quality state, covariance and expiry. It must preserve native sample/frame counters and original timestamps. Gaze is evidence of visual attention or a possible referent, not proof of intention.

### 1.3 Physical nodes

| Node | Physical allocation | Optical/hardware responsibilities |
|---|---|---|
| A — eyewear endpoint | front chassis, lens carriers, temples, hinges, bridge and local electronics | ODE, OIS, capture timestamps, local pose, deterministic compositor/scanout, source interlock, thermal and power supervision |
| B — body-worn modules | wrist, forearm, ear or detachable sensor modules | modality-appropriate EEG/EOG/sEMG acquisition and haptics; do not force unsuitable electrodes into eyewear |
| C — compute reservoir | pocket/belt/docked host/workstation | heavy inference, IIPE/NIRA, world/task models, memory, application/runtime compute |
| D — external device fabric | authorized PCs, phones, displays, robots and services | external capability and application integrations |

The eyewear is a human-facing endpoint, not the whole system. The default wearable architecture should resist placing GPU-class compute and all biological acquisition electronics into the temples.

---

## 2. Requirements must be defined at the eye plane

A headline resolution, field of view or source brightness is insufficient. Each requirement must specify the physical plane, spectral band, pupil condition, eye position, angular field, time condition and uncertainty.

### 2.1 Spatial and optical image quality

The required optical characterization is:

- monocular horizontal, vertical and diagonal FOV, with exact measurement definition;
- binocular overlap and per-eye alignment;
- field-dependent pixels per degree (PPD), not only panel resolution;
- modulation transfer function (MTF) versus spatial frequency, field angle, pupil position and colour;
- point-spread function (PSF), distortion, colour fringing and local registration;
- eye relief, exit pupil and continuous two-dimensional eye-box dimensions;
- eye-box coverage and uniformity, including blocked or low-quality regions;
- luminance at the defined eye plane and spectral radiance, not a source-panel brightness label;
- virtual-image contrast under defined ambient illumination;
- real-world transmission, haze, colour shift and double-image/ghost behaviour;
- parasitic diffraction orders, rainbow artefacts, polarization sensitivity and stray light;
- focus distance, focal-plane count, depth of field and vergence/accommodation behaviour;
- binocular geometric, colour, luminance and timing consistency.

PPD is a sampling diagnostic:

\[
\mathrm{PPD}_x = \frac{N_x}{\mathrm{FOV}_x},
\qquad
\mathrm{PPD}_y = \frac{N_y}{\mathrm{FOV}_y}.
\]

For example, a nominal 1,200 horizontal samples over 40 degrees gives 30 samples/degree. This does not guarantee 30 resolved cycles or 30 distinguishable pixels per degree. Optical blur, aberration, pixel fill factor, contrast, colour subpixel arrangement, pupil clipping and MTF reduce effective detail.

### 2.2 Eye-box terminology

Keep these quantities distinct:

- **Exit pupil:** the optical image of the system aperture, or the local region through which image-forming rays are delivered.
- **Eye-box:** the region in which the eye pupil can be located and still receive the required image quality.
- **Pupil diameter:** the actual iris aperture, varying with luminance, age, physiology and conditions.
- **Eye relief:** distance from the last relevant optical surface to the eye reference plane.
- **Eye rotation domain:** changes in pupil position and direction as the eye rotates, even if the head and frame remain fixed.

A stated 10 × 8 mm eye-box does not imply a 10 × 8 mm exit pupil at every field point. A sparse set of viewpoints is not equivalent to a continuous eye-box. A large central eye-box at one field angle does not establish full-field eye-box coverage.

### 2.3 The 200-degree target

The long-term visual ambition must be decomposed into separate engineering metrics:

1. **Instantaneous per-eye display FOV:** the angular extent of the optical image at a defined eye pose.
2. **Binocular useful field:** the region where the two eyes receive adequately aligned, mutually usable imagery.
3. **Field of regard:** the total angular region that can be accessed through eye/head motion and display redirection.
4. **Workspace coverage:** the set of virtual surfaces/objects that can be positioned and revisited around the user over time.
5. **Resolution distribution:** foveal, task-workspace, and peripheral information density.

The programme should initially pursue a useful central display plus a carefully designed peripheral/ambient interaction strategy. Software foveation is the first experiment; a second physical foveal optical engine, sector tiling or dynamically steered pupil is a later hypothesis. Foveation does not remove the need for tracking stability, accurate gaze uncertainty, saccade handling or a graceful tracking-loss mode.

Do not describe a 200-degree workspace-coverage objective as a 200-degree contiguous, high-resolution optical-see-through display.

---

## 3. Governing physics and first-order bounds

### 3.1 Étendue and radiance

The optical invariant is expressed as:

\[
G = n^2\iint_A\iint_{\Omega}\cos\theta\,d\Omega\,dA.
\]

For a sufficiently small angular region and a suitable paraxial approximation, it is often screened as \(G \approx n^2 A\Omega\). The exact integral is required outside that approximation.

For passive lossless optics, étendue is conserved. A passive system cannot arbitrarily compress a large source area and large angular spread into a much smaller eye pupil while preserving radiance. FOV, source aperture, projection optics, pupil expansion, eye-box, brightness and optical throughput are coupled.

A uniform-pupil area ratio such as

\[
f_{\mathrm{capture}} \approx
\frac{A_{\mathrm{pupil}}}{A_{\mathrm{eyebox}}}
\]

is only a coarse geometric diagnostic under a particular uniform-distribution assumption. It is not a universal upper bound or a total system-efficiency calculation. The pupil may be steered; the output may be nonuniform; pupil shape and eye rotation matter; and the source radiance distribution can be nonuniform.

### 3.2 Grating momentum and guided regions

For a periodic grating with reciprocal vector \(\mathbf G\), tangential wavevector conservation gives:

\[
\mathbf k_{\parallel,\mathrm{out}}
=
\mathbf k_{\parallel,\mathrm{in}} + m\mathbf G.
\]

In a one-dimensional isotropic screening model:

\[
q =
n_i\sin\theta_i + m\frac{\lambda}{\Lambda},
\]

where \(n_i\) is the incident-medium index, \(\theta_i\) is measured from the interface normal, \(m\) is diffraction order, \(\lambda\) is free-space wavelength and \(\Lambda\) is grating period. A simple TIR eligibility test for a core/cladding pair is:

\[
n_{\mathrm{clad}} < |q| < n_{\mathrm{core}}.
\]

This only screens momentum compatibility. It does not give diffraction efficiency, polarization response, absorption, finite-thickness guided modes, waveguide leakage, 2D anisotropy, field uniformity or usable eye-box. The current scalar ODE screen is therefore a necessary early filter, not a wave-optical result.

A critical model-audit item: compare angles and normalized tangential momentum in a consistent refractive-index medium. A TIR critical angle is defined for a ray inside the core; comparing an angle calculated in another medium directly to that critical angle can be physically inconsistent. Prefer a common normalized wavevector formulation and explicitly label the medium and coordinate convention.

For a 2D grating, evaluate both reciprocal vectors and all requested orders over wavelength, azimuth, field, polarization and substrate dispersion. An architecture that works at one RGB wavelength or one polarization is not a full-colour solution.

### 3.3 Spectral and pupil-expansion budget

A scalar serial product is useful for bookkeeping:

\[
P_{\mathrm{eye}} \approx
P_{\mathrm{src}}\,
\eta_{\mathrm{coll}}\,
\eta_{\mathrm{relay}}\,
\eta_{\mathrm{in}}\,
\eta_{\mathrm{prop}}\,
\eta_{\mathrm{expand}}\,
\eta_{\mathrm{out}}\,
\eta_{\mathrm{aperture}}.
\]

However, each efficiency is a function of wavelength, angle, polarization, pupil position, field, temperature and fabrication variation. Pupil expansion is spatially coupled: earlier extraction removes power that would otherwise reach later zones. A constant scalar expansion efficiency hides the actual nonuniformity.

The correct system model should propagate a sampled optical state across wavelength \(\lambda\), field angle \((\theta_x,\theta_y)\), polarization, pupil coordinate \((x_p,y_p,z_p)\), source/modulator state, temperature and material dispersion, and manufacturing/assembly perturbation. The output is a multidimensional measurement tensor for eye-plane luminance/radiance, colour, MTF, distortion, ghosts and coverage.

### 3.4 RGB and achromatic design

A fixed grating vector produces wavelength-dependent output direction. Candidate colour strategies include separate RGB guide plates, multiplexed gratings, stacked volume holograms, polarization-volume gratings, achromatic metagratings, multiple wavevectors and computational colour pre-compensation.

Computational correction is not a substitute for physical feasibility. If the red, green and blue pupils do not overlap adequately, or the efficiency is too low in parts of the eye-box, software cannot restore missing photons. Measure each wavelength independently before applying digital colour correction.

### 3.5 Temporal registration

For a first-order motion screen:

\[
\Delta x \approx v\,\Delta t,\qquad
\Delta\theta \approx \omega\,\Delta t,
\]

where \(v\) is translation velocity, \(\omega\) angular velocity and \(\Delta t\) time uncertainty/latency. This illustrates why capture-time preservation and a local late-latched compositor matter. A high refresh rate does not, by itself, guarantee low motion-to-photon error. The full path includes exposure, sensor readout, clock mapping, pose estimation, render queue, late update, scanout and photons.

Keep the deterministic visual path local. A remote model may choose semantic content or a future target frame; it must not block the last valid pose update or scanout deadline.

### 3.6 Thermo-mechanical coupling

The frame is part of the optical instrument. Thermal gradients and mechanical loads can change source-to-relay alignment, relay-to-coupler incidence, waveguide datum orientation, camera-to-eye extrinsics, hinge and temple geometry, eye relief and pupil position.

A linear reduced-order model can provide sensitivities, but frame geometry includes curved shells, joints, anisotropic materials, hinge stiffness, contact forces, adhesive creep, battery and source heat. Do not use a single beam formula as a final frame model. The next model tier is a parameterized structural/thermal model correlated against instrumented frame measurements.

---

## 4. Optical architecture trade study

No winner is selected. The table describes each branch's role in the programme, not a categorical performance ranking.

| Candidate | First use in ORANTHRA | Main advantages | Binding risks / unanswered questions |
|---|---|---|---|
| Micro-OLED + relay + reflective/birdbath combiner | Low-risk optical breadboard and reference image path | Clear raster chain, accessible components, inspectable alignment, practical for proving rendering and eye-plane measurement | Volume, transmission/ghost trade-off, eye relief, mass, source radiance after relay, not necessarily everyday-glasses packaging |
| Micro-OLED + geometric/reflective guide | Wearable reference candidate | Broadband potential, physically inspectable reflection path, possible high efficiency | Surface/edge ghosts, guide thickness, coating precision, pupil expansion, field-dependent image quality |
| Micro-OLED + SRG guide | Thin waveguide candidate | Planar fabrication routes, compact packaging and established diffractive design toolchain | Chromatic/angular dispersion, parasitic orders, polarization sensitivity, rainbow, eye-box uniformity and fabrication tolerance |
| Micro-OLED + VHG / stacked VHG | Full-colour thin-guide candidate | Strong spectral selectivity and tunable angular response; published prototypes report large eye-relief/eye-box examples | Narrow angular/spectral acceptance, material ageing/temperature, replication consistency, full-field bandwidth and colour stability |
| PVG in-coupler + SRG out-coupler | Hybrid coupler experiment | Can allocate input coupling and pupil expansion to different structures; potential efficiency gain | Polarization dependence, colour/field cross-coupling, system-level rather than component-only efficiency; exact comparator/metric must be matched |
| Interwoven metasurface / metagrating guide | Frontier waveguide research | Additional grating-vector degrees of freedom; potential thin guide and more flexible multidirectional routing | Multi-layer alignment, large-area yield, nanofabrication tolerances, angular/spectral/polarization response and robustness |
| MicroLED + guide | High-radiance long-term source path | Emissive source, high-radiance potential and possible efficiency/brightness benefits | RGB integration, pixel yield, micro-optic coupling, source uniformity, heat flux, cost and manufacturability |
| LCoS / SLM + illumination + relay | Holography and programmable modulation bench | Separates illumination source from image modulation; flexible experiments in phase/amplitude and computational wavefront design | Polarization/illumination optics, volume, thermal load, coherent artifacts/speckle where relevant, eye-box and system complexity |
| Freeform projector + 1D geometric guide | Low-element-count wearable candidate | Can map an asymmetric guide pupil to a deliberately split projector pupil; recent prototype demonstrates a two-element path | 1D expansion may constrain the other pupil dimension; stray light, tolerance, field uniformity and prescription need independent validation |
| Active pupil steering / liquid-crystal or other deflector | Later adaptive optics research | Can direct optical resources toward the measured eye position and potentially relax static pupil-expansion demands | Steering bandwidth, latency, actuator aperture/efficiency, calibration, tracking loss and fail-safe behavior |
| Retinal/scanned laser / PIC / OPA | Separate long-horizon research only | Potential compactness, pupil-aware projection and programmable beam control | Distinct retinal exposure/scan failure risks, speckle, scanner reliability, safety monitoring and independent shutdown; excluded from P0 |

### 4.1 Proposed branch order

**Branch A — Reference optical bench.** Begin with a commercially accessible non-laser microdisplay module and inspectable relay/reflective combiner or a supported guide module. The objective is not final glasses thickness. It is a traceable measurement chain: source → relay → output → artificial eye plane.

**Branch B — Thin-guide comparison.** Use interchangeable guide/coupler coupons or documented supplier samples. Compare geometric, SRG, VHG/PVG and metasurface candidates only where optical inputs and measurement conditions are available. The guide coupon must be measured across a wavelength × field × pupil × polarization grid.

**Branch C — Computational wavefront path.** Use an SLM or suitable laboratory modulator to investigate hologram/image co-design, multiple depth planes and pupil-dependent image formation. Do not assume that a high-FOV hologram simulation implies an adequate eye-box or practical eyewear brightness.

**Branch D — Adaptive pupil path.** First prove that eye-position sensing and pupil delivery produce a measurable improvement over a fixed optical system. Only then investigate dynamic steering or a separate foveal path.

The first useful system is likely to be a deliberately modest, calibrated reference design. It is not necessary for the first bench to embody the most novel optics.

---

## 5. New research findings and their engineering consequences

Literature results below are public paper claims, not independent ORANTHRA reproductions. Metrics arise from different setups and are not directly rankable without normalization.

### 5.1 Interwoven metasurface waveguide

Yun et al., *Nature* (2026), “Metasurface waveguides for all-day augmented reality glasses,” report a dual-layer, spatially varying interwoven metasurface waveguide. The paper reports 30° FOV, an 8 × 8 mm² two-dimensional eye-box, a 1.5 mm optical thickness and average/peak luminance-efficiency figures of 1,938 / 4,225 nits/lm under the paper's definition.

**Engineering consequence:** the work is significant because it adds spatially varying grating vectors and more light-routing degrees of freedom. The right ORANTHRA question is not “should we use a metasurface?” It is: can the field/colour/pupil constraints be met with an interwoven design after tolerance, layer registration, polarization and large-area process variation are included? The reported optical stack is not the whole wearable product mass.

### 5.2 End-to-end computational holography

Wang et al., *Nature Communications* (2026), “End-to-end design for full-color and large field-of-view computational holographic displays,” jointly optimize the hologram, eyepiece and component positions across colour/depth configurations. The paper reports a 65° diagonal configuration with a 0.25 × 0.25 mm exit pupil and a separate AR configuration with 25.4° diagonal FOV and minimum exit pupil above 1.1 × 1.1 mm.

**Engineering consequence:** keep the high-FOV demonstration separate from the practical AR configuration. The valuable contribution is end-to-end co-optimization and physical optical validation, not a single headline number. ORANTHRA should build the interface for a model to optimize source/modulator and eyepiece parameters together, with real constraints on pupil, light efficiency, depth and packaging.

### 5.3 Freeform projector matched to a 1D geometric waveguide

A 2026 *Optics and Lasers in Engineering* paper reports a two-element freeform optical engine designed around pupil splitting for a 1D geometric waveguide. The integrated prototype reports 28° FOV, 0.77 g optical-element mass and a reported final-display luminance efficiency of 5,700 nits/lm under the paper's definition.

**Engineering consequence:** this is a useful argument for co-designing the projector with the guide's asymmetric pupil rather than optimizing a generic projector first. It does not establish that a 1D guide satisfies a large 2D eye-box or that the complete eyewear weighs 0.77 g. ORANTHRA should explicitly model the mapping from eye-box samples to split projector pupils and measure off-axis stray light, assembly tolerance and colour uniformity.

### 5.4 Adaptive eyebox extension

A 2026 study reports an LC-tunable beam-deflector path for continuous eyebox expansion, with a reported approximately 11.8 mm viewing region but a much narrower approximately 9° horizontal FOV in the demonstrated configuration.

**Engineering consequence:** active steering is a trade between viewing region, field, actuator bandwidth, efficiency, tracking error and control complexity. It should be a later branch, not a replacement for the fixed baseline.

### 5.5 Nano-optical eye tracking and slippage ambiguity

Sun et al., SIGGRAPH Asia 2026, “Efficient Nano-Optical Eye Tracking for Smart Glasses,” identify a fundamental ambiguity: a rotation of the eye and a physical slip of the glasses can create nearly the same pupil displacement in an inward-facing camera. Their work co-designs a nanophotonic optic, sensor pixel pitch and reconstruction network to encode additional information in the measured image. The authors report 0.75° 3D gaze error at 480 MMACs; a fabricated prototype was evaluated with 20 subjects and motorized slippage stages, with 1.17° error under axial slip versus 2.02° for a hyperbolic lens.

**Engineering consequence:** OIS should not assume that a high-resolution eye camera plus a larger neural network will solve eyewear slip. The observability problem must be addressed at the optical/sensor geometry level. Include frame slip as an explicit state variable, test identifiability, and compare conventional pupil/glint tracker, glint-free tracker, optical encoding or metasurface sensor, eye tracking fused with independent frame/head pose, and recalibration or re-lock behavior after frame displacement.

The OIS sensor/optical assembly is a distinct research opportunity, but it remains a sensor subsystem and must not be confused with the outgoing AR display waveguide.

### 5.6 Eye-tracking through a diffractive waveguide

A 2026 *Optics Letters* paper reports computational imaging through a non-customized diffractive AR waveguide, using reconstruction to compensate for optical distortion and obtaining 0.776° gaze angular resolution in a fixed-distance eye-model setup.

**Engineering consequence:** investigate reuse of the display waveguide as part of the eye-sensing path only after checking spectral separation, illumination geometry, sensor isolation, calibration stability and image reconstruction. A fixed eye-model result is not a complete all-day eye-tracking evaluation.

### 5.7 Visual comfort and long-duration uncertainty

A 2026 scoping review of near-eye-display visual aftereffects finds that much of the evidence concerns short-term changes; far fewer studies investigate longer repeated exposure or recovery to baseline, with substantial variation in protocols.

**Engineering consequence:** ORANTHRA cannot claim all-day comfort from optical stack thickness or a single subjective trial. Fixed-focus is the initial baseline. Multifocal/varifocal work must test the complete vergence/accommodation response, image consistency across planes, task demand and user adaptation. A controlled and ethically approved human-factors plan is a separate gate after non-human bench validation.

---

## 6. Proposed visor mechanical architecture

The current ORA-EW-CONCEPT-A0 CAD model is a useful packaging skeleton. Its 142 mm hinge span, 68 mm lens centre spacing, approximately 141 mm temple length, 18 mm nominal eye relief and 10 × 8 mm nominal eye-box are provisional/historical design values. They must not be treated as fit, IPD, prescription or production requirements.

### 6.1 Frame topology

Retain an original, modular geometry with the following physical assemblies:

1. **Front structural carrier:** supports the lens carriers, bridge, nose interface, optical datums and outward sensor apertures.
2. **Left/right optical cassettes:** replaceable optical-guide/combiner modules and their alignment features. Preserve a way to remove and reinstall a cassette without destroying the reference coordinate system.
3. **Projector/source pods:** mount the source and relay near the brow or upper-temple region where the chosen optical topology permits. Their position must come from ray/packaging constraints, not aesthetics alone.
4. **Nose bridge and adjustable pads:** control height, pantoscopic tilt and eye relief while providing a repeatable fit datum. Use replaceable or adjustable pad geometries.
5. **Hinge modules:** multi-knuckle or other serviceable hinge design with defined stop positions, flex bend radius and strain relief. Hinge wear must not silently move the optical calibration.
6. **Temples:** reserve separate volumes for flex/PCB, power, antenna, audio, controls and thermal spreaders. Heavy compute is normally external.
7. **Prescription interface:** allow prescription carrier or corrective insert options without placing an unvalidated prescription lens into the optical path. Model reflections and ghosting when corrective surfaces are present.
8. **Service and calibration features:** accessible fasteners, datum features, removable sensor/optical units and traceable component identities.

### 6.2 Shared coordinate system

Define one physical metrology convention for CAD, optical simulation, mechanical assembly and calibration:

- \(X\): wearer left/right;
- \(Y\): front-to-ear direction;
- \(Z\): vertical;
- unit: millimetre for mechanical CAD; SI units internally for physics and uncertainty calculations;
- named frames: world \(W\), visor/front frame \(F\), left/right eye reference \(E_L/E_R\), optical module \(O_L/O_R\), eye camera \(C_E\), world camera \(C_W\), IMU \(I\), metrology fixture \(M\).

Each transform \(T_A^B\) maps coordinates from frame \(B\) into frame \(A\). Record transform direction explicitly. Each calibration includes covariance, calibration epoch, validity domain, temperature and invalidation triggers.

### 6.3 Optical/mechanical datum chain

At minimum, datum the following chain:

\[
\text{front frame}
\rightarrow
\text{optical cassette}
\rightarrow
\text{source/relay}
\rightarrow
\text{guide/coupler}
\rightarrow
\text{exit pupil}
\rightarrow
\text{eye reference}.
\]

The OIS chain adds:

\[
\text{front frame}
\rightarrow
\text{eye camera/illumination}
\rightarrow
\text{corneal/pupil observation}
\rightarrow
\text{eye pose and gaze}.
\]

A hinge opening, temple flex, nose-pad displacement, frame slip, replacement lens, thermal gradient or impact can invalidate some transforms. The system should invalidate only the dependent calibration set, then degrade or suppress functions that rely on it.

### 6.4 Packaging and thermal policy

- Put source-driver/processor heat near structural spreaders, not directly against the skin-contact surface.
- Do not use titanium as the primary heat-spreading assumption; it is a structural option but has relatively low thermal conductivity compared with copper/aluminium.
- Treat graphite sheets as anisotropic spreaders, not as universal cooling solutions.
- Treat phase-change material as transient thermal buffering, not steady-state heat removal.
- Keep battery cells away from localized source hot spots and define independent electrical protection.
- Put antennas where the frame/head/body and conductive parts do not make detuning or isolation unacceptable; verify with actual RF measurements.
- Route rigid-flex with a known dynamic-bend zone and minimum bend radius from the selected stack-up and manufacturer data.
- Use measured component dimensions and CAD keep-outs. Do not make the placeholder PCB, battery, microphone or camera volumes look like actual selected vendor components.

### 6.5 Product silhouette strategy

Keep two packaging studies in parallel:
- **Everyday frame:** low visual complexity, balanced front/temple mass, serviceable optical cassettes and conventional eyewear proportions.
- **Technical perimeter frame:** raised upper perimeter or brow volume for source/relay and sensor placement, while preserving a visually intentional eyewear silhouette.

Compare them on actual volume, balance, heat, camera field of view, fit, optical datum stability, visibility of the optics, serviceability and manufacturability. Do not sacrifice eye relief or alignment to imitate a conventional frame silhouette. Do not copy competitor CAD or proprietary industrial-design geometry.

---

## 7. Human–optics and display-mode architecture

### 7.1 Optical see-through versus video passthrough

**Optical see-through (OST)** preserves direct real-world photons and superimposes a synthetic image. It is the preferred first wearable mode for ORANTHRA's reality-first experience. Its important limitation is that ordinary transparent optics cannot produce a truly opaque black pixel. Strong occlusion requires a separate attenuation/dimming mechanism or a video-passthrough architecture.

**Video passthrough (VPT)** captures the world through cameras and reconstructs it on displays. It enables stronger digital occlusion and full-scene processing but introduces camera/display latency, exposure and white-balance mismatch, sensor noise, power consumption, camera-to-eye calibration and a safety dependency on the camera pipeline.

VPT is not merely a software mode of an OST waveguide. Treat it as a distinct product architecture with its own display, sensing, latency, thermal and failure analysis. A possible future hybrid may combine OST for direct vision with localized variable-transmission elements, but haze, switching speed, spectral neutrality, power, durability and safety must be measured.

### 7.2 Focus and accommodation

The first P0/P1 optical path should be fixed-focus. Depth cues may initially be provided through correct binocular disparity limits, object scale, occlusion where physically possible, motion parallax and interface design; these do not fully replace natural accommodation cues.

Later research should compare dual/multiple focal planes, varifocal optical power control, multifocal spatial/temporal multiplexing, computational holographic focus cues and task-dependent focus policy.

For a scene at vergence distance \(d_v\) and optical focal distance \(d_f\), a simple dioptric mismatch diagnostic is:

\[
\Delta D = \left|\frac{1}{d_v} - \frac{1}{d_f}\right|.
\]

This is not a complete comfort model. It helps organize the experimental grid. Human studies must consider individual variation, pupil size, task distance, viewing duration and recovery.

### 7.3 Foveated presentation

Begin with a software-only foveated-rendering experiment using OIS gaze with covariance. The policy must account for gaze confidence and calibration age; saccade and pursuit states; eye-tracker latency and prediction error; pupil coverage at the requested field; frame slip and eye-camera occlusion; content movement and visual salience; tracking loss and safe fallback.

A high-resolution central rendering region should not jump aggressively on every noisy gaze sample. Use confidence-aware filtering, hysteresis, prediction limits and a visible region that degrades smoothly. First compare task completion, readability, power and latency against static uniform rendering. Only if the software result is insufficient should a second physical optical channel or dynamic pupil steering be considered.

---

## 8. Node A electronics, timing and control

### 8.1 Hardware partition

Node A retains the minimum local components required for deterministic operation:
- outward cameras and sensor interfaces;
- eye cameras and illumination drivers;
- IMU and local timestamp/counter capture;
- ISP or sensor front-end as required;
- local pose prediction and calibration lookup;
- compositor and display timing/scanout control;
- thermal/power monitors and watchdog;
- independent hardware source-disable / safe-off path;
- low-rate control/connectivity interfaces.

Node C normally hosts large perception models, world models, memory, application compute and multimodal inference. Node C may propose a visual plan; Node A validates whether its local optical, timing and safety state allows that plan to be presented.

### 8.2 Data-plane and control-plane separation

- **Payload plane:** camera frames, image buffers, sensor blocks and rendered assets.
- **Control plane:** typed presentation request, configuration, health, calibration reference, cancel and acknowledgement.
- **Time/event plane:** capture timestamp, native counter, clock identity/epoch, mapping, uncertainty and cause/effect marker.
- **Safety/power plane:** reset, brownout, watchdog, interlock, source-enable state and fault latch.

Large display/image buffers should not starve cancellation, fault or timing messages. A local controller must reject stale or expired presentation requests and must not replay a presentation across an invalid calibration or clock epoch.

### 8.3 Presentation admission

The semantic runtime produces a typed presentation plan with content reference, requested mode, anchor frame, target frame, calibration epoch, creation/expiry, maximum pose age/error, priority and explicit fallback.

The local optical service evaluates:
1. plan validity and expiry;
2. optical provider capability and configuration identity;
3. calibration currentness;
4. capture-clock/epoch validity;
5. pose age, covariance/error and frame consistency;
6. field/eye-box/quality support for the requested mode;
7. thermal and power qualification;
8. independent interlock state;
9. scanout deadline feasibility.

Admission can accept, reject, defer, switch to an explicitly requested non-world-locked fallback, or suppress. A learned model score cannot repair invalid calibration or clear an interlock.

### 8.4 Fault behaviour

At minimum inject:
- eye/world tracking loss;
- invalid or expired calibration;
- frame-slip/pose inconsistency;
- clock epoch rollover or mapping uncertainty;
- stale frame or missed scanout;
- thermal monitor fault or threshold violation;
- display driver stall;
- controller reset/watchdog;
- Node C loss or wireless interruption;
- brownout / undervoltage;
- source current monitor mismatch;
- failed interlock feedback.

Local source output must move to a qualified bounded or off state according to the source architecture. The safety path must not rely on cloud connectivity, neural inference, general-purpose OS scheduling or an ordinary payload queue.

---

## 9. P0 experimental programme

### 9.1 P0 question

Can ORANTHRA generate a known, calibrated image at an artificial eye plane, maintain the declared image/pose relationship during controlled fixture motion, and reliably suppress or degrade presentation when optical state, pose, calibration, timing, thermal or interlock validity is lost?

P0 is a metrology exercise, not a user-facing demo. Use no human eye exposure during early optical characterization.

### 9.2 Bench topology

Use:
- a non-laser image source and driver;
- one selected relay/conditioning assembly;
- interchangeable combiner or guide coupon;
- rigid optical/mechanical fixture;
- artificial eye/pupil or calibrated camera at a defined eye plane;
- X/Y/Z pupil stage and angular stage;
- reference target/fiducial;
- radiometer/photometer and spectroradiometer;
- calibrated MTF target or edge/line pattern;
- high-speed camera and/or photodiode;
- current/voltage/power measurement;
- temperature sensors at source, driver, optical mount and frame surrogate;
- common trigger/time reference;
- independent source-disable observer.

### 9.3 Proof task

Display a monochrome high-contrast reticle/grid at a defined world anchor while a rigid fixture follows controlled yaw, pitch, roll and translation trajectories. A separate metrology system measures fixture pose. The artificial eye plane measures apparent reticle angle, quality and brightness.

Run the same conditions for:
- C0: fixed head/screen-locked presentation;
- C1: world-registered presentation with local pose and late-latching;
- C2: intentionally stale or uncertain pose;
- C3: invalidated calibration after controlled remount/slippage;
- C4: injected timing, thermal and watchdog faults.

The first pass may use reduced one-axis motion if the fixture is limited, but it must be reported as a reduced proof, not full 6-DoF validation.

### 9.4 Required tests and records

| Test | Measurement | Required data |
|---|---|---|
| OPT-01 | source stability | source mode, spectrum, current, voltage, power, warm-up and thermal drift |
| OPT-02 | spectrum / colour | spectral power distribution, chromaticity, per-channel measurement uncertainty |
| OPT-03 | FOV / image resolution | FOV by axis, local PPD, MTF/PSF by field |
| OPT-04 | eye-box | 2D/3D pupil-position map, coverage, luminance and colour uniformity |
| OPT-05 | distortion / registration | reticle angle residual, calibration transform, covariance and eye-plane geometry |
| OPT-06 | throughput | power at source, relay, guide/combiner and eye plane with aperture definitions |
| OPT-07 | artefacts | ghost/stray/rainbow intensity, angle, wavelength and pupil position |
| OPT-08 | world transmission | transmission, haze, colour shift, double image and ambient contrast |
| OPT-09 | latency | photon-to-photon and camera-to-photon p50/p95/p99/max, trigger semantics and clock uncertainty |
| OPT-10 | thermal | source/driver/frame/eye-plane temperature and drift under steady and transient loads |
| OPT-11 | fault response | injected fault, detection time, source disable/attenuation time, latch/recovery state |
| OPT-12 | repeatability | after removal/reinstall, temperature cycle and multiple assembly runs |

Every run must store configuration hash, optical-module identity, calibration IDs, instrument calibration, measurement plane, aperture, wavelength, field angle, pupil coordinate, ambient condition, temperature, timestamp semantics, raw-artifact SHA-256, processing revision and uncertainty.

### 9.5 Acceptance logic

Do not invent universal pass thresholds in the document. The owner must define the P0 task envelope and acceptance metrics before the first measurement. A useful P0 exit requires physically observed output at the artificial eye plane; repeatable FOV and pupil maps; measured image-quality and colour/brightness data; source/relay/guide throughput accounting with defined planes; model-to-measurement residuals and uncertainty; repeatability after reassembly; fault injection with independently observed safe response; and no unresolved critical calibration or datum ambiguity.

If the reference branch cannot produce a calibrated image, do not proceed to a more complex waveguide simply because it is more novel.

---

## 10. Model hierarchy and solver strategy

No single simulation package should be asked to solve all physics.

| Tier | Model | Appropriate use | Evidence label |
|---|---|---|---|
| M0 | analytic equations / hand checks | dimensions, PPD, grating momentum, étendue screening, timing budgets | analytic |
| M1 | Python reduced-order models | parameter sweeps, sensitivity, extraction profiles, thermal RC, covariance, test fixtures | synthetic / analytic |
| M2 | geometric ray tracing / freeform design | relay, aberrations, field, pupil mapping, distortion, tolerances | simulated |
| M3 | scalar Fourier/angular-spectrum optics | appropriate coherent scalar propagation, PSF/MTF and wavefront sensitivity | simulated |
| M4 | RCWA/FMM/coupled-wave | periodic grating/metasurface unit-cell diffraction, polarization, order efficiencies and convergence | simulated |
| M5 | FDTD / full-wave EM | finite/vector structures where RCWA assumptions do not represent the physical problem | simulated |
| M6 | thermal/structural/EMC | frame heat, deformation, vibration, RF/SI/PI and sensor interference | simulated |
| M7 | integrated HIL | real sensors, clock, pose, compositor, optics, safety and OS path | measured bench |
| M8 | approved human factors | comfort, usability, accommodation/vergence and real task outcomes | measured user |

The existing Python reference models are useful foundations but must retain explicit limits:
- the scalar grating screen does not predict efficiency or polarization;
- the Fourier-optics model is scalar and monochromatic, not a full vector waveguide solver;
- the thermal/beam formulas are reduced-order sensitivities, not a final frame FEA model;
- the OIS observability matrix is local and depends on its assumed measurement Jacobian;
- the deterministic robustness manifest does not establish real sensor performance.

### 10.1 Solver acceptance requirements

For RCWA/FMM:
- include dispersive complex refractive indices where measured/published;
- record grating period, profile, depth, duty cycle, layer stack and orientation;
- solve TE/TM and relevant polarization mixtures;
- sweep incident angle, azimuth, wavelength and diffraction orders;
- increase Fourier harmonics until efficiency/phase/angle results converge;
- verify energy conservation across reflected/transmitted propagating orders and absorptive losses;
- cross-check representative points with a second method or a validated benchmark.

For ray/freeform design:
- optimize actual source dimensions and pupil constraints;
- include manufacturable surface and alignment tolerances;
- inspect full field, eye-box, distortion, chromatic residual and stray light;
- provide prescription and sensitivity, not only an attractive ray diagram.

For thermo-mechanics:
- use measured material properties and realistic joint/contact boundary conditions;
- model source, driver, battery and SoC heat separately;
- export deformation into optical datums and recompute image registration/MTF;
- correlate with measured temperature and frame deformation.

Do not call a solver input file a solver result. Do not use a 3D render as evidence of diffraction, thermal performance or eye safety.

---

## 11. Safety and human factors

Safety is an engineering requirement from the first optical bench, not a post-design certification exercise.

### 11.1 Optical radiation and source-specific gate

The first breadboard uses a non-laser source. Before any human near-eye use, measure the actual source spectrum, radiance/irradiance at the relevant apertures and pupil, operating duration, duty cycle and foreseeable fault states. Obtain qualified photobiological safety review against the standards that actually apply to the intended product/source.

Relevant standards to scope with a qualified specialist include:
- ISO 15004-2:2024 for optical-radiation hazards from ophthalmic instruments, including new/emerging instruments that direct radiation into or at the eye. Applicability to a consumer AR device must be determined rather than assumed.
- IEC 62471 family, including IEC 62471-7:2023 where its scope for visible-emitting lamps/luminaires is relevant. Do not claim automatic coverage of all display products.
- IEC TS 60825-20:2025 for fault-related considerations for certain Class 1 laser products intentionally directing laser radiation toward the face/eyes. Its scope does not replace nominal-emission laser safety assessment.
- ISO/IEC 5927:2024 for broader AR/VR safe-setup and use guidance, including immersion/time and workplace/consumer considerations.

A standard reference is not a compliance claim. Determine product category, jurisdiction, source architecture, relevant vertical standards and conformity route.

### 11.2 Independent fail-safe

Any future laser, scanned or retinal-projection branch requires a separate architecture-specific hazard analysis:
- nominal and fault emission;
- scan stall/failure;
- eye tracking invalid or unavailable;
- watchdog/controller failure;
- source-drive runaway;
- single-fault and common-cause analysis;
- independent hardware monitor and source interruption;
- verified shutdown response and restart interlock.

No learned model or general-purpose software path may be the sole protective mechanism.

### 11.3 Human factors

The comfort study must separately assess focus/vergence behaviour and depth-plane consistency; binocular alignment and differential distortion; luminance/contrast adaptation and colour; peripheral visual interference and visual motion; task duration, workload, symptoms and recovery; prescription and interpupillary variation; nose/temple contact pressure, heat, weight distribution and frame slip; re-donning and calibration burden.

Human evaluation begins only after instrumented bench review and a suitable approved protocol. A single successful task or subjective statement cannot prove all-day comfort.

---

## 12. Directed workflow and programme gates

### Gate L0 — semantic, metrology and safety interfaces

Freeze the definitions, not the components:
- units, coordinate frames, transform direction and clock semantics;
- ODE/OIS module boundaries and ownership;
- evidence classes and raw-data immutability;
- calibration objects, covariance, validity and invalidation;
- optical capability and measurement record schemas;
- presentation request and admission semantics;
- independent source-disable interface;
- requirement IDs, test IDs and evidence ledger.

**Exit:** all optical, mechanical, OIS and runtime teams can exchange measurements and requests without ambiguity.

### Gate L1 — task-defined numerical budgets

Choose the first task and derive the minimum usable:
- FOV by axis;
- continuous eye-box and pupil range;
- eye relief;
- PPD/MTF and distortion;
- eye-plane luminance/contrast;
- world transmission;
- latency and timing uncertainty;
- power, thermal and mass envelope;
- assembly and recalibration repeatability.

**Exit:** calibrated P0 evidence closes an end-to-end task budget with margin. Numbers do not become product specifications merely because they appear in an analytic sweep.

### Gate L2 — physical architecture and production choices

Select source/modulator, optical coupler, substrate, material, prescription, PCB/SoC, battery, frame and supplier only after model-to-bench correlation; uncertainty and tolerance stack; DFM/DFT review; environmental/reliability testing; qualified safety review; fit/comfort evidence; repeatability across more than one assembly.

**Exit:** a defensible physical design baseline and verification plan, not merely a rendered concept.

### Workstream owners and dependencies

| Workstream | Primary output | Depends on |
|---|---|---|
| Optical physics | normalized literature ledger, ray/wave model, coupler comparison, eye-plane budget | task envelope, material/geometry inputs |
| ODE system | modular source/relay/guide interface and presentation capability | optical model and measurement fixture |
| OIS optics | eye/world camera geometry, slip observability, calibrated sensor paths | frame datums, sensor selection |
| Mechanical | parametric front/temple/hinge/carrier design, mass/CG and tolerance analysis | optical envelope, actual component datasheets |
| Electrical/power | display/sensor interfaces, power tree, flex and protection | selected module interfaces and timing budgets |
| Thermal/RF | coupled frame/skin thermal model, antenna and EMI test plan | power map, frame materials and actual radios |
| Runtime/control | typed presentation request, admission, fail-safe states and records | L0 contracts, Node A hardware ownership |
| Human factors | fit, comfort, focus and task protocols | P0/P1 bench qualification and safety review |
| Integration | P0 rig, evidence ledger, traceability and risk closure | all above |

### Recommended order of execution

1. Audit and stabilize the PR #34 branch documents, geometry, schemas and model assumptions.
2. Normalize the literature with common definitions, measurement planes and evidence class.
3. Audit the existing grating momentum screen, particularly refractive-index/angle consistency.
4. Extend analytic budget and pupil-coverage models with wavelength, field, pupil and polarization dimensions.
5. Define actual bench components and metrology instruments from available data sheets and resources.
6. Build P0 optical/mechanical fixture and source-disable monitor.
7. Run baseline source/relay/combiner measurement and preserve raw data.
8. Compare guide coupons with the same metrology procedure.
9. Correlate geometric/ray and wave models against bench results.
10. Use the resulting Pareto frontier to select the P1 monocular engineering mule.
11. Integrate OIS and world-registered presentation; prove frame-slip and time robustness.
12. Advance to binocular P2 only after optical, spatial, thermal, power, weight, fit, safety and reliability evidence justifies it.

---

## 13. Red-team questions and kill criteria

The programme should be willing to remove complexity.

1. **Does a custom waveguide outperform a reflective combiner on the selected task?** If not, retain the reference architecture and do not spend effort on custom fabrication prematurely.
2. **Does the chosen guide preserve the required continuous eye-box over the full field?** If the answer is no, change the architecture or task envelope; do not hide the failure in an average uniformity metric.
3. **Is microLED required?** If a microOLED source meets the real task envelope with lower engineering risk and acceptable power, microLED may remain a future branch rather than a first-product requirement.
4. **Does active pupil steering beat a static expanded pupil after tracking latency, power, actuator loss and fault cases are counted?** If not, remove it.
5. **Does foveated rendering save meaningful energy or improve useful detail after eye tracking and re-rendering costs are included?** If not, retain uniform rendering.
6. **Does the proposed 200-degree objective denote optical FOV, field of regard or workspace coverage?** If the terms remain conflated, stop claims and requirements work until they are separated.
7. **Does an OIS optical design actually distinguish eye rotation from eyewear slip?** Test the observability matrix and physical perturbation cases. More model parameters cannot recover information absent from the sensor measurements.
8. **Can the frame maintain calibration after repeated donning, hinge cycling, thermal change and minor mechanical disturbance?** If not, reduce mechanical sensitivity or provide a validated recalibration path.
9. **Is the optical source within the local thermal and safety envelope under sustained worst-case use and foreseeable faults?** If unknown, no human near-eye operation.
10. **Does each new subsystem create a measured system benefit or unlock a necessary capability?** If not, simplify.

A candidate is rejected or returned for redesign when it violates a hard constraint, cannot be calibrated, cannot be reproduced, has an unbounded failure state, or loses to a simpler matched baseline on the task-level Pareto frontier.

---

## 14. Open questions requiring owner decisions

These are not blockers to analytic work; they are explicit inputs to close before numerical budgets are frozen:

1. First P0 task and required visual content: reticle, text, cursor, spatial window or another task.
2. Initial reference topology: monocular optical bench with a birdbath/reflective combiner, or a supported waveguide module as the source/eye-plane baseline.
3. Required FOV and continuous 2D eye-box for that task.
4. Eye relief and prescription/fit range to evaluate.
5. Measurement equipment available or obtainable: radiometer, spectrometer, angular stage, pupil stage, high-speed camera/photodiode, reference tracker and thermal probes.
6. Candidate display modules and source-controller interfaces that can be procured and driven.
7. Which simulation tools are available/licensed for geometric optics and RCWA/FMM; the current branch does not claim that commercial solvers have been executed.
8. Acceptable local power and temperature envelope at the eyewear contact zones.
9. P1 host-assisted form factor and local compute boundary.

Where an input is unavailable, preserve a parametric study and record the missing datum. Do not invent vendor specifications.

---

## 15. Literature and standards register

### Research papers

- Yun et al. (2026), “Metasurface waveguides for all-day augmented reality glasses,” *Nature*, DOI: 10.1038/s41586-026-11277-x.
- Wang et al. (2026), “End-to-end design for full-color and large field-of-view computational holographic displays,” *Nature Communications*, DOI: 10.1038/s41467-026-78029-3.
- Wang et al. (2026), “Curved-Substrate Freeform HOE-Based Retinal Projection Augmented Reality Displays With Adaptive Eyebox Expansion,” *Laser & Photonics Reviews*, DOI: 10.1002/lpor.71683.
- Lyu et al. (2026), “Freeform holographic curved-waveguide retinal projection near-eye display,” *Optics Express*, DOI: 10.1364/OE.596116.
- Wang et al. (2026), “Collaborative optimization method of imaging consistency for near-eye display with dual focal planes and spatial multiplexing,” *Optics Express*, DOI: 10.1364/OE.601947.
- Lyu et al. (2025), “2D Pupil Expansion Full-Color Volume Holographic Waveguide AR Display,” *Laser & Photonics Reviews*, DOI: 10.1002/lpor.202502085.
- Wang & Luo (2026), hybrid PVG/SRG diffractive waveguide, *Laser & Photonics Reviews*, DOI: 10.1002/lpor.71296.
- Tian et al. (2025), “An achromatic metasurface waveguide for augmented reality displays,” *Light: Science & Applications*, DOI: 10.1038/s41377-025-01761-w.
- Shen et al. (2026), “Chromatic waveguide near-eye display with stacked volume holographic gratings,” *Displays*, DOI: 10.1016/j.displa.2025.103247.
- Freeform two-element projector and 1D geometric waveguide prototype (2026), *Optics and Lasers in Engineering*, DOI: 10.1016/j.optlaseng.2026.110121.
- Shi et al. (2025), “Flat-panel laser displays through large-scale photonic integrated circuits,” *Nature*, DOI: 10.1038/s41586-025-09107-7.
- Park et al. (2026), microLED/CMOS scale-up for AR display, *Laser & Photonics Reviews*, DOI: 10.1002/lpor.71634.
- Sun et al. (2026), “Efficient Nano-Optical Eye Tracking for Smart Glasses,” SIGGRAPH Asia 2026, project page: https://princeton-computational-imaging.github.io/NanoEyeTracking/
- Ma et al. (2026), “Eye tracking with a diffractive AR waveguide,” *Optics Letters*, DOI: 10.1364/OL.591132.
- “Anamorphic freeform design of glasses-type full-colour AR display using a holographic optical combiner,” *Scientific Reports* (27 October 2026), DOI: 10.1038/s41598-026-77098-0.
- “Augmenting reality with integrated photonics,” *Nature* (2026), DOI: 10.1038/s41586-026-11146-7.
- “Near-eye displays and visual aftereffects: a scoping review,” *Frontiers in Virtual Reality* (2026), DOI: 10.3389/frvir.2026.1842587.

### Standards to scope; not a compliance declaration

- ISO 15004-2:2024 — ophthalmic instrument optical-radiation hazard protection.
- IEC 62471 family — photobiological safety; scope must be checked for the actual source/product.
- IEC TS 60825-20:2025 — fault considerations for certain Class 1 face/eye-directed laser products; does not replace nominal-emission safety assessment.
- ISO/IEC 5927:2024 — AR/VR safe setup and use, immersion and workplace/consumer safety guidance.

### Evidence statement

Literature claims must be stored with DOI, publication date, device topology, measurement plane, FOV definition, eye-box definition, wavelength, polarization, luminance/efficiency definition, prototype type, sample count and caveats. A preprint, paper simulation, fabricated component, integrated bench prototype, wearable prototype and validated commercial product are different evidence categories.


---

## 16. Additional verified research updates — 28 December 2026

This section extends the literature scan after the initial research-plan commit. These results have different device topologies and must remain separate from one another in the evidence ledger.

### 16.1 Continuous active pupil steering: a narrow-FOV result, not a free eyebox upgrade

Dashdavaa et al., *Optics and Lasers in Engineering* 196 (January 2026), DOI 10.1016/j.optlaseng.2025.109407, report a holographic near-eye architecture using an electrically tunable liquid-crystal active beam deflector. The authors report continuous exit-pupil steering with approximately 11.8 mm eyebox expansion at 4.5 degrees steering and approximately 9 degrees horizontal FOV.

The important design distinction is between **moving an exit pupil** and **creating a large, simultaneous static 2D eye-box**. Active steering time-multiplexes where the optical energy is directed. Its success depends on eye-tracker observability, steering response, frame timing, actuator transition, illumination and fault behavior. ORANTHRA should compare total time-available coverage and gaze-to-photon latency against a passive pupil-expanded baseline. The reported 11.8 mm must not be read as a static 11.8 mm eye-box at the same time as a wide FOV.

### 16.2 MicroLED source-side beam shaping

A January 2026 *Advanced Science* paper, DOI 10.1002/advs.202523254, reports a pixelated on-chip silicon micro-reflector for microLED AR projection. The authors report reducing source divergence from ±70.5 degrees to ±39.4 degrees, increasing luminous flux within ±20 degrees by approximately 64%, and pixel crosstalk of 4.75%.

This is useful because it treats the source's angular distribution as something to engineer before asking the projector to collect and relay it. For ORANTHRA, compare a source-integrated micro-reflector with a separate collection optic in the same radiometric budget. The paper is not evidence that a complete waveguide engine or wearable has achieved those values. Add the reflector only if it improves eye-plane radiance, system efficiency, or package volume after including its own aperture, alignment and manufacturing cost.

### 16.3 Curved-waveguide retinal projection

Lyu et al., *Optics Express* 34 (2026), DOI 10.1364/OE.596116, report a freeform holographic curved-waveguide retinal-projection near-eye prototype. Its reported FOV is 61.75 degrees and its depth of field is 0.25 m to 3 m, with a see-through path described as high-transparency and low-distortion.

This is a distinct topology from an ordinary waveguide forming a virtual image at a conventional exit pupil. Retinal projection/Maxwellian-like approaches relax some accommodation demands by concentrating the delivered bundle, but that creates different pupil-tracking, exposure and fault-sensitivity questions. Keep this as a separate research branch with its own source and ocular-safety review. It must not be used to claim that a conventional non-retinal waveguide has already reached the same combination of FOV and depth range.

### 16.4 Curved-substrate freeform HOE with adaptive eyebox

Wang et al., *Laser & Photonics Reviews* (2026), DOI 10.1002/lpor.71683, report a curved-substrate freeform holographic optical element architecture with adaptive eyebox expansion for retinal-projection AR. This is relevant to the possibility of using the combiner's curvature and holographic wavefront shaping together, but the architecture remains a retinal-projection path, not a drop-in substitute for a planar OST waveguide. Extract the detailed FOV, eyebox, wavelength, optical power and safety conditions from the full paper before including it in any quantitative comparison.

### 16.5 Anamorphic freeform / holographic combiner

Han et al., *Scientific Reports* (27 October 2026), DOI 10.1038/s41598-026-77098-0, report an off-axis multiplexed holographic optical element combiner and anamorphic freeform design for a glasses-type full-colour AR display. The abstract reports 60 degrees diagonal FOV and 21 mm eye relief.

The immediate question for ORANTHRA is how the anisotropic freeform prescription distributes aberration and pupil tolerance in the horizontal and vertical axes. A large diagonal FOV and long eye relief do not establish eye-box size, brightness, MTF, see-through quality or wearable packaging. These values need the full paper's measurement conditions and an independently reproducible eye-plane test.

### 16.6 Integrated photonics as a light-engine toolbox

The 2026 *Nature* review “Augmenting reality with integrated photonics,” DOI 10.1038/s41586-026-11146-7, surveys integrated-photonics opportunities in AR display components and light engines. Treat PIC integration as a means of compacting, routing, splitting or conditioning light where its interfaces and losses are beneficial. It is not by itself a complete near-eye display architecture; coupling from the photonic circuit to free-space/guide modes, source integration, thermal stability, packaging and eye-plane performance still need to close.

### 16.7 Updated source-side and pupil-side comparison

The new findings sharpen three separate subproblems:

1. **Source phase-space control:** microLED pixel reflectors and freeform projectors can reshape the angular/spatial distribution before the guide.
2. **Guide light-routing degrees of freedom:** interwoven metasurfaces, stacked holograms, PVG/SRG hybrids and geometric guide paths distribute light through the slab and across the pupil.
3. **Eye-position adaptation:** active deflectors or OIS-aware pupil steering can move optical energy toward a tracked pupil.

These mechanisms solve different parts of the system. Combining one source-side improvement, one guide-side improvement and one active steering result does not yield a validated integrated system. Their losses, bandwidths, timing, tolerance, polarization, spectral and thermal constraints must be composed through a common forward model and then tested at the same artificial eye plane.

