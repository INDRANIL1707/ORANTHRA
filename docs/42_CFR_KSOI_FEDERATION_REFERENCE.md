# CFR/KSOI/Federation reliability reference — v0.17.0

## Scope
This increment provides a compact reference for local crash-recoverable journaling, idempotent provider outbox operations, resource-aware fair task scheduling, federation provider admission and versioned state-transfer integrity. It is not a distributed consensus system, production OS scheduler, authenticated network protocol, or guarantee of exactly-once external effects.

## CFR journal and outbox
The JSONL journal uses canonical JSON, monotonic record sequence, previous-record hash and SHA-256 record hash. Each append is flushed and fsynced before becoming visible in memory. Startup may discard only an incomplete final line; malformed complete records or any hash-chain mismatch are fatal. The journal is single-writer within the process; concurrent multi-process writers need an external lock.

Outbox state is replayed from journal events. Idempotency key reuse returns the same item only when provider, operation and payload match; conflicting reuse is rejected. Claims have leases, attempts and expiry; only the current lease owner can resolve a live lease. Retry scheduling and dead-letter state are explicit. External delivery is **at-least-once**, not exactly-once: if a provider succeeds before the caller records success, a retry can happen. Providers must honor idempotency keys or expose a reconciliation API.

## KSOI scheduling
The CPU reference bounds queue length and reservations, checks worker features, CPU budget, memory and concurrency, ages queued tasks, prioritizes near deadlines, and applies a tenant-service penalty to limit starvation. CPU reservation units are application-provided estimates. No OS preemption, GPU telemetry, deadline guarantee or end-to-end latency claim is made.

## Federation admission and state transfer
A provider is admitted only if the host reports its identity as verified, ABI major/minor policy matches, protocol/features/capabilities are supported, and provider allowlist/payload limits pass. A transfer manifest pins source/target IDs, ABI versions, schema version, content type, payload size, SHA-256, idempotency key, and validity interval. The receiver verifies actual bytes against digest/size before accepting. The transfer ledger enforces prepare -> send -> acknowledge and idempotent retransmission transitions.

The `identity_verified` boolean is an input from the host trust adapter; this reference does not perform TLS, signature verification, attestation or key management. The in-memory transfer ledger must be recorded in the CFR journal for durable recovery.

## Validation
`tests/test_runtime.py`, `tests/test_scheduling.py` and `tests/test_federation.py` exercise replay, corruption, partial-tail recovery, idempotency, lease expiry, retry, resource limits, fairness, ABI/protocol/capability admission, payload integrity and transfer-state transitions. A synthetic notebook demonstrates the happy path and failure statuses.

## Next work
Add provider-side idempotency/reconciliation tests with a mock service; crash injection after every journal/outbox transition; process-level file locking; signed provider descriptors; persisted transfer-ledger events; trace-driven scheduler evaluations for starvation/fairness/p99 waiting; and platform adapter integration.


## Consistency refinements
Lease validity is half-open: a lease is expired when `now_ns >= lease_until_ns`, so stale workers cannot resolve at the exact reclaim boundary. Transfer manifest fingerprints use canonical JSON with sorted capability lists and the transfer ledger serializes its in-process state transitions with a re-entrant lock. Durable multi-process transfer state still needs to be emitted as CFR journal events; the ledger itself remains in-memory in this reference.
