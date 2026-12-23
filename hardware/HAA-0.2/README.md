# ORANTHRA Hardware Architecture — HAA-0.2

Release 0.2 · 22 December 2026 · Research architecture and experiment specification.

This folder is the canonical hardware workstream. It covers optical engine, neural acquisition, BCI inference boundary, other HCI engines, OCSF connectivity/synchronization, IPP architecture, physical packaging, toolchain, experiments and fellowship documentation.

## Read order

1. docs/architecture/HAA-0.2-master-architecture.md — system boundary and nodes/domains.
2. docs/optical/OPT-01-optical-engine-architecture.md — optical physics, source/coupler/waveguide/EPE, calibration and bench plan.
3. docs/neural/NEU-01-neural-acquisition-and-bci-engine.md and docs/neural/BCI-02-closed-loop-inference-and-evaluation.md — acquisition/BCI distinction, EEG increment test and false-activation limits.
4. docs/connectivity/OCSF-01-connectivity-and-synchronization.md — physical bus candidates, capture-time, clock uncertainty, QoS and recovery.
5. docs/processor/IPP-01-information-processing-processor.md — IPP block architecture and software/FPGA/ASIC proof sequence.
6. docs/verification/verification-and-experiment-plan.md — work packages, metrics and release gates.
7. docs/toolchain/TOOLCHAIN-01-research-and-build-toolchain.md and docs/agentic/AGENT_WORKFLOW.md — tools, ownership and parallel agent process.
8. papers/ORANTHRA_Hardware_Whitepaper_HAA-0.2.md — fellowship-oriented white paper.

## Physical node partition

- Node A — eyewear: optical display, local visual/pose path, eye tracking, cameras, IMU, audio/haptics and battery.
- Node B — body-worn modules: EEG/EOG acquisition and separate sEMG modules, each with local AFE/ADC/clock/quality monitoring.
- Node C — compute reservoir: IPP, CPU/GPU/NPU/DSP, memory, model runtime, policy/security and orchestration.
- Node D — external device fabric: phones, PCs, workstations, displays, peripherals and authorized external neural devices.

## Key rules

- H1 neural acquisition reports measurements; BCI builds calibrated hypotheses and feedback.
- EEG, EOG, sEMG and optical gaze preserve distinct measurement semantics.
- First BCI baseline is task-dependent gaze + sEMG + EOG + IMU + voice/vision/context. EEG is an incremental arm with artifact controls and held-out session tests.
- Optical system is judged on coupled FOV, eye-box, eye relief, radiance, throughput, MTF, colour, transmission, mass, power, heat and manufacturability.
- OCSF envelope carries capture timestamp, source clock domain/epoch, uncertainty, calibration, quality, sequence, expiry and payload descriptors.
- IPP must beat tuned CPU/DSP/NPU baselines on a profiled workload before an FPGA block is promoted.
- No artifact in this release is hardware qualification or a clinical claim.

The complete release package also contains the fellowship PDF, offline interactive architecture explorer, editable SVG schematics, OpenSCAD envelope, STL, renders, scripts, configurations and role-specific agent prompts.
