# Consumer-specific calibration-use gates

**Status:** executable reference decision gate; not a sensor calibration, physical-state attestation or command authorization.

## Why this layer exists

A valid calibration record can still be insufficient for a particular consumer. A world-registered SIE overlay may require a traceable reference (CAL-C0), physical camera/optical channel transfer (CAL-C1) and time/geometry registration (CAL-C2). A gaze or neural probability output may additionally require CAL-C3 uncertainty calibration. A task-specific C4 adaptation may be optional and must not be silently implied.

A single global evidence allowlist is too coarse: it could accidentally let a user-pilot result stand in for instrument traceability. The use requirement therefore defines **allowed evidence classes by calibration level**.

## Contract

- Every consumer declares a consumer ID, target calibration record, required CAL levels and an evidence-class allowlist for each relevant level.
- The target record and every ancestor in its explicit DAG lineage must be VALID in the supplied assessment.
- Every required level must appear in that lineage.
- Each lineage record must carry an evidence class allowed for its own CAL level. For example, a SIE overlay policy may require measured bench/independent-replication evidence for C0–C2, while a model-calibration policy may require held-out measured-pilot evidence at C3.
- The result is ACCEPTED/REJECTED with reasons and the exact lineage IDs; \`authorizes_execution\` is always false.
- CAL-C0–C5 levels are not automatically a strict universal sequence; each subsystem defines its own required set, dependency graph and evidence policy.

## Example policy templates (not yet owner-approved)

- SIE world overlay: require C0+C1+C2, with measured bench or independent replication at each level.
- IIPE/NIRA probability output: require C0+C1+C3; add C2 when cross-modal geometry/time alignment is in the model contract. C0/C1 evidence is reference/bench quality; C3 requires held-out model calibration evidence with the target population/task declared.
- AIE feature extraction: C0+C1; add C2 for cross-device synchronized use; C4 only for consented speaker/task adaptation.
- GIE/SIN somatic gesture: C0+C1+C2; C3 for calibrated gesture probability/null rejection; C4 for bounded user adaptation.
- ODE display calibration: C0+C1+C2 for radiometric/optical transfer and eye/display registration; C3 for any perceptual quality predictor; C4 for bounded user IPD/eye-relief personalization.
- Connectivity/KSOI: C0 reference timing, C1 physical link measurement, C2 multi-device clock mapping, C3 resource/latency estimator calibration and C5 environmental/thermal revalidation where required.

These are policy seeds, not default production requirements. Owners must specify measurands, required levels, allowed evidence per level, validity domains, consumers and invalidation triggers before enforcing them.

## Limitations

The gate checks explicit graph lineage and evidence labels only. It does not independently verify measurement authenticity, uncertainty distributions, continuous environmental validity domains or device fingerprints. Those facts must be supplied by trusted measurement/attestation sources. No permission to execute a command is created.
