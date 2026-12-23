# ORANTHRA Spatial Eyewear — Product-Level Architecture Review v0.6.0

Status: architecture proposal for owner and independent engineering review. All profile numbers are assumptions or derived calculations until measured.

## Architecture thesis

ORANTHRA should be built as a calibrated end-to-end spatial interaction system, not as separate display, neural, connectivity and AI demos. The frame is both an enclosure and a metrology structure: optics, world cameras, IMU, eye cameras, neural contacts, antennas, heat paths and battery centroid depend on shared datums and repeatable assembly.

The recommended first progression is P0 bench reference mule → P1 host-assisted monocular engineering mule → P2 binocular product exploration only after power, thermal, mass, optical and timing budgets close. This minimizes simultaneous unknowns while building reusable data and interfaces.

## Three-stage architecture lock

L0 freezes only the stable contracts after owner approval: units and frames; event/command/measurement IDs; device-local timestamps and reset epochs; clock transforms and uncertainty; calibration lineage; immutable raw data; evidence class; configuration/scene/model hashes; command authorization; local safe state and reconciliation behavior.

L1 freezes numeric interface and performance budgets after one chosen task closes across a correlated virtual-to-bench trace: FOV/eyebox/eye relief, camera and IMU rates, AFE input/noise requirements, lane/rate/queue assumptions, motion-to-photon percentile, mass, runtime, rail loads, hot-zone limits and calibration tolerances.

L2 freezes exact optics/source/couplers/materials, AFE/ADC, SoC/FPGA, PHY/radio, PCB, battery, frame/hinge, adhesives and suppliers only after repeated calibrated results, uncertainty and tolerance stacks, DFM/DFT, reliability and cost review.

## Product partitions

- Optical path: source/display and driver; relay/collimation/pupil formation; input coupler; guide/combiner; extraction/pupil expansion; eye box and pupil pose; calibrated optical reference.
- Sensing: outward cameras, IMU, optional eye camera and optional somatic/neural acquisition. Each sample retains capture clock, epoch, quality flags, calibration ID and parent artifact hash.
- Deterministic control island: capture counters, reset epochs, watchdog, typed command checks, capability/deadline/revision checks, source enable and safety interlock.
- Application compute: pose/scene, renderer, task-specialist and user-interface models; local compute only where measured timing/power/temperature closes. Heavy/exploratory models may start on host/neckband.
- Neural/BCI: transducer/contact, analog front-end, ADC/sample clock, quality and preprocessing, task decoder, interaction policy and action authority remain independently testable.
- Connectivity: four logical planes—payload, command/control, time/event, power/reset/safety. Large buffers use explicit ownership/lease and hash; command and safe-disable traffic must not be starved by video.
- Product frame: controlled datums, mount and hinge tolerances, cable bend/strain, thermal paths, antenna keep-outs and mass moment. Reassembly and temperature can invalidate calibration.

## Quantitative scenario findings

The P1 scenario assumes 6.1 W rails, 4 Wh nominal pack, 0.80 usable-energy fraction, 0.88 DC/DC efficiency and 220 Wh/kg pack specific energy. The simple model yields about 27.7 minutes and about 17.33 Wh for two hours, implying a large mass conflict with the 100 g scenario target. Its provisional latency allocations total 21 ms against a 20 ms budget. P2 assumes 10.35 W rails and 8 Wh; the same model yields about 32.6 minutes and approximately 29.4 Wh for two hours, conflicting with a 120 g target. These calculations ignore pack ageing, cold/peak-current derating, enclosure/BMS and measured workload duty, so they are conflict flags—not hardware predictions.

## First demonstrator

Pick one task with independently measurable success, such as low-risk spatial point/select or guided assembly. Compare conventional input first, then IMU/somatic fusion only where the task hypothesis justifies it. Use bench supply and external compute, inject test signals, capture raw source hashes, calibrate time/geometry, replay deterministic events, verify command receipts and measure actual display photons. Do not depend on invasive recording or a trained user model for the first product proof.

## Explicit non-claims

The current source set is not a fabrication drawing, final BOM, optical prescription, eye-safety case, PCB layout, calibrated neural performance result, physical power/thermal/EMC result or product certification. OpenSCAD product-envelope geometry is schematic and exported mesh had a non-manifold warning. Blender, Isaac Lab, OpenUSD runtime and circuit/RTL/optical solvers were not executed in the local authoring environment. The detailed local release package contains expanded papers, scripts, CAD/scene sources, tests and outputs; this GitHub review companion is not a claim that those local binaries are uploaded.