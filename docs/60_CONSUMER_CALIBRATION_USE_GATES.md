# Consumer-specific calibration-use gates

**Status:** executable reference decision gate; not a sensor calibration, physical-state attestation or command authorization.

## Why this layer exists

A valid calibration record can still be insufficient for a particular consumer. A world-registered SIE overlay may require a traceable reference (CAL-C0), physical camera/optical channel transfer (CAL-C1) and time/geometry registration (CAL-C2). A gaze or neural probability output may additionally require CAL-C3 uncertainty calibration. A task-specific C4 adaptation may be optional and must not be silently implied.

The same graph can therefore be valid globally while one consumer rejects a proposed use because a required calibration level is missing from the target record's ancestry or because an ancestor carries only synthetic evidence.

## Contract

- Every consumer declares a consumer ID, target calibration record, required CAL levels and allowed evidence classes.
- The target record and every ancestor in its explicit DAG lineage must be VALID in the supplied assessment.
- Every required level must appear in that lineage.
- Every lineage record must have an evidence class admitted by the consumer.
- The result is ACCEPTED/REJECTED with reasons and the exact lineage IDs; \`authorizes_execution\` is always false.
- CAL-C0–C5 levels are not automatically a strict universal sequence; each subsystem defines its own required set and dependency graph.

## Examples

- SIE world overlay: require C0+C1+C2, with measured bench or independent replication evidence.
- IIPE/NIRA probability output: typically require physical channel transfer and C3 model calibration; C2 is included when cross-modal geometry/time alignment is part of the model contract.
- AIE feature extraction can use C0+C1 without requiring a task-specific C4 adaptation.
- A measured-user adaptation may require C4 and valid parent records, while retaining the exact task/user/version scope.

These are example policy templates, not yet accepted production policies. The owners of AIE, NIRA, OIS/SIE and ODE must approve their consumer requirements before enforcing them.

## Limitations

The gate checks explicit graph lineage and evidence labels only. It does not independently verify measurement authenticity, uncertainty distributions, continuous environmental validity domains or device fingerprints. Those facts must be supplied by trusted measurement/attestation sources. No permission to execute a command is created.
