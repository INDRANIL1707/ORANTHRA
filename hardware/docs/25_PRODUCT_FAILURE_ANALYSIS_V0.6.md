# ORANTHRA Product Failure Analysis — v0.6.0

**Status:** preliminary system FMEA; severity/probability/detectability deliberately unscored until intended use, exposure, environment and hazards are approved. Not a safety certification or medical risk file.

| ID | Failure mode | Detection/evidence | Required behavior |
|---|---|---|---|
| F-OPT-01 | Optical source stuck on after OS/model fault | Independent enable state + photodiode + fault injection | Hardware-latched disable, independent of OS/cloud/model |
| F-OPT-02 | Guide/combiner moves after flex/reassembly | Fiducial scan and pupil-map residual | Invalidate CAL-C2 geometry; disable world-registered overlay until revalidated |
| F-OPT-03 | Thermal drift affects alignment/source output | Calibrated temperature + pupil/photometric map | Throttle/fallback or disable by qualified limit |
| F-CAM-01 | Camera blocked, saturated or stale | Quality/age/exposure telemetry | Freeze/attenuate world-locked graphics; preserve safe feedback |
| F-TIME-01 | Clock reset/drift changes sensor fusion | Epoch monitor and reference fixture | New epoch; reject uncalibrated joins and recenter/fallback |
| F-DATA-01 | DMA buffer overwritten during read | Ownership lease, canary/digest, injection | Drop/invalidate payload; keep health/control lane available |
| F-NRL-01 | AFE saturation/contact degradation/motion artifact | Contact/quality/saturation telemetry and injected reference | Abstain from neural action; keep conventional input available |
| F-NRL-02 | Participant/session/device leakage | Group split audit and locked external set | Rerun; prohibit model performance claim |
| F-INT-01 | Valid-shaped but wrong model action | Replay, uncertainty calibration and action audit | No critical action on score alone; confirmation/reversibility as needed |
| F-CMD-01 | Expired command reaches target | Local deadline/revision check | Reject and issue receipt |
| F-CMD-02 | Acknowledgement lost after side effect | Receipt journal and target-state reconciliation | Mark UNKNOWN until reconciled; never blind replay |
| F-LINK-01 | Bulk traffic congests cancellation/control | Mixed-load queue occupancy and p99 delay | Reserved control capacity/separate queues |
| F-LINK-02 | Host/radio lost | Link heartbeat, data age and outage injection | Local safe mode or explicit blank; source disable remains local |
| F-PWR-01 | Brownout yields asymmetric resets | Rail telemetry/reset reason/epoch counter | Safe optical state; invalidate time/calibration as needed |
| F-THERM-01 | Compute/radio heats temple or optics | Calibrated surface/inside temperature map | Throttle/offload/fallback within qualified limits |
| F-PRIV-01 | Eye/neural sensor records unexpectedly | Hardware indicator, capture audit and logs | Default-off where possible, visible state, access and retention limits |
| F-MECH-01 | Hinge/flex fatigue damages interconnect | Flex/drop/vibration/reassembly test | Detect channel faults, safe output state and inspection |

## Release gates

First identify foreseeable hazards and intended use. Test independent shutdown/brownout behavior with OS/model absent. Measure optical output and source disable using qualified instruments before near-eye use. Verify electrical isolation/contact-current constraints for the selected biosignal front end under qualified review. Maintain threat models for signed firmware, debug access, model updates and raw neural/eye data. Preserve failed runs and do not tune against a locked test set. 