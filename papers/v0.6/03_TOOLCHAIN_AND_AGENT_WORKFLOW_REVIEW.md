# ORANTHRA Hardware Toolchain, Source Control and Agent Workflow — Review v0.6.0

Status: repeatable-workflow proposal. Version pins distinguish upstream target from installed/executed tools.

## Source chain

Git commit + accepted ADRs + schemas + tests + raw experiment outputs and hashes define canonical engineering state. Papers, diagrams, PDF/DOCX and Notion are derived/publication or coordination artifacts. Generated files identify the source revision/configuration and should be rebuilt rather than hand-edited. A tool version in a lock file does not imply it was installed or run.

## Toolchain domains

| Domain | Recommended tools / references | Required artifact | Validation boundary |
|---|---|---|---|
| Product requirements and interfaces | Markdown, JSON Schema, YAML/CSV, GitHub PR/ADR | Requirements seed, ICD, traceability and evidence labels | No design is accepted before owner-approved criteria |
| Parametric envelope/mechanics | OpenSCAD for quick envelopes; FreeCAD 26.3 for parametric CAD and mass properties | Native CAD, datum/tolerance stack, assembly and mass ledger | Schematic STL is not manufacturing geometry; CAD alone is not fit validation |
| Visual scene | Blender 5.2.5 LTS baseline; 5.3 stable compatibility probe; OpenUSD 26.11.1 | Scene, asset manifest, hashes, camera settings and screenshot/output | OpenUSD composition and rendering are not physics or optical-waveguide proof |
| Spatial physics/task | Isaac Lab 3.0.x with exact Isaac Sim version and explicit PhysX/Newton/other backend; Unreal only if target task requires interactive rendering | Task source, solver/timestep/backend/seed manifest and replay trace | Different backends do not imply equivalent physical results |
| Optical model | RayOptics for suitable geometric/paraxial analysis; RCWA/FDTD/grating-capable or commercial optics solver when diffraction dominates | Lens/guide model, materials, boundary conditions, convergence and residuals | Blender/RayOptics do not certify diffractive waveguide behavior or eye safety |
| PCB/analog | KiCad 10.0; ngspice/Xyce/Xschem as selected | Schematic/PCB, BOM, ERC/DRC, AFE source-impedance/noise/alias test | Tool run is not physical SI/PI/EMC/thermal evidence |
| Embedded/RTL | Zephyr 4.5.0 on supported boards, cocotb 2.1.0, Verilator/Icarus; Yosys/SymbiYosys; vendor FPGA tools | Drivers, unit tests, waveform/coverage, formal assumptions/proofs, timing reports | Python contract tests do not establish FPGA timing closure |
| Neural/datasets | MNE-Python, MOABB, BIDS EEG, NWB/HDMF where suitable | Data manifest, raw hashes, calibration/placement metadata, grouped split audit | Public datasets and random-window accuracy do not establish on-device cross-user results |
| CI and publishing | Python/pytest/jsonschema, Pandoc, LibreOffice, pypdf and render QA | Test logs, source manifests, rendered-page check and SHA-256 | CI covers only its explicit paths; absence of a failed CI does not mean success |

## Version and source policy

Record OS/architecture, GPU/driver/CUDA, lockfile/container digest, exact simulator and solver patches, source revision, scene/material/model hashes, parameters, seed, logs and output hashes. Avoid floating branch names on repeatability-critical work. Review licenses before vendoring code or publicizing commercial supplier data.

The repository index links official repositories: FreeCAD (github.com/FreeCAD/FreeCAD), OpenUSD (github.com/PixarAnimationStudios/OpenUSD), Isaac Lab (github.com/isaac-sim/IsaacLab), Blender (blender.org), RayOptics (github.com/mjhoptics/ray-optics), KiCad (github.com/KiCad/kicad-source-mirror), Zephyr (github.com/zephyrproject-rtos/zephyr), cocotb (github.com/cocotb/cocotb), MNE-Python (github.com/mne-tools/mne-python), MOABB (github.com/NeuroTechX/moabb) and NWB/HDMF (nwb.org).

## Agent workflow

1. Snapshot branch, baseline commit, working tree, ADRs, issues/PRs, interface IDs and prior artifacts before building.
2. Name one bounded question, one lead and a different independent verifier; record assumptions allowed/forbidden and falsifier/kill condition.
3. Build in an isolated branch or unique namespace; source changes and tests precede polished drawings/papers.
4. Run the target tool if available. If absent, label source-only and do not claim execution. Keep failed runs and negative findings.
5. Test units, boundary conditions, evidence labels, calibration validity, data leakage, resource use, clock and fault paths.
6. Compare disagreements against exact definitions, units, source versions, assumptions and metric boundaries; do not vote among agents.
7. Update ICD/ADR/traceability and run regression from a clean checkout.
8. Have an independent red-team attempt to falsify the claim; authoring agent cannot self-accept.
9. Render/inspect papers and diagrams, update manifests/hashes, then open a draft PR with source list and non-claims.
10. Update Notion as a mirror of the exact commit/PR and outstanding decisions, not as an alternative source of truth.

## Publication pipeline

- Architecture white paper: can be reviewed now as a proposal if assumptions and unverified subsystems are visibly labelled.
- Methods/calibration paper: wait until the instrumented protocol and data can be independently reproduced.
- Optical paper: wait until an actual source/guide has an appropriate optical model and calibrated eyebox/MTF/photometric evidence.
- Neural/BCI paper: wait until modality and task are selected, raw acquisition is calibrated, conventional baselines and leakage-safe splits are run, and false-activation/abstention are reported.
- Integrated system results: wait until one correlated trace links sample capture, calibration, state estimation, action receipt, photons, rail power and temperature.

## Non-claims

This branch does not assert Blender/Isaac Lab/Unreal, optical wave solver, analog simulator, FPGA toolchain, physical BCI or optical test executed. It does not include the user's future intelligence model. That integration remains an explicit dependency and must preserve model/input/output hashes, calibration/quality state, abstention and local execution authority.