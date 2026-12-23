# ORANTHRA/RHWCC literature delta — 22 December 2026

This is a source-led update to the v0.20 literature and experiment atlas. The entries below are external research results, not ORANTHRA measurements. Their benchmark boundaries and limitations must be retained in downstream comparisons.

## Near-eye optical systems

**Yun et al., “Metasurface waveguides for all-day augmented reality glasses,” Nature 659, 640–646 (2026), published 11 November 2026.** DOI: https://doi.org/10.1038/s41586-026-11277-x. The reported prototype uses spatially varying interwoven metasurfaces and a dual-layer waveguide; it reports 30° FOV, 8 × 8 mm² two-dimensional eyebox, 1.5 mm thickness and average luminance efficiency 1,938 nits/lm (maximum 4,225 nits/lm). These are values from that paper's particular prototype and measurement definition, not a universal waveguide capability and not a target automatically adopted by ORANTHRA. The result supports treating spatially varying metagrating degrees of freedom as an active architecture candidate, while the 30° FOV makes the remaining wide-FOV versus eyebox/efficiency trade explicit.

**Chen et al., “Penta-channel waveguide-based near-eye display with two-dimensional pupil expansion,” Displays (July 2025), Article 102999.** DOI: https://doi.org/10.1016/j.displa.2025.102999. The article reports a five-channel design with 109° diagonal FOV, 10 mm eye relief, 6.2 × 6.2 mm² exit pupil and 54% pupil uniformity. Treat this as a different optical architecture and metric boundary; it is not directly comparable to the 2026 metasurface prototype without matching spectrum, efficiency definition, eyebox, eye relief and image-quality conditions.

**Shramkova and Maudet, “Achromatic metagratings for single-layer waveguide near-eye display,” Optical Architectures for Displays and Sensing in AR/VR/MR VII (2026).** DOI: https://doi.org/10.1117/12.3080725. The proceedings record describes multi-layer achromatic metagrating methods, dual-mode symmetric in-coupling, angular pupil tiling and polarization multiplexing. Keep it as a candidate method; the abstract alone is not evidence of an integrated wearable prototype.

## Neural and somatic interfaces

**Spacone et al., “SilentWear: an Ultra-Low Power Wearable System for EMG-based Silent Speech Recognition,” arXiv:2603.02847 (3 March 2026); journal early access in IEEE Sensors Journal (15 October 2026).** Preprint: https://arxiv.org/abs/2603.02847. The journal abstract describes 14 differential channels and an eight-command task, with 77.5% silent-speech accuracy in its cross-validated setting and 58.7% in its inter-session setting; it reports 2.47 ms inference latency and 63.9 μJ per inference on an MCU. The arXiv and later journal abstract have slightly different vocalized-speech cross-validation values, so the source version must be pinned before any exact comparison. Crucially, this is a restricted command vocabulary, not continuous unconstrained speech or arbitrary thought decoding. It is highly relevant as an edge somatic baseline and as evidence that re-donning/session drift must be measured.

**Tang et al., “Sensing technologies for silent speech interfaces,” Nature Sensors 1, 16–26 (2026), published 15 January 2026.** DOI: https://doi.org/10.1038/s44460-025-00010-2. This review surveys silent-speech sensing modalities. It motivates a multi-physics comparison rather than assuming EEG is the sole or best consumer receiver.

**Keerthana et al., “Decoding of Imagined Speech Using EEG: An Overview of Techniques, Applications, and Challenges,” IEEE Access 14, 102454–102472 (2026), published 29 June 2026.** DOI: https://doi.org/10.1109/ACCESS.2026.3708197. The review analyses 28 studies and highlights protocol variation, prompt/label design, acquisition and generalization as central limitations. It reinforces our separation of imagined-speech decoding from silent articulation EMG, motor imagery and clinical invasive speech decoding.

## Architecture and implementation implications

1. Near-eye optical candidates must be benchmarked with matched definitions: FOV axes, pupil/eyebox, eye relief, luminance plane/spectrum, uniformity, optical efficiency, MTF/PSF, distortion, transmission, thermal and tolerances.
2. The first practical somatic comparison should include conventional controls and sEMG/IMU, not assume an EEG-only BCI path. Include participant/session/donning splits and null false activations.
3. An architecture paper must compare RHWCC against context-aware computing, mixed-initiative interaction, HRI/shared autonomy, existing OS-agent systems and distributed workflow orchestration. The name and six-state partition alone do not establish novelty.
4. Report task-level value after sensing, calibration, conversion, compute, communication, scheduling, thermal support and recovery; do not quote isolated model latency as end-to-end interaction latency.
