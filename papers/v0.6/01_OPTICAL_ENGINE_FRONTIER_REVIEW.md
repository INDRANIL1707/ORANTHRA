# ORANTHRA Optical Engine — Frontier Candidate Review v0.6.0

Status: candidate review, not a selected topology or optical safety assessment.

## The product path

A near-eye display is the complete chain: emitter/microdisplay and driver → spectrum/polarization/illumination → collimation and pupil formation → input coupler → waveguide/combiner → extraction and pupil expansion → eye box/pupil plane → eye. Frame datums, source mounts, waveguide wedge, hinge play, eye relief, pupil position, camera/IMU transforms and thermal deformation couple this optical path to spatial registration and power.

A source luminance or a visually convincing render does not establish eye-plane luminance, optical efficiency, MTF, distortion, usable 2D eyebox, transmission or eye-safety. Every metric needs measurement plane, spectrum/angle, aperture, pupil position, ambient and thermal conditions, uncertainty and raw-data traceability.

## Candidate families retained

| Candidate | Potential value | Main uncertainty to test |
|---|---|---|
| Birdbath / reflective combiner | Inspectable, low-complexity breadboard | Volume, see-through loss, ghosting, polarization and packaging |
| Reflective or geometric waveguide | Thin form factor, potential broadband behavior | Field quality, pupil uniformity, surface/process tolerance |
| Diffractive waveguide | Thin integration and designed pupil expansion | Wavelength/angle response, colour nonuniformity, rainbow/ghost artifacts, yield |
| Spatially varying/interwoven metasurface guide | New angular-control and thin-guide research direction | Fabrication repeatability, full-colour uniformity, environmental stability and yield |
| 1D geometric guide plus freeform/pupil-splitting engine | Potentially lightweight projector, different pupil-expansion architecture | Asymmetric eye box, placement, FOV, field MTF and usable pupil |
| Volume holographic/engineered grating | Spectral/angular design flexibility | Bandwidth, material ageing, temperature and repeatability |
| Video passthrough | Occlusion/compositing alternative | Photon-to-photon latency, camera exposure and registration, energy |
| Scanning/laser projection | Potentially compact projection geometry | Scan-fault safety, speckle, alignment and qualified output shutdown |

## Research references to evaluate—not product guarantees

Yun et al., “Metasurface waveguides for all-day augmented reality glasses,” Nature 659, 640–646 (published 11 November 2026), DOI 10.1038/s41586-026-11277-x, reports a dual-layer interwoven metasurface prototype with 30° FOV, an 8 × 8 mm² 2D eyebox and a 1.5 mm guide stack; reported average luminance efficiency is 1,938 nits/lm and maximum 4,225 nits/lm under paper-specific conditions.

Wang et al., “Design and fabrication of a freeform optical engine for full-color geometric waveguide augmented reality glasses,” Optics and Lasers in Engineering, article 110121, DOI 10.1016/j.optlaseng.2026.110121, was online-first by late December 2026 although issue metadata is January 2027. The reported prototype combines a two-element freeform engine with a 1D geometric guide, with 28° FOV, 0.77 g optical-element mass and 5,700 nits/lm. This is not total wearable mass or independently matched luminance performance.

Applied Materials’ June 2026 SENZ announcement describes an integrated subsystem combining waveguide optics, light engine, sensing, vision correction and electronic dimming. It is a supplier announcement, not an independent benchmark. These developments support a co-design review of source, optics, sensors, thermal, packaging and calibration as one product boundary.

## Calibration and exit criteria

Build a rigid optical breadboard, then a datum-controlled mechanical mule, and only then an integrated wearable. Measure:
- FOV (horizontal, vertical and diagonal), local pixels/degree and MTF across field;
- luminance and spectrum at a defined eye plane across pupil positions and modes;
- eyebox coverage and uniformity, colour, transmission/ambient contrast, distortion, ghost/stray light;
- camera-to-display spatial transform and photon-to-photon / motion-to-photon latency;
- source/driver power, thermal drift, frame deformation, reassembly and multi-unit variation;
- instrument IDs, calibration references, uncertainty/covariance, exact geometry/source mode and raw artifact hashes.

Do not compare research metrics named nits/lm, panel nits, luminous flux or radiant watts unless the definitions, spectral weighting, measurement aperture and plane match. A ray model may handle freeform/reflective optics; periodic diffractive waveguide behavior requires a capable wave/grating solver, appropriate license and convergence checks. Final acceptance still requires calibrated physical measurements. No safety class or emission limit is assigned by this document.