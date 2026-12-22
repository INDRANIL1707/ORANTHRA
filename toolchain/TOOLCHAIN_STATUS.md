# ORANTHRA toolchain status — v0.5.0

As-of date: 2026-12-22. Candidate tool versions are pinned in `toolchain/toolchain.lock.yaml` in the local authoring package. A version mention is not proof an executable was installed or run.

## Proposed baselines

- Blender 5.2.5 LTS for repeatable scene production; separate compatibility probe against 5.3.0 stable.
- OpenUSD 26.11.1 for scene composition/interchange, not physics equivalence.
- Isaac Lab 3.0.x with an explicit Isaac Sim/physics backend and solver configuration per experiment.
- FreeCAD 26.3 / OpenSCAD 2021.01 for mechanical and parametric envelope work.
- Python 3.13.5 for the current local CPU scripts; Graphviz 2.42.4 for editable diagrams.
- Candidate analog/digital verification stack: ngspice/Xyce + Xschem; SystemVerilog + Icarus/Verilator; Yosys/SymbiYosys and supported formal solver; OpenROAD only with a compatible PDK and libraries.
- Candidate neural/data stack: MNE-Python, BIDS EEG, NWB/HDMF, NumPy/SciPy and strict dataset lineage/split audits.
- Optical solver remains open pending selected source/coupler and license review; use ray/wave/grating-capable tools appropriate to the mechanism.

## What actually ran in the v0.5 authoring environment

Python tests, schema validation, synthetic calibration/throughput/split-audit experiments, Graphviz diagram rendering, OpenSCAD STL export, Pandoc/LibreOffice paper builds and PDF/DOCX page rendering/inspection. No physical hardware test was run.

## Missing external runtimes in the authoring environment

Blender, Isaac Lab/Isaac Sim, a standalone OpenUSD parser/runtime, FreeCAD, Gmsh, ngspice/Xyce/Xschem, Icarus/Verilator/Yosys/OpenROAD and an optical waveguide solver were not installed. Their source build scripts/contracts are delivered locally, but no results from those tools are claimed. Final dependency locks must include OS/architecture, GPU driver/CUDA, exact simulator patch, environment/container digest and hardware/tool versions.
