# TOOLCHAIN-01 — ORANTHRA Hardware Research and Build Toolchain

## 1. Toolchain principle

Use the smallest tool that models the governing mechanism, then correlate against a higher-fidelity model or measurement. Commercial tools are options, not assumed licenses. Record versions, solver settings, PDKs, licenses, instrument calibration, data hash and result class.

## 2. Optical and photonics

- Ray prescription and non-sequential tracing: Zemax OpticStudio or CODE V; reduced analytic/Python model for screening.
- Illumination/stray light: LightTools or validated non-sequential ray trace.
- Grating EM: RCWA, Ansys Lumerical, RSoft or COMSOL Wave Optics; FDTD/MEEP where finite structures and vector effects justify it.
- Waveguide modes: Lumerical MODE, COMSOL or validated eigenmode tools.
- Scalar diffraction/CGH: Python Fourier optics, Diffractsim or MATLAB; not a substitute for vector EM where polarization/subwavelength response dominates.
- Optimization: SciPy/JAX/Optuna with Pareto/sensitivity analysis.
- Physical metrology: calibrated imaging photometer, spectrometer, power meter, goniometer and eye-box positioning rig.

Sequence: analytical screening → ray geometry → RCWA → FDTD/FEM where needed → tolerance → coupon → calibrated bench.

## 3. Neural/BCI and bioelectronics

- AFE simulation: LTspice/ngspice; analog/PCB: KiCad or Altium.
- Acquisition: BrainFlow where exact board supported; LSL/XDF for multi-device time series; use a signal generator and electrode simulator before human recordings.
- EEG analysis: MNE-Python; standardized benchmark: MOABB; deep models: Braindecode/PyTorch.
- sEMG research: NinaPro, emg2pose, task-specific acquisition; check data consent/license separately.
- Measure input noise PSD/RMS, gain, CMRR, input impedance, offset range, common-mode, channel skew, saturation/recovery, contact, sample loss and EMI under display/radio operation.

## 4. Embedded/connectivity

C/C++/Rust; Zephyr/FreeRTOS for sensor modules; Linux kernel/device tree/IIO/V4L2/ALSA for host; SPI/I3C/CSI/DSI/SoundWire/USB analyzers; oscilloscopes and logic analyzers; Wireshark/iperf3/timestamp probes; spectrum analyzer/VNA/OTA chamber for RF. Verify actual SoC/sensor support before selecting MIPI lane count/rates.

## 5. IPP, digital design and FPGA/ASIC

Reference model in Python/C++/Rust; profile with perf/vendor profiler and selected gem5 studies; SystemVerilog RTL; Verilator or Icarus simulation; cocotb testbench; Yosys/SymbiYosys formal checks; Vivado/Quartus or Yosys/nextpnr where supported. OpenROAD/OpenLane only with supported PDK and license conditions. Synthesis is not timing closure; FPGA power is not ASIC PPA.

## 6. Mechanical, thermal and virtual visualization

OpenSCAD for parametric envelope; FreeCAD/Onshape/SolidWorks for detailed assemblies and tolerances; Blender for realistic materials/exploded diagrams; Unreal Engine for future interactive system-state visualization and HIL; Ansys Mechanical/Icepak or COMSOL for thermomechanical work; OpenFOAM only where convection/flow is relevant. Current HAA visuals are conceptual, not industrial design, fit or optical CAD.

## 7. Experiment and CI

Git branch/PR per work package; one owner per shared file; pinned Python environments; YAML/JSON configs; CSV/JSON outputs; SHA256 for datasets/source/results; unit/property/schema tests; HIL only when real hardware exists. Experiment manifest includes tool/version, config hash, board/instrument/calibration, environment, raw-data ref, analysis hash and evidence class.

Never commit raw participant biosignals, credentials or private keys to the repository. Verify simulator/data/software licenses before commercial use.
