# HAA-0.2 Architecture Decision Register

| ID | Decision / status | Rationale | Alternatives kept open | Revisit trigger |
|---|---|---|---|---|
| ADR-HW-001 | Adopt modular Nodes A/B/C/D | Separate optical mechanics, bioelectronics and high-heat compute | All-in-frame, tethered compute, integrated headband | Measured user/thermal/interconnect constraints |
| ADR-HW-002 | Adopt local deterministic visual path | Remote round trip cannot be a hard prerequisite for pose stabilization | Fully remote rendering; local reprojection only | Instrumented latency/power |
| ADR-HW-003 | Split neural acquisition from BCI inference | AFE/ADC physics differs from inference and policy | Monolithic neural controller | No current evidence supports merging |
| ADR-HW-004 | Non-neural baseline first; EEG incremental arm | Wearable scalp EEG has montage/SNR/artifact limits | EEG-first control | EEG passes preregistered conditional-value test |
| ADR-HW-005 | OCSF is logical, standard-bus substrate | Avoid custom physical connectivity without need | New proprietary bus | Only if standard interfaces fail measured requirements |
| ADR-HW-006 | IPP software reference first; FPGA after profile | Avoid premature custom processor | Immediate custom ASIC | Bounded workload and measured net win |
| ADR-HW-007 | No laser source in first optical prototype | Avoid retinal hazard and scan-failure modes | Laser scanning/retinal projection | Separate safety case and independent interlock |
| ADR-HW-008 | No single emitter/waveguide winner selected | Multi-objective fabrication question | MicroLED/MicroOLED/LCoS; glass/SiC/polymer; SRG/PVG/VHG/geometric | Bench evidence and supply/manufacturing data |
| ADR-HW-009 | Model confidence is not authorization | Prevent false/expired inference triggering action | Direct decoder-to-action | Not eligible for relaxation |
| ADR-HW-010 | External neural devices have separate adapter/governance | Clinical/invasive devices differ from consumer EEG | Native implant design | Clinical/vendor partnership and review |

Decision states: ADOPTED = architecture choice; PROVISIONAL = test baseline; OPEN = requires evidence; REJECTED = out of current path.
