# ORANTHRA OS Layer: Sensorium, System Integration and Command Runtime — v0.22 proposal

**Status:** implementation increment for review. The architecture and reference code are proposed; hardware adapters, cryptographic trust providers, production policy configuration and device-side execution remain unimplemented.

## Purpose and boundary

The ORANTHRA OS layer is the shared user-space runtime that connects sensor/input adapters, timestamp and provenance contracts, spatial/context interpretation, intent proposals, authority policy, device/provider selection, resource placement and audit. It is not a bootable OS, microkernel, hypervisor or driver suite. Platform-specific drivers and OS integrations remain below this layer. Higher-level intelligence remains replaceable and cannot grant itself authority.

This layer extends the existing AIE, GIE/CIE, OIS/SIE, IIPE/NIRA, Interaction Compiler, CFR, KSOI and federation contracts. It does not fold RDC/ARC theory into a product OS; the RDC/INT research stream remains separate and connects through versioned interface contracts only.

## System model

The runtime keeps ORANTHRA's six-part reciprocal state explicit:

- **B — Body/human evidence:** voice, gaze, gesture, touch, posture, physiology and optional neural signals.
- **W — World/environment:** spatial frames, objects, device presence, room/environment signals and uncertainty.
- **T — Task/objective:** current task, references, constraints, deadline and completion evidence.
- **M — Machine/provider:** phones, eyewear, workstation, peripherals, home devices, capabilities, heartbeat, trust and resource availability.
- **U — Uncertainty/evidence:** event times and clock uncertainty, calibration epochs, provenance, confidence, source independence and evidence freshness.
- **P — Policy/permission/authority:** principal, capabilities, target scope, local-only requirement, risk ceiling, confirmation and revocation state.

Four planes cooperate but stay separate: (1) transduction and actuation; (2) evidence and predictive interpretation; (3) interaction compilation, authority and execution; (4) federated environment and compute. Bulk sensor payloads do not share the command/control lane. Time/event metadata is preserved end-to-end. Power, reset, safety and emergency-stop remain separate from application-level commands.

## Layer map

| Layer | Responsibility | ORANTHRA integration points | Boundary |
| --- | --- | --- | --- |
| L0 — Platform and transducers | OS/device drivers, sensor acquisition, hardware trigger, camera/IMU/mic/eye tracker, display and actuator APIs | Hardware/HAA-0.2; platform-specific driver bridges | No intelligence or policy in the driver path |
| L1 — Sensorium adapters | Convert voice, gaze, gesture, touch, keyboard/pointer, physiological/neural and system telemetry into typed events | AIE, OIS, GIE/CIE, SIE, NIRA acquisition, application/device adapters | Adapter calibrates its clock; preserves source identity and raw-artifact provenance; no command authority |
| L2 — Event-time and provenance fabric | Bounded queue, dedupe, per-source sequence, freshness/expiry, clock uncertainty, privacy classification and correlation | `os_layer.EventIngress`; CFR journal for audit integration | Reject malformed, stale, conflicting and oversize events; never silently drop under overload |
| L3 — World/task/context state | Maintain world frames, spatial target associations, task continuity and source confidence | SIE/OIS, RHWCC state B/W/T/M/U/P, CFR task capsules | State has an epoch, evidence references and expiry; inferred state is not ground truth |
| L4 — Multimodal interpretation | Propose hypotheses from audio, visual, gesture, spatial, conventional and optional neural streams | AIE, IIPE/NIRA, future model adapters | Must support abstention, conflict, stale evidence and model-version provenance |
| L5 — Interaction compiler | Convert a user's expressed objective and context into candidate operations/output modes | P03 least-disruptive interaction compiler; display/audio/haptic alternatives | An intent proposal is not an executable command |
| L6 — Authority and confirmation | Evaluate principal, capability, device scope, command risk, locality, expiry and explicit confirmation | CFR + policy adapter; CMD-C0..CMD-C3 remains separate from CAL-C0..CAL-C5 | Deny by default; sensitive, physical or irreversible effects require request-bound human confirmation under default policy |
| L7 — Device/provider broker and execution permits | Discover verified providers, choose local/remote execution target, check schema/capability/heartbeat, mint a bounded permit | federation contracts, provider adapters, KSOI for placement/scheduling | Runtime proposes/routs; device adapter rechecks permit and provider identity at effect time |
| L8 — Audit, recovery and learning | Append decision evidence, correlate request/receipt/device acknowledgment, reconcile retries and update policy/model after review | DurableJournal, DurableOutbox, CFR, calibration graph and evidence importers | At-least-once external effects; idempotency and reconciliation are required; hashes are integrity checks, not truth |

## End-to-end event and command path

1. A device adapter reads raw input and labels its device/source clock domain, calibration epoch, sensor settings and privacy class.
2. The adapter converts event time into the runtime's host-monotonic domain and carries timestamp uncertainty. If the mapping is missing, expired or outside the allowed error, the event is rejected at the adapter boundary rather than silently assigned a current time.
3. The event enters the bounded Sensorium ingress. It is accepted only if schema/domain, payload budget, expiry, freshness, deduplication and per-source sequence checks pass. Backpressure is an explicit result; producers must pause, sample, or use a declared modality-specific degradation policy.
4. Spatial and task/context services associate accepted observations with world frames and task epochs. Fusion records source IDs, calibration epochs, event-time span, confidence and uncertainty; conflicting observations remain conflicts.
5. IIPE/NIRA and other model adapters emit *hypotheses* with evidence references, expiry and model/version provenance. They do not issue commands or alter grants.
6. The Interaction Compiler produces one or more candidate actions with risk, side effects, target scope, locality and expected benefit. The least disruptive adequate action is preferred, and the user-facing channel can ask for clarification when confidence or evidence support is insufficient.
7. The authority gate checks a current capability grant, principal binding, target scope, provider trust validity, capability/schema support, resource/local-only constraints, request expiry and risk ceiling. If required, it demands an explicit user-confirmation receipt bound to that exact request. A model-produced sentence such as “confirmed” is not a confirmation receipt.
8. The broker mints only a short-lived execution permit and journals the decision. A platform adapter rechecks expiry, identity, capability and idempotency immediately before an external effect. The receiver returns an acknowledgment; a separate observer/evidence path verifies whether the intended state change actually occurred.
9. Durable outbox retry and reconciliation handle interrupted delivery. Delivery is at-least-once unless a receiver provides stronger semantics; ORANTHRA must never claim exactly-once side effects from a local journal alone.

## Event contract

`schemas/os_input_event_v1.schema.json` is the first language-neutral envelope. Required fields carry unique event identity, source, source sequence, channel, event type, monotonic event time, time uncertainty, provenance, payload, confidence and privacy. Optional fields carry expiry, calibration epoch and correlation ID. Spatial coordinates must also include explicit frame and calibration references in the payload contract. Raw biometrics, neural samples and other sensitive content should not be copied into logs by default; audit records should reference protected artifacts instead.

Event time is not wall time. Clock calibration is performed by an adapter and exposed with its validity interval; the OS layer must not “repair” uncertainty by overwriting timestamps with receive time. Gaps in a source sequence can be reported by a device-specific monitor; this reference ingress only requires strictly advancing sequence values.

## Routing and locality

Providers expose capabilities and schema versions, plus heartbeat and locality. A host-supplied trust verifier provides an identity fingerprint, attestation reference and expiry. This reference layer does not implement TLS, certificate issuance, hardware attestation, revocation distribution or signed permit verification; without a trust verifier, provider registration fails closed. `local_only` filters out remote providers and cannot fall back to cloud. Normal mode may prefer local execution, but still requires a provider with current trust and a matching capability/schema contract.

## Command authority model

Commands are typed requests containing principal, target, operation, capability, evidence references, creation/expiry, idempotency key, risk and origin. Grants constrain principal, capabilities, target scope, time window, risk ceiling and local-only behavior. High-risk and irreversible operations require explicit confirmation; deployments may require confirmation for more actions. Confirmation channels are direct user interaction channels and receipts must be bound to a single request, principal, verifier and validity window. The reference implementation issues permits only; it does not perform OS or device side effects.

The in-process Python objects are not themselves a hardware security boundary. Production execution must use authenticated IPC, signed or otherwise protected permit transfer, revocation and receiver-side verification. A compromised host process could bypass in-process checks; OS sandboxing and privilege separation are follow-up work.

## Overload and failure policy

- Queue full: return `backpressure`; never silently overwrite a higher-value event.
- Duplicate event ID with identical content: return `duplicate`; same ID with different content: `event_id_conflict`.
- Stale, expired or future-dated event: reject and surface telemetry.
- Missing/expired calibration or excessive clock uncertainty: reject at the adapter/consumer contract.
- Conflicting gaze/voice/gesture hypotheses: preserve conflict and ask for clarification or abstain; never choose an arbitrary winner.
- Trust verifier unavailable, untrusted provider or missing capability: deny route/command.
- Local-only request without a valid local provider: fail closed; no implicit remote fallback.
- Confirmation missing or invalid: request confirmation or deny, never infer consent from context alone for a high-impact operation.
- Journal/outbox unavailable: authority operations should fail closed for side effects that require audited decisions.
- External timeout after send: reconcile by idempotency key and provider receipt before retrying an operation with side effects.

## Implementation delivered in this increment

- `src/oranthra/os_layer.py`: canonical event envelope, bounded ingress, provider registry with injected trust verifier, capability-scoped command authority and top-level runtime composition.
- `schemas/os_input_event_v1.schema.json`: versioned JSON Schema for the event envelope.
- `schemas/os_command_request_v1.schema.json`: versioned JSON Schema for command proposals separate from authority.
- `tests/test_os_layer.py`: reference tests for malformed payloads, duplicate/event-ID conflict, sequence order, stale/expired/future/oversize/backpressure, provider trust and locality, capability/risk checks, explicit confirmation, idempotency and composition.
- `examples/os_layer_minimal.py`: a local-only synthetic walkthrough using the existing durable journal interface.

The CPU-only tests validate software contracts. They do not establish hardware time accuracy, cryptographic trust, driver behavior, privacy compliance, hard-real-time guarantees or end-to-end command safety.

## Next implementation increments

1. Bind the event fabric to existing `interaction.py`, `sensing.py`, AIE and SIE/OIS adapters with adapter-specific clock calibration and freshness/uncertainty budgets.
2. Implement versioned intent and interaction-compiler schemas with evidence-span validation, conflict/abstention policy and a modality-neutral user confirmation UI contract.
3. Add device-provider protocol adapters for desktop/mobile/wearable/peripheral targets, authenticated IPC, trust rotation/revocation and receiver-side permit verification.
4. Connect the authority decision audit to `DurableJournal` and transactional command hand-off to `DurableOutbox`, including crash/replay and provider-side idempotency tests.
5. Integrate resource admission with KSOI using measured workload profiles, queueing/age-of-information budgets and explicit degradation plans.
6. Verify clean-clone tests and the hosted Actions runner issue independently. GitHub Actions is currently known to have runner-startup failures before test execution; no CI pass is implied by these source changes.
7. Validate end-to-end on a controlled P0 bench: event-to-decision trace, trigger/host clock uncertainty, sensor dropout, overload, locality enforcement, request confirmation and independently observed effect receipt.

## Relevant existing architecture

- `docs/38_GIE_CIE_ADAPTER_CONTRACTS.md` — clock-normalized gesture and conventional input.
- `docs/39_SIE_OIS_SPATIAL_FOUNDATION.md` — spatial/gaze transforms and uncertainty.
- `docs/48_FEDERATED_OS_CONNECTIVITY_AND_RUNTIME_v0.20.md` — connected device OS/runtime direction.
- `docs/55_RHWCC_RDC_ORGANISATION_BRIDGE_v0.21.md` — explicit research/product integration bridge without collapsing separate workstreams.
- `docs/56_CALIBRATION_AND_AUTHORITY_EVIDENCE_ARCHITECTURE_v0.21.md` — calibration evidence and distinct command authority namespaces.
- NIST SP 800-207 Zero Trust Architecture: https://csrc.nist.gov/pubs/sp/800/207/final
- The Update Framework (TUF): https://theupdateframework.io/
