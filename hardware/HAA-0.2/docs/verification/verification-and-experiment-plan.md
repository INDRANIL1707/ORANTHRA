# Verification and Experiment Plan — HAA-0.2

Document ORA-VV-001 · Revision 0.2 · Status: experiment plan; no experiments asserted complete.

## 1. Evidence classes

- SIMULATED: numerical/software model, no physical system.
- BENCH-MEASURED: instrumented component under documented conditions.
- HUMAN-RECORDED: participant data under approved/consented procedure.
- INTEGRATED-PROTOTYPE: multi-subsystem prototype with traceable build.
- QUALIFIED: product-level test under identified applicable standard/regulatory plan.

SVG/HTML/Blender/SCAD output is a visualization, not an optical prescription, PCB validation, thermal model or hardware test.

## 2. Work packages and gates

**WP0 — requirements/configuration:** interface owner, exact component datasheet/standard revision, coordinate and clock definitions, tool versions, model/CAD/PCB hashes, risk analysis and fixture validation. Gate: input requirements and measurement uncertainty documented before procurement/layout freeze.

**WP1 — optical bench:** characterize source radiance/spectrum/polarization/power; align collimator and measure beam/NA; test waveguide coupon; measure in-coupled/guided/output power; map 2D eye-box by angle and wavelength; measure MTF/distortion/chromaticity/transmission/ghosts; thermal cycle and remeasure; correlate RCWA/ray model. Gate: one candidate meets preregistered task-derived FOV/eye-box/uniformity/throughput or architecture/requirements are revised transparently.

**WP2 — neural acquisition bench:** shorted-input and precision-source-impedance tests; input-referred noise PSD/RMS; gain/CMRR/channel skew; offset/saturation/recovery; contact/lead-off; synthetic EEG/EOG/EMG and artifact injection; camera/display/radio EMI coexistence; sample-gap/clock reset tests. Gate: reproducible measured acquisition chain with all conditions stated before human recording.

**WP3 — BCI:** baseline non-neural multimodal arm versus baseline+EEG; held-out session/subject; artifact controls; matched model capacity/tuning; null periods; calibration and drift; report task success, false activation/hour, ECE/Brier/log score and confidence intervals. Gate: EEG retained only if preregistered incremental value survives controls; negative result preserved.

**WP4 — OCSF:** physical link integrity, capture-time, clock offset/drift/uncertainty, queue isolation, saturation, packet loss, body blockage, power/thermal, reconnection, authentication and replay fault injection. Gate: no silent biosignal loss, no stale command replay, C0/C1/C2 protected under C4 saturation.

**WP5 — IPP:** software reference correctness, descriptor/property tests, time-window correctness, ring overflow, queue isolation and p50/p95/p99; then FPGA on one profiled kernel; compare same workload with tuned CPU/DSP. Gate: repeatable energy/latency/resource benefit including integration cost.

**WP6 — integration mule:** local visual fallback, multimodal timestamp alignment, action expiry, thermal/power, optical alignment, fault injection and end-to-end interaction trace. Gate: evidence-backed interface compliance and safety review, not cosmetic completion.

## 3. Minimum measurement report

Every run records: requirement and hypothesis ID; instrument make/model/calibration; board/device ID and revision; source commit; tool/version/license; environment/temperature; configuration hash; dataset/protocol/splits; raw-data location and SHA256; analysis script hash; exclusions; uncertainty; p50/p95/p99; failure signatures; evidence class; reviewer and date.

## 4. Refutation policy

Define baseline, metric, minimum effect, split, uncertainty method and refutation condition before collection. Do not tune thresholds after looking at held-out data. Preserve failed/null runs. A simulation cannot be promoted to bench evidence; a bench result cannot become human/clinical evidence. Requirements that fail are revised with a decision record, not silently softened.
