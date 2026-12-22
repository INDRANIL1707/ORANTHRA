# Calibration validity events and CFR journal integration

**Status:** executable integration reference. Events describe a derived status transition; they do not perform physical calibration or confer command authority.

## Purpose

Calibration validity is not useful to CFR/SIE/OIS if it exists only as a transient boolean. A camera remount, AFE change, clock reset, model update or environmental excursion should create a durable, auditable record of the affected calibration chain and the reason.

The \`CalibrationEventPublisher\` consumes a graph assessment and a CFR-compatible append-only journal. It emits \`calibration.status_changed\` only when a record's status changes. Each event carries record and graph hashes, previous/current status, reason list and assessment time. The publisher reconstructs the latest state from the journal at startup, making retries idempotent across restarts.

## Contract

- A source calibration record remains immutable; new physical evidence creates a new record ID.
- A changed graph may replay older status events for unchanged record IDs only when their record hashes match exactly; the historical graph hash remains part of each event.
- Reusing a record ID for changed calibration content is rejected. Calibration revisions use new record IDs and explicit parent/evidence links.
- The event payload is a transition fact, not a calibration measurement or state attestation.
- A retry after durable append does not duplicate the event because the prior status is replayed.
- A partial publication can be resumed: already appended transitions are skipped; remaining transitions continue.
- Event identity hashes and the outer journal hash chain are both checked during replay.
- Calibration status never grants permission to execute an action.

## Intended end-to-end path

1. A typed physical event or configuration change arrives (for example, camera remount, firmware revision, AFE replacement, clock reset or thermal-domain exit).
2. Current device/configuration fingerprints and event-trigger set are assembled with their provenance.
3. CalibrationGraph assesses all records at a host-monotonic time.
4. CalibrationEventPublisher appends changed statuses to CFR's durable hash-chained journal.
5. SIE refuses transforms whose CAL-C2 record is not VALID; AIE/NIRA/OIS/ODE consumers apply their own calibration-level requirements.
6. A fresh calibration procedure creates a new immutable record with a new ID linked to its parent evidence; old records and status events remain in the journal.

## Limits

This is single-journal process integration, not distributed consensus or multi-process locking. The graph's external fingerprint snapshot must itself be trustworthy. A valid status means only valid relative to that supplied snapshot, not proof of physical truth. Temperature/humidity domains are represented via fingerprints/triggers until continuous calibrated validity-domain predicates are implemented. The software does not create hardware resets, disable optical sources or authorize commands.

## Acceptance tests

- Initial status for each record is journaled once.
- Repeated assessment creates no duplicate transition.
- Camera remount invalidates only the spatial branch.
- AFE replacement invalidates its channel and dependent model-calibration records, not unrelated spatial calibration.
- Publisher restart reconstructs prior statuses and remains idempotent.
- Corrupted event identity hash and transition predecessor are rejected.
- Extending a graph with unchanged immutable records replays prior status without duplicate events.
- Reusing a record ID with changed calibration content is rejected.
- All events remain in the CFR hash chain and are reproducible from record IDs/graph hash/current state snapshot.
