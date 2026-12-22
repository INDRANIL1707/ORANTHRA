# ORANTHRA

ORANTHRA is a research and engineering programme for a heterogeneous human–computer interaction and computing environment. Its long-term direction combines optical spatial interaction, multimodal HCI, neural/neuromotor sensing, an information-processing substrate and a vendor-independent device/runtime ecosystem.

## Current hardware release

**HAA-0.2 — Hardware Architecture and Experiment Baseline** is the physical hardware and hardware-interface workstream. It is separate from the software/runtime lineage and from the independent RDC/ARC computational-substrate programme.

Start here: hardware/HAA-0.2/README.md.

## HAA-0.2 architecture

- H1 Neural Acquisition Engine: EEG/EOG/sEMG electrodes, low-noise AFE, ADC, clocking, contact/quality monitoring and acquisition transport.
- BCI Engine: separate closed-loop inference and feedback system. It emits calibrated intent hypotheses with a mandatory NONE/ABSTAIN state; it does not issue direct hardware commands.
- H2 Optical Engine: microdisplay/source, collimation, in-coupler, waveguide, one-/two-dimensional pupil expansion, out-coupler, eye-box, calibration and local display timing.
- H3/H4 HCI Engines: eye tracking, environmental perception, IMU, voice/audio, gesture, touch and haptics.
- H5 IPP: proposed temporally aware stream-processing, DMA, association, bounded buffering and dispatch architecture.
- H6 Heterogeneous Compute: CPU/GPU/NPU/DSP and intelligence runtime.
- H7 OCSF: logical connectivity, time, QoS, identity, security and recovery fabric over established physical interfaces.
- H8 External Device Fabric: phones, PCs, workstations, peripherals and authorized external devices.

## Architecture invariants

1. Optical stabilization remains local and deterministic; it does not depend on a wireless round trip or neural inference.
2. Neural acquisition and BCI inference are different engineering systems.
3. A non-neural multimodal baseline is tested before attributing value to scalp EEG.
4. OCSF is a logical layer over standard buses and radios, not a proprietary physical bus.
5. IPP is a software/FPGA research hypothesis. Custom silicon is gated on measured workload advantage.
6. Model confidence is not authorization; policy and consequence-sensitive confirmation remain independent.
7. Simulation, rendering, bench measurement, human recording and product qualification are distinct evidence classes.

HAA-0.2 is an architecture and experiment package. It does not claim a fabricated waveguide, neural PCB, integrated eyewear, FPGA implementation, custom silicon, measured product power/thermal envelope or clinical BCI.
