# Calibration dependency graph — software reference v0.21.1

**Status:** executable reference design. It validates record structure and derives invalidation status; it does not calibrate a sensor, authenticate an instrument or grant command authority.

## Purpose

The hardware v0.6 metrology-spine method requires an operational software object that connects immutable calibration records to device/configuration fingerprints and explicit invalidation dependencies. This module supplies that object for AIE, NIRA, OIS/SIE, ODE and connectivity.

## Data model

A calibration record identifies CAL-C0–C5 level, kind, parent records, current-configuration fingerprints, invalidation triggers, creation/validity interval, evidence class, source SHA-256 hashes and units. The graph is a DAG. Cycles and missing parent records are rejected.

Assessment is read-only. For a given current fingerprint map, changed-trigger set and host-monotonic time:
- mismatched fingerprints or triggered changes mark the affected record STALE;
- unavailable current fingerprints mark it UNVERIFIED;
- time bounds yield NOT_YET_VALID or EXPIRED;
- direct invalidity propagates only to descendants on declared parent edges;
- unrelated branches remain valid.

The graph is deterministic and hashed from canonical record serialization. Record data are immutable; a new measurement produces a new record rather than rewriting history.

## Authority boundary

A valid calibration record means only that the declared record is current relative to the supplied fingerprint/time snapshot. It does not establish that the instrument is traceable, measurement uncertainty is correct, the physical system has not changed in an unobserved way, or a model/action is authorized. CAL-C* remains separate from CMD-C*.

## Examples of selective invalidation

- A camera remount or clock reset invalidates the dependent CAL-C2 spatial branch and descendants, not unrelated AIE channel calibration.
- AFE replacement or gain change invalidates its CAL-C1 channel record and dependent NIRA model-calibration records, but not the camera/IMU frame chain.
- A source-reference replacement invalidates records that depend on that CAL-C0 record and all descendants.
- A missing current fingerprint yields UNVERIFIED, never VALID.

## Limitations and next extension

This reference does not evaluate continuous validity domains such as temperature intervals or humidity ranges beyond the supplied expiry/trigger snapshot; v1 requires explicit current-state fingerprints for those domains. It does not calculate covariance propagation; SIE owns geometric covariance composition. It does not provide distributed revocation consensus or a signature trust store.

Next work: add property-based tests for large DAGs; add a calibrated environment-domain predicate; connect the report to SIE transform lookup; persist immutable records and invalidation events in CFR; test that clock, geometry and thermal fault events create new epochs and invalidate only dependent branches.
