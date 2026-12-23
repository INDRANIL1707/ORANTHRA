# Legacy OS Semantic Continuity Register — NEXUS lineage → ORANTHRA v0.1

**Status:** Source-grounded compatibility register; review-only  
**Historical source checked:** [NEXUS OS README at commit \`24f245aa56cec6fbaf17709f3a98fa45fa8d5bb9\`](https://github.com/INDRANIL1707/NEXUS/blob/24f245aa56cec6fbaf17709f3a98fa45fa8d5bb9/nexus-os/NEXUS_OS_README.md)  
**Source file blob:** \`6560b7987a84166fc876ec369a8c2ed8bf32f7bb\`  
**Current program name:** ORANTHRA. NEXUS is historical project lineage, not a separate active programme.

## 1. Purpose

This register prevents the current OS-layer implementation from silently replacing earlier, explicitly defined semantics with newer naming or narrower examples. It records what the retrievable legacy GitHub specification says, how the current ORANTHRA review branch relates to it, and what must be preserved or extended next.

The source reviewed is the public \`nexus-os/NEXUS_OS_README.md\` on the NEXUS repository's current main tree. It is a 51,032-character architecture document, with sections covering intent/action IR, a human signal bus, context and memory graphs, compute fabric, OS/application compatibility, MCP/provider integration, safety/trust, experimental evidence and architectural invariants. Other legacy archive files may refine these details when supplied; this register does not claim that one README exhausts the archive set.

## 2. Legacy system intent

The legacy specification describes a semantic operating layer above existing host operating systems first, with a possible future device OS later. Its goal is not to replace Android, Linux, Windows or macOS on day one. Its central closed loop is:

\[
\text{Observe}\rightarrow\text{World/Context}\rightarrow\text{Intent}
\rightarrow\text{Capability}\rightarrow\text{Compute}\rightarrow
\text{Action}\rightarrow\text{Outcome}\rightarrow\text{Memory}
\]

The application should not need to know whether input originated from EEG, EMG, gaze, voice, gesture, keyboard, pointer or another modality. Capability semantics should remain provider-independent; user state should remain terminal-independent; compute placement should depend on workload requirements; hard safety constraints may veto learned behavior; personal memory remains user-controlled; and major engineering claims need a measurable metric.

These principles are architecture invariants to carry forward—not proof that the full loop has already been implemented.

## 3. Intent IR compatibility

The retrieved legacy source defines the first \`IntentIR\` form with eight explicit fields:

\`\`\`python
@dataclass
class IntentIR:
    verb: str
    targets: list[str]
    parameters: dict
    context_refs: list[str]
    confidence: float
    urgency: float
    reversibility: str
    evidence: list[str]
\`\`\`

This record is a proposal-level representation. It must not be confused with a trusted authority record. Its confidence is a model/proposal field and must not replace per-channel signal quality, uncertainty, provenance, candidate conflict checks, capability grants or confirmation requirements.

| Legacy field | Current ORANTHRA boundary | Status and next requirement |
| --- | --- | --- |
| \`verb\` | \`IntentAssessment.action\` and \`CommandRequest.operation\` | Partial mapping. A semantic verb and a provider operation are related but not always identical. Preserve the original verb separately from the selected operation. |
| \`targets: list[str]\` | \`IntentEvidence.target_id\`, \`IntentAssessment.target_id\`, \`parameters.target_ref\` | Known gap. v0.24/v0.25 currently models one target binding per candidate. It must not silently flatten or treat a legitimate multi-target task as a conflicting single-target hypothesis. Add target slots/groups and a typed target collection before claiming full IntentIR compatibility. |
| \`parameters\` | \`CommandRequest.parameters\` | Partial mapping. Generic JSON shape and canonicalization exist; provider/operation-specific parameter schemas and unit/domain semantics remain provider-adapter gates. |
| \`context_refs\` | Evidence provenance and optional \`EvidenceRole.CONTEXT\` | Known gap. Provenance links identify where evidence came from, but do not fully replace explicit graph/task/context references. Add context references as a separate typed field. |
| \`confidence\` | \`IntentEvidence.confidence\` per item and assessment status/reason codes | Deliberate separation, not a one-to-one scalar mapping. A legacy proposal score may be retained as reported metadata but cannot be averaged into a universal confidence or authorize execution. Calibration evidence is required before calling any score a probability. |
| \`urgency\` | Not first-class in the v0.24/v0.25 handoff | Known gap. Preserve a typed normalized urgency/task-deadline hint for interaction scheduling. It cannot enlarge authority, bypass confirmation or override freshness/safety gates. |
| \`reversibility\` | Deployment-owned \`OperationBinding.risk\` | Not equivalent. Reversibility and risk are different properties. Preserve reversibility explicitly and map operation risk/effect class via the reviewed capability catalog; never trust model-supplied risk to lower it. |
| \`evidence\` | \`IntentEvidence\`, supporting event/evidence IDs and command evidence references | Partial mapping. Keep role, modality/channel, source identity, time uncertainty, calibration epoch, quality, expiry and provenance, not only string names like “gaze” or “voice”. |

### Compatibility rule

Until the multi-target, context-ref, urgency and reversibility semantics are represented in versioned contracts, the current bridge is a **single-target guarded handoff**, not a complete implementation of the legacy Intent IR. The system must reject or explicitly mark unsupported operations instead of dropping these fields silently.

A source-compatible importer should preserve all original fields, emit a loss/normalization report, and only then build the richer native representation. Exact term mappings and versioned schema changes should be confirmed against the additional legacy archive references before implementing broad migration logic.

## 4. Signal bus continuity

The legacy Human Signal Bus envelope includes:

- timestamp;
- modality;
- device identity;
- channel metadata;
- sampling rate;
- confidence;
- payload;
- provenance.

ORANTHRA's \`InputEvent\` already supplies event identity, source identity, sequence, channel, event type, host-monotonic time, timestamp uncertainty, provenance, payload, confidence, privacy, optional expiry, calibration epoch and correlation ID.

This is a stronger time/provenance-aware boundary, but the concepts are not interchangeable by label alone. The normalized event does not make sampling rate a first-class field, and \`source_id\` must not automatically be equated with physical device identity. High-rate sensor adapters must retain source-clock, sample-rate, calibration/configuration and raw-artifact references in an explicit adapter contract or versioned metadata field. Raw biometric payload should not be copied into ordinary audit records.

Keep acquisition, signal quality, intent inference and authority in separate layers. EEG/BCI acquisition is not the same system as decoding; EMG is neuromuscular input rather than brain activity; optical pose is world evidence, not intent; and a neural output is not a command.

## 5. Capability graph and Action IR

The legacy architecture separates human intent from an Action IR/capability graph. Providers may be native services, Android apps/services, web APIs, desktop apps, MCP tools, local programs, physical machines or a future native device. It explicitly aims to inherit the existing ecosystem rather than rebuild every application.

The current \`OperationBinding\` is the first guarded mapping from operation to capability, risk and target requirement; \`DeviceRegistry\` tracks providers and capabilities. These are useful primitives but are not yet a full capability graph. Missing or deferred details include:

- input/output types and unit contracts;
- target/entity scopes and multiple target slots;
- explicit side-effect/effect class, reversibility and cancellation semantics;
- provider support, version negotiation, heartbeat/trust validity and failure modes;
- privacy/locality/resource constraints and dependency/ordering rules;
- operation-specific validation and independent outcome verification.

The semantic capability must remain separate from its provider implementation. An application adapter may expose selected capabilities before it becomes natively intent-aware. Do not make OpenXR, MCP, Android services or any single provider protocol the canonical intent model.

## 6. Compute fabric continuity

The legacy compute fabric expresses placement across local, nearby wireless, wired/workstation and cloud resources. It describes node capabilities (for example inference/rendering/training/memory/bandwidth) and workload requirements (for example task, latency, privacy and power). Its conceptual cost depends on latency, bandwidth, privacy, energy and reliability.

v0.22/v0.25 routing and local-only enforcement are necessary but do not yet implement this full workload-aware resource model. The next resource contract must be compute-neutral: workloads declare requirements; providers advertise qualified capabilities/resources; placement returns an explainable decision with locality/privacy and deadline constraints; actual timing and energy claims require measurement. Unknown future compute must not prevent development of stable semantic intent and projection contracts.

## 7. World, context and memory

The legacy architecture defines a world/context graph with entities and relations, plus temporal continuity so work can survive changes in place, time, documents and devices. It defines structured, inspectable memory beyond a giant conversation log, with episodic/semantic/procedural classes and metadata for source, confidence, creation/update time, scope, retention and user control. The user should be able to remember, retrieve, inspect, edit, forget and export.

The v0.24 experience state machine and evidence provenance do not yet constitute this graph or memory system. Task context, memories and world targets must have stable identity, scope, expiry, update/deletion semantics and provenance; raw signal retention must be explicit. Memory should remain portable and user-controlled. A user state projection must remain terminal-independent and must not depend on one window manager.

## 8. Platform and application compatibility

The legacy specification gives a staged application compatibility ladder:

- Level 0 — existing application;
- Level 1 — ORANTHRA can launch it;
- Level 2 — selected capabilities are exposed;
- Level 3 — the application adopts ORANTHRA APIs;
- Level 4 — the application becomes intent-native.

The correct near-term architecture is therefore a semantic OS above existing operating systems, adapting selected capabilities, followed by native device integration only when justified. A future native OS is a later possibility—not an excuse to discard current app compatibility or to couple the semantic contract to today's display/window abstractions.

OpenXR and similar standards are useful adapters for their scopes. They do not define the whole intent/context/memory/capability/authority/compute/outcome architecture.

## 9. Safety, trust and evidence discipline

The legacy source describes a trust sequence spanning hardware trust, secure boot/attestation, permission, data-scope policy, local-first processing, memory controls, action-risk policy and audit. For every action it asks who requested it, what evidence produced intent, what data and capability were used, where compute occurred, whether external data was transmitted, and what consequence followed. Bystanders are included in the privacy model.

The current OS branch already keeps model hypotheses separate from authority, uses capability grants and local-only filtering, and makes trust verification an injected interface. It does not yet implement cryptographic trust, secure boot, attestation, receiver-side permit verification, revocation distribution or a hardware security boundary. Keep those as open acceptance gates.

The legacy source also distinguishes reproduction, extension, integration and original architecture. New ORANTHRA work must continue to label which kind of evidence supports each claim. Unit tests prove software-contract properties only; they do not prove native driver behavior, user benefit, latency on physical devices, safety, scientific novelty or commercial freedom to operate.

## 10. Required follow-on node

Before expanding the bridge into broad modality/provider support, build the **Intent IR continuity node** with the additional archive references as the source of truth. It should:

1. define a versioned, language-neutral legacy-to-native mapping and field-loss report;
2. preserve semantic verb, multiple targets, explicit context refs, reported confidence, urgency, reversibility and evidence provenance;
3. model multiple target slots so two intended targets do not become an accidental conflict, while competing values for the same slot still trigger disambiguation;
4. keep reported proposal confidence, per-modality confidence/quality, urgency, reversibility, risk, authority and execution status as separate fields;
5. bind intent to a reviewed operation/capability catalog without allowing hypotheses to grant themselves permission;
6. carry the same semantics across spatial UI, conventional windows, voice-only, gesture/sEMG, gaze, optional BCI and future compute projections;
7. add exact legacy fixtures and round-trip tests, conflict/freshness tests, provider capability negotiation and measurable acceptance criteria;
8. remain a user-space semantic layer above the host OS until driver, security, reliability and physical evidence justify further substrate work.

This node is intentionally identified as a gap/next gate, not marked complete by v0.25. The additional archives are expected to refine the contract before this broader migration is implemented.

## 11. Source-of-truth order

For the next implementation pass, preserve the following precedence:

1. User-supplied legacy archive documents that define the relevant exact contracts, once available and directly inspected.
2. The pinned legacy public source recorded above for historical semantics where the new archives do not supersede it.
3. Current ORANTHRA OS-layer contracts and code.
4. External ecosystem standards/providers as adapters and evidence sources.

When a current ORANTHRA contract cannot preserve an explicit legacy field, record the compatibility gap and version an intentional evolution. Do not silently discard it and do not copy old project branding into the active repository identity.
