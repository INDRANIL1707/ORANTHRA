# ADR-0003: Calibration and dataset evidence separation

- Status: Proposed for owner approval
- Date: 2026-12-22

## Decision proposal

Use one shared calibration taxonomy across optical, neural, interconnect and simulation work. Prefix calibration levels as `CAL-Cx`; the independent command-authority levels in `hardware/docs/18_MODEL_TO_COMMAND_TO_HARDWARE_INTEGRATION_CONTRACT.md` are `CMD-Cx` and must never be conflated.

1. **CAL-C0 — reference instrument and traceability:** certificate/procedure, reference chain, environment and uncertainty.
2. **CAL-C1 — hardware channel/transfer:** gain, offset, frequency response, noise, cross-talk and optical/electrical transfer for a pinned configuration.
3. **CAL-C2 — cross-system time and geometry:** clock transforms/epochs, sensor registration, camera/display/eye-box alignment and transform uncertainty.
4. **CAL-C3 — model probability/uncertainty calibration:** held-out agreement between confidence/uncertainty and observed outcomes.
5. **CAL-C4 — user/task adaptation:** explicitly bounded decoder/policy personalization, separate from physical channel calibration.
6. **CAL-C5 — environmental invalidation/revalidation:** rules deciding which lower level expires after reassembly, re-donning, temperature, firmware, clock reset, ageing or configuration change.

These levels are an assurance hierarchy, not a scalar maturity score. A higher-numbered level does not repair missing traceability at a lower level. Every calibration record identifies both its level and its concrete `calibration_kind`.

Raw data is immutable; calibrated/filtered/registered views are derived artifacts with source hashes and transformation version. Bundles include parents, method, software/configuration hash, instrument IDs, uncertainty/covariance, conditions, validity domain, expiry, invalidation and supersession state.

## Dataset rules

- Synthetic data must never be labelled measured.
- Split by the leakage unit relevant to the claim: participant, session/day, device/serial, donning, environment, task episode, or continuous time block.
- Windows from one recording cannot be randomly distributed across training and test for a cross-session claim.
- External test sets remain locked until model/threshold selection is complete.
- Store hardware, firmware, ADC mode, electrode geometry/contact impedance, timing calibration, preprocessing hash, label source and consent/license provenance.
- Report abstention, failure and low-signal cases, not only successful windows.

## Consequences

A dataset without acquisition/calibration lineage cannot support a hardware-calibrated performance claim. A model score without a locked leakage-safe split and selective-prediction policy is preliminary only.
