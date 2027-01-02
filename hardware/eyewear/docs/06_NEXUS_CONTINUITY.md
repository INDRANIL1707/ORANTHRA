# NEXUS → ORANTHRA Hardware / OS Continuity Register

ORANTHRA is the current product and system identity. NEXUS is historical lineage; no parallel NEXUS programme is created by this migration.

## Preserved research
The NEXUS source corpus includes:
- Optical Engine Deep Dive v1.0 (23 Oct 2026): source/modulator separation; beam conditioning; coupling; waveguide and pupil expansion; scanning, PIC/SLM, metasurface and freeform branches; safety and toolchain.
- Nexus Optical Engineering Architecture (26 Sep 2026): source-agnostic near-eye imaging and closed-loop optical supervision.
- NEXUS Master Build Prompt and later ORANTHRA Master Prompts: semantic OS, virtual sensors, datasets as executable replay devices, CAD and physical integration roles.
- Technical R&D whitepaper: candidate scalar diffraction, RCWA/FMM, FDTD, neural holography and geometric/physical simulation layers.
- NEXUS STEP assembly and Digital Twin v1.3 historical validation record.
- NEXUS multi-archive audit: typed event/clock and kernel contracts; CAD/source synchronization and physical-twin limitations.

## Preserved architectural invariants
- Distributed human–compute environment; eyewear is an endpoint, not the entire product.
- Semantic scene and presentation intent are hardware-independent.
- ODE provider is an adapter; GUI/scene semantics do not directly drive physical optics.
- Sensor input is evidence, not intent; inference is not authorization.
- Datasets become virtual sensors through replay adapters with time/calibration/provenance.
- Local deterministic visual path and independent safe source-disable.
- Optical, neural, spatial, power, thermal and compute decisions are co-designed.

## Current ORANTHRA relation
- Main branch already includes HAA-0.2 physical hardware interfaces and ODE/OIS boundaries.
- OS Layer / Sensorium / intent-to-command work is under open review PR #28 (not merged to main at this snapshot).
- This eyewear increment is stacked as its own branch over main and connects via typed request, capability, event, calibration and safety contracts.
- Current CAD derives from one JSON parameter file to avoid the NEXUS audit's manual JSON/OpenSCAD/USD dimension drift.

## Migration rules
Preserve old NEXUS assets as immutable files with hashes and historical dates. Write ORANTHRA interpretation in new documents. A legacy source or build log is not proof of current hardware. The historical STEP assembly is reference geometry only; it is not reconstructed or manufactured by this increment.