# ORANTHRA Hardware R&D papers — v0.5.0

This directory is the reviewed manuscript set for ORANTHRA's hardware workstream. The full local release archive contains the six long-form Markdown papers with DOCX/PDF exports; the GitHub PR currently carries the core architecture review/decision layer and calibration/dataset schemas. The manuscript package is versioned with the local release and should be added to this tree as exact source files in the subsequent publication pass; do not reconstruct PDF content by copying rendered text.

## Manuscript index

1. Main architecture white paper — system block architecture, L0/L1/L2 lock strategy, four-plane connectivity, BCI/interaction authority and multi-fidelity verification.
2. Optical engine engineering review — source-to-eye chain, optical topology trade-offs, measurement quantities, eye-box calibration and safety gates.
3. Neural acquisition and BCI hardware — AFE/ADC, noise and timing, signal quality, data lineage, cross-subject/session generalization and protected action boundary.
4. Connectivity and time fabric — link-family mapping, raw-rate/buffering equations, clock transform/uncertainty and failure semantics.
5. Calibration, datasets and evidence — CAL-C0..CAL-C5, uncertainty propagation, provenance and grouped split rules.
6. Spatial HCI/digital twin/workflow — OpenUSD/Blender/Isaac Lab authority, test tiers and cross-agent review procedure.

**Evidence status:** proposal manuscripts are not product specifications. Physical hardware measurements, external simulator results and independent reproduction remain separate evidence requirements.