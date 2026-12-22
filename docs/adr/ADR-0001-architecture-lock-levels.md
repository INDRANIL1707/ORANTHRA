# ADR-0001: Three-level architectural lock-in

- Status: Proposed for owner approval
- Date: 2026-12-22
- Context: ORANTHRA needs to ship an early architecture white paper and keep inter-agent work consistent without locking unmeasured optics, electronics or product constraints.

## Decision proposal

Use three explicit freeze gates.

### L0 — semantic and evidence contracts (freeze after interface review)

- SI units and named coordinate-frame conventions.
- Event, command and measurement record identity; sequence and reset epochs.
- Timestamp, clock-domain, calibration revision and uncertainty fields.
- Data provenance classes: synthetic, simulated, public/imported, measured-lab, measured-user/pilot, derived.
- Engine-of-record mapping per output variable, task and scenario.
- Model output is an intent hypothesis/plan; execution authority remains in typed deterministic guards and physical interlocks.
- Raw acquisition/measurement is immutable; calibrated/derived views have linked versions and parent hashes.
- Train/validation/test separation by participant/session/device/time and no overlapping leakage groups.

### L1 — interface and performance budgets (freeze only after first use case)

- Sensor modality and channel/sample-rate/ADC configuration.
- Display engine interface, timing, brightness/FOV/eyebox targets and local computation split.
- Link classes, payload rate, worst-case queueing, timestamp uncertainty and recovery behavior.
- Power and thermal allocation plus local safety interlock behavior.
- Required tolerances and calibration evidence for every critical signal path.
- Golden traces and acceptance envelope for one vertical slice.

### L2 — physical/product design (freeze after correlated bench evidence)

- Specific optical topology, source/display technology, waveguide material and coupler process.
- Exact AFE/ADC, FPGA/SoC, radio, memory and power components.
- Mechanical dimensions, packaging, mass, assembly, adhesive and serviceability.
- PCB stack-up, optical prescription, routing, thermal solution and supplier list.
- Manufacturing, reliability and field calibration processes.

## Alternatives rejected

- Freeze all components now: rejected because key requirements and calibration data are absent.
- Keep everything open: rejected because it creates divergent agents and repeated interface churn.
- Treat current commercial demos as the target spec: rejected because they have different use cases and confidential system details.

## Consequences

Agents can work in parallel against L0 contracts while component-specific work remains labelled as a trade study. A change to frozen L0 requires an ADR, migration notes and regression tests. L1/L2 are not considered accepted until the specified test gate passes.

## Acceptance evidence needed

Owner review of the L0 contract set; an identified proof task; one end-to-end trace; measured data with calibration lineage; and an independent red-team report challenging units, time, authority, leakage and hidden system-boundary costs.
