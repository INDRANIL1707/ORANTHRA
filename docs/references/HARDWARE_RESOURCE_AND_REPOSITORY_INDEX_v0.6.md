# ORANTHRA Hardware R&D — Resource and Repository Index v0.6.0

This is an entry point to upstream tools and evidence sources. A link is not proof the tool has been run or that a hardware capability has been selected.

## Optical / AR glasses
- Nature 2026 metasurface waveguide research: https://www.nature.com/articles/s41586-026-11277-x
- Freeform projector + 1D geometric guide (online-first, issue metadata Jan 2027): https://doi.org/10.1016/j.optlaseng.2026.110121
- AR light-engine power review, Advanced Photonics: https://doi.org/10.1117/1.AP.7.3.034001
- MicroLED/CMOS integration review: https://doi.org/10.1002/lpor.71634
- Applied Materials SENZ integrated visual system (supplier statement): https://www.appliedmaterials.com/us/en/newsroom/press-releases/061726-applied-materials-unveils-senz-visual-system-next-gen-smart-glasses.html
- RayOptics geometric/paraxial analysis: https://github.com/mjhoptics/ray-optics
- OpenUSD: https://github.com/PixarAnimationStudios/OpenUSD
- Blender: https://www.blender.org/
- FreeCAD: https://github.com/FreeCAD/FreeCAD
- Optical grating/waveguide requires a solver matched to diffraction; RayOptics and Blender do not establish waveguide efficiency or safety.

## Neural and somatic sensing
- TI ADS1299 biopotential AFE: https://www.ti.com/product/ADS1299
- OpenBCI Cyton documentation: https://docs.openbci.com/Cyton/CytonSpecs/
- MNE-Python: https://github.com/mne-tools/mne-python
- MOABB: https://github.com/NeuroTechX/moabb
- BIDS EEG: https://bids-specification.readthedocs.io/en/v1.11.1/modality-specific-files/electroencephalography.html
- NWB / HDMF: https://nwb.org/about-nwb/
- TI or OpenBCI boards are candidate development fixtures, not final product or medical validation.

## Connectivity and time
- MIPI CSI-2: https://www.mipi.org/specifications/csi-2
- MIPI DSI-2: https://www.mipi.org/specifications/dsi-2
- MIPI A-PHY: https://www.mipi.org/specifications/a-phy
- PCI Express specifications: https://pcisig.com/specifications
- USB4: https://usb.org/usb4
- IEEE 802.1AS-2025: https://standards.ieee.org/ieee/802.1AS/11968/
- IEEE 802.1ASed-2026: https://standards.ieee.org/ieee/802.1ASed/11749/
- Endpoints, PHY mode, electrical conditions, queueing and clock uncertainty must be verified on the actual target; standards maxima do not equal application throughput or latency.

## Firmware / validation
- Zephyr RTOS: https://github.com/zephyrproject-rtos/zephyr
- cocotb: https://github.com/cocotb/cocotb
- KiCad: https://github.com/KiCad/kicad-source-mirror
- OpenSCAD: https://github.com/openscad/openscad
- Isaac Lab: https://github.com/isaac-sim/IsaacLab

## Dataset and reproducibility
- Dataset manifest/calibration/profile schemas and validation commands are versioned in this repository.
- The full local ZIP contains the 60-test baseline, CPU experiments, rendered output documents, source scenes and visual artifacts. GitHub branch includes source-controlled review files only; do not claim PDFs or physical results are present unless committed.
- Evidence classes are separate: assumptions/derived calculations, synthetic data, simulation, measured bench, measured user study and independent replication. Never use synthetic data as measured.
- First useful experiment: correlate one sensor event and one calibrated spatial/display response with raw artifact hashes, hardware capture timestamps, clock uncertainty, measured photon timing and a recoverable command receipt.

## Product lock strategy
Freeze L0 contracts first, L1 measured interface budgets second, L2 physical parts only after correlated virtual-to-bench verification. Use a separate agent to falsify each major claim; the authoring agent cannot self-accept.

## v0.6.4 artifact integrity and acceptance decisions
- Local byte verifier: hardware/models/content_addressed_artifacts.py; verifies SHA-256 below a declared root and rejects traversal/symlink escape.
- Guard-banded acceptance: hardware/models/acceptance_decision.py; uncertainty interval over upper/lower/within-limit rules; no automatic gate closure.
- Schemas: hardware/schemas/evidence_artifact_manifest.v0.6.4.schema.json and hardware/schemas/acceptance_decision.v0.6.4.schema.json.
- experiments/v0.6/run_evidence_integrity.py validates a synthetic byte manifest while keeping the decision open; no physical data.
