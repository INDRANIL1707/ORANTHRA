# ORANTHRA Hardware R&D status — v0.5.0

## Current state

Release assembled as an additive architecture/verification increment. The repository remains a research design package; local scripted experiments and schemas are verified in this environment. The actual GitHub repository `INDRANIL1707/ORANTHRA` began with only the initial `README.md` and `LICENSE`; v0.5 is staged on a dedicated branch and must be merged only after review.

## Architecture now considered stable enough to freeze (proposed L0)

1. Engine-neutral, versioned scene/event/measurement contracts with units, coordinate frame, clock domain, timestamp uncertainty, scene/calibration revision and evidence provenance.
2. Separate raw payloads from commands and status; large data is referenced by immutable IDs/content hashes rather than embedded in command messages.
3. Separate neural acquisition, signal-quality estimation, BCI task inference and OS/interaction policy.
4. Four interconnect planes: payload, command/control, time/event, and power/reset/safety.
5. Independent deterministic safety authority below model outputs; no model confidence can bypass local validation or physical interlocks.
6. Distinct dataset tiers, immutable manifests, group-aware train/validation/test splits, explicit synthetic/real origin and calibration lineage.
7. Shared calibration taxonomy: CAL-C0 reference instrument; CAL-C1 physical channel; CAL-C2 time/geometry registration; CAL-C3 model uncertainty; CAL-C4 user/task adaptation; CAL-C5 environmental invalidation/revalidation. Command authority uses the separate CMD-C0–CMD-C3 namespace.

## Still open / not architecture-locked

- First actual product/user task and quantitative requirements.
- Optical mode, display source, wavelength/colour, FOV, eye-box, eye relief, brightness, transmission, mass and power envelope.
- First neural modality: EEG, sEMG, or multimodal somatic sensing. Invasive BCI is not the default product architecture.
- AFE/ADC choices and electrode/skin interface.
- Wired and wireless topology, exact host/SoC/FPGA, battery, thermal solution, package and suppliers.
- Licensed optical simulation versus an open-source ray/diffraction stack.
- Initial target hardware and metrology instruments.

## Industry/toolchain reconciliation

Current references used in v0.5 include official MIPI, PCI-SIG, USB-IF, IEEE, NVIDIA Isaac Lab, Blender, OpenUSD, TI, OpenBCI, Intan and regulatory/standards sources. See `docs/references/industry_landscape_2026-12-22.md`. As-of dates matter; protocol maximums are not achieved application throughput and company-reported clinical results are not independently replicated evidence.

## Testing snapshot

The validation report records every command and the current environment. Final package test snapshot: 52 Python tests passed, and the v0.5 synthetic architecture experiment passed all checks. Results remain split into contract tests, analytic estimates, synthetic experiments, simulation, and not-run physical/third-party-tool checks. A passing synthetic test cannot be promoted into a device claim.

## Next hard gate

Owner chooses (a) one proof workload, (b) initial modality/sensor, (c) target form factor/use context, (d) latency/power/mass/optical envelope, and (e) whether the first hardware demonstrator is a bench rig, wearable/consumer-prosumer prototype, or robotic/spatial-HCI reference station. Then freeze L1 interface budgets and run a correlated calibration loop.

## Release / publication gate

Whitepaper status: suitable for review as a clearly labelled architecture proposal, not a validated product or patentability claim. Before public posting, complete independent technical red-team, verify all current references/permissions and license terms, inspect source and rendered output, and review what should remain private. The GitHub branch is reviewable; it is not a merged release unless the PR status confirms merge.
