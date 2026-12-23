# ORANTHRA Product Co-Design v0.6.2 — Research Increment

**Status:** proposal and work-package increment; not a validated hardware release.

## Added

- Cross-domain real-time workload model covering optical/display, camera/IMU, optional eye/neural acquisition, compute, rendering, connectivity, memory/DMA, power and thermal domains.
- Freshness and clock-coherence rules using source timestamps, uncertainty, reset epochs and Age of Information.
- Resource-specific admission model with explicit blocking/interference/headroom terms and strict limits on transferring uniprocessor schedulability results to heterogeneous systems.
- Thermal-corner execution envelope, bounded-queue policies, critical-service isolation and three declared operating modes.
- Typed JSON Schema for workload declarations and a P0 overload/fault experiment plan.
- Work packages WP-0617–WP-0622.

## Evidence status

This increment is literature-grounded design work. No scheduler implementation, formal schedulability proof, physical P0 experiment, benchmark or safety certification is claimed. Numerical constraints remain TBD pending owner-selected task, actual endpoint/SoC, calibrated instruments and measured operating corners.

## Validation handling

GitHub Actions checks are deferred while the private-account included compute allowance is exhausted. This commit is a research/documentation push, not a claim that CI passed. Re-run repository checks after allowance reset before treating the branch as validated.
