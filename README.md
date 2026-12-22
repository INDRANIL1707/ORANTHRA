# ORANTHRA Hardware R&D — v0.5.0

**Release class:** hardware architecture research baseline and interface-freeze candidate; not a production/fabrication release.

**Scope distinction:** this repository contains ORANTHRA hardware, sensing, connectivity, display optics, digital-twin, calibration and verification engineering. It is not the umbrella RDC/ARC/RCPA-MF theoretical-computing programme and is not a fellowship-writing workstream. Compatible methods (evidence classes, provenance, cross-agent review, reproducible experiments) are reused by reference; the ORANTHRA hardware requirements and acceptance decisions remain local to this repo.

## What v0.5 advances

- Reconciles current public technology information as of **2026-12-22**: MIPI A-PHY v2.1 and CSI-2 v4.2; PCIe 7.1; USB4 80-Gbps certified-link capability; IEEE 802.1AS timing and time-integrity work; Isaac Lab 3.0 multi-backend architecture; Blender 5.2 LTS / 5.3 stable; OpenUSD 26.11.1. These are reference points, not automatic component selections.
- Deepens the optical engine to an end-to-end source → illumination/relay → pupil management → in-coupler → waveguide/combiner → out-coupler → eyebox → eye model, including measurable optical budgets, tolerances, calibration, safety and manufacturability gates.
- Separates **neural acquisition hardware** from the **BCI/interaction engine**. It gives near-term non-invasive EEG/sEMG/electrode interfaces a credible path while keeping intracortical and stimulation systems explicitly outside consumer-prosumer product assumptions.
- Turns connectivity into four planes: payload, command/control, synchronized event/time, and power/reset/safety. It ties links to use cases rather than treating peak throughput as application performance.
- Introduces a versioned calibration record contract, uncertainty propagation, synthetic bench fixtures, group-aware dataset splitting, a link/rate experiment and release gates.
- Adds visual artifacts: system/connectivity diagrams, optical path drawing, neural data path, a parametric OpenSCAD frame/engine envelope, a minimal OpenUSD scene, and a Blender build script. They are explanatory envelopes, not industrial-design or optical prescription files.
- Adds agent-workflow prompts for optics, neural/BCI, connectivity, calibration/datasets, virtual simulation, independent red-team and release control.

## Design-lock position

**Freeze the contracts, not unmeasured parts.** Candidate L0 freezes now: units and coordinate conventions, evidence/provenance labels, clock uncertainty, immutable raw data, engine authority, typed command envelopes and independent safety authority. Candidate L1 interface budgets freeze after an owner-selected use case and a correlated virtual/bench vertical slice. Candidate L2 parts, geometry, material stack and supplier selection freeze only after measured tolerance, optical, signal-quality, power/thermal, reliability and cost evidence.

This is a research release; **nothing in v0.5 is silently accepted as a product requirement**. Values identified as `illustrative`, `scenario`, or `provisional` are parameter-study values, not ORANTHRA requirements.

## Reproduction

From the package root, Python 3.10+ is the baseline for the core scripts (the authoring runtime used Python 3.13.5):

```bash
python -m pip install -r requirements-hardware.txt
PYTHONPATH=. python -m pytest -q tests
python scripts/validate_hardware_package.py
python scripts/validate_dataset_manifest.py
python experiments/v0.4/run_virtual_federation_experiments.py
python experiments/v0.4/neural_stream_budget.py
python experiments/v0.5/run_architecture_experiments.py
```

The core tests use synthetic data and CPU-only contracts. They do **not** represent an external Isaac Lab/Blender/Unreal run, a trained intelligence model, an FPGA result, a medical study, or optical/BCI bench measurement.

## Main deliverables

- `papers/v0.5/00_ORANTHRA_HARDWARE_ARCHITECTURE_WHITEPAPER.md`
- `papers/v0.5/01_OPTICAL_ENGINE_ENGINEERING_REVIEW.md`
- `papers/v0.5/02_NEURAL_AND_BCI_HARDWARE_ARCHITECTURE.md`
- `papers/v0.5/03_CONNECTIVITY_AND_TIME_FABRIC.md`
- `papers/v0.5/04_CALIBRATION_DATASET_AND_EVIDENCE_PROTOCOL.md`
- `papers/v0.5/05_SPATIAL_HCI_DIGITAL_TWIN_AND_AGENT_WORKFLOW.md`
- `hardware/docs/20_ARCHITECTURE_LOCK_AND_DECISION_REGISTER.md`
- `hardware/schemas/calibration_record.v0.5.schema.json`
- `hardware/schemas/dataset_manifest.v0.5.schema.json`
- `toolchain/toolchain.lock.yaml`
- `prompts/v0.5/`
- `sim/openscad/oranthra_spatial_hci_envelope.scad`
- `sim/usd/oranthra_hardware_federation.usda`
- `sim/blender/build_oranthra_v05_scene.py`
- `artifacts/v0.5/VALIDATION_REPORT.md`

## Source-of-truth and collaboration

Accepted Git commits + ADRs + tests + hashed experiment outputs are the canonical engineering state. Notion is a coordination/readable-debrief mirror, not an alternative to source control. Every agent must name the baseline commit and deliver artifact paths, commands, test results, claim status, limitations and conflicts. No agent self-accepts its own design. Never overwrite `main` without a reviewed change set.

## Limitations

No actual optical prescription, manufacturing drawings, PCB schematic/layout, final component BOM, verified device enclosure, complete medical-device safety case, firmware timing proof, trained intelligence model, or physical sensor calibration is included. The project must select a first end-to-end proving task and requirements envelope before these can responsibly be locked.
