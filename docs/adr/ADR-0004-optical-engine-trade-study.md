# ADR-0004: Optical engine topology remains a measured trade study

- Status: Proposed; owner decision required
- Date: 2026-12-22

## Context

The display path couples source radiance, illumination/pupil formation, input coupler, propagation, extraction, eyebox, eye relief, ocular geometry and the mechanical stack. These variables are not independent: increasing FOV can reduce eyebox or efficiency; higher luminance raises source power and thermal load; eye relief changes mechanical envelope and registration; spectral and polarization choices affect coupling and colour uniformity. Generic RGB rendering or a CAD cross-section does not predict diffraction efficiency, waveguide ghosting, MTF, pupil replication or safety.

## Decision proposal

Keep three distinct candidate families alive until a requirements envelope and an optical model are correlated against measurements: (A) near-eye birdbath/reflective combiner as a low-complexity baseline; (B) diffractive or geometric waveguide; (C) volume-holographic or other engineered coupler as a research option. Video passthrough is a system alternative, not a drop-in optical-combiner equivalent. Exact variants depend on eye box/FOV, image quality, transparency, form factor and manufacturability.

Required metrics include FOV by axis; eye relief/eye box; exit-pupil uniformity; luminance and spectral radiance at defined planes; optical efficiency; resolution/MTF; distortion; chromatic and polarization artefacts; ghost images/stray light; latency; power/thermal; ambient contrast; tolerance sensitivity; alignment repeatability; and test instrument uncertainty. Use an optical ray/wave solver matched to the mechanism and license, then correlate to pupil-position scans and calibrated photometry.

## Consequences

No waveguide, coupler, source or optical safety claim is locked by the v0.5 pictures. The current diagram is an interface/beam-path blueprint; CAD dimensions are illustrative. A component topology can be selected only after a target task and measured acceptance envelope, tolerance stack and safety review exist.
