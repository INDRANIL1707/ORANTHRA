# RHWCC–RDC organisation bridge v0.21

**Status:** additive interface proposal with executable structural/pre-check reference; not an accepted RDC theory result, deployed supervisor, cryptographic authority service or physical configuration controller.

## Why this bridge exists

ORANTHRA v0.20 defines a reciprocal coupling state S_H=(B,W,T,M,U,P): body, world, task, machine, uncertainty/provenance and policy/authority. The RDC/ARC whole-machine line has a richer internal state and explicitly distinguishes operational process state, semantic topology, fabricated physical layout, active couplings, mediator state, persistent device parameters, epistemic belief, predictive state, calibration, canonical/event memory, resource/fault state, authority, current organisation and constitution.

A naive adapter that maps all RDC information into RHWCC's M or P would erase the very distinctions that the RDC programme has been preserving. The bridge is therefore a partial typed relation over references and epochs, not a one-to-one state identity and not a reduction of RDC to a backend API.

## Crosswalk (non-bijective)

| RHWCC component | RDC roles that may be referenced | Required semantic warning |
|---|---|---|
| B — body | measured inputs/outputs within operational process state X; relevant event records | It is a record of measured/derived body-facing evidence, not the complete biological body state. |
| W — world | selected operational state X, semantic topology K, physical embedding L_phys, mediated relations Γ/Z | K is not fabricated adjacency; L_phys is not a semantic graph. Preserve both. |
| T — task | task/query contract, admissible objective and finite-horizon constraints | A task is not the predictive state H_pred; H_pred is sufficient only relative to a declared task/query/policy family. |
| M — machine | process state X, current organisation Ω, canonical/event memory, resource/fault state | Do not flatten organisation, memory, topology, resource and persistent device parameters Θ into a single machine embedding. |
| U — uncertainty/provenance | parameter belief β, predictive uncertainty, calibration U_cal, event provenance and source hashes | Θ denotes actual persistent physical/device parameters; β is belief about them. They are not the same object. |
| P — policy/authority | authority/provenance A and references to constitution C | P must retain consent, commitment, permission, capability and safety-policy subtypes. C defines admissible laws/configurations and is not a user permission token. |

The adapter must additionally preserve explicit RDC roles that do not project losslessly into the six RHWCC groups: persistent parameters Θ, fault/recovery F, current organisation Ω and constitution C. These remain top-level RDC references.

## Typed snapshot contract

The v1.0 snapshot is reference-only. It includes all six RHWCC groups, all named RDC state-role references, event time plus uncertainty, clock domain, calibration epoch, constitution digest, organisation epoch and a digest of the source state. High-rate EEG/audio/video/optical buffers and numerical state arrays are out-of-line payloads, never in this JSON control envelope.

A valid snapshot proves only that the envelope is structurally complete. It does not prove that references resolve, payloads are authentic, the clock map is correct or the cited hardware state is true. Those checks belong to a trusted transport/attestation and CAL-C0/CAL-C2 process.

## Organisation proposal v0.1

A model may produce a proposal containing:

- its model invocation receipt;
- base organisation epoch and constitution digest;
- target scope and candidate configuration identity;
- expected benefit and uncertainty radius;
- a predicted joint-trace reference;
- estimated energy, peak temperature, memory and latency;
- calibration epoch, rollback reference and expiry.

The deterministic pre-check rejects stale organisation epochs, constitution mismatch, stale calibration, expiry, unadmitted configurations and resource-envelope violations. A passing proposal is only **admitted for supervisor review**. It cannot authorize, commit or execute an organisation change. The constitution, independent authority owner, anti-replay mechanism, rollback controller and physical write interlock remain external and mandatory.

The implementation deliberately does not multiply marginal outcome laws. The RDC parent state uses a joint open-process transition over observation/output, successor state, resource delta, causal order, fault/recovery and authority/commit outcome. The bridge carries a reference to that predicted joint trace instead of independently serializing marginals and accidentally discarding common-cause dependence.

## Physical resource and thermal boundary

Organisation proposals are checked against declared ceilings for energy, peak temperature, memory and latency. This initial pre-check is conservative only relative to the supplied estimates; it is not a robust belief-space thermal planner. RDC's passive-network reference uses C θdot = p − (D_h + L_g) θ and ΔU_stored = E_input − Q_boundary. Equal total dissipated energy does not imply equal local peak temperature when heat is spatially distributed. The next thermal bridge must carry a time-indexed thermal prediction reference and model/calibration provenance, not just one scalar if the organisation horizon is material.

## Acceptance tests and falsifiers

1. Missing any RHWCC component group or RDC state role is rejected.
2. Snapshot with non-monotonic/invalid time semantics, negative uncertainty or invalid digests is rejected.
3. Unknown raw-payload fields are rejected; payload bytes stay out-of-line.
4. Stale organisation epoch, wrong constitution digest, expired proposal or stale calibration are rejected.
5. Unknown configuration and energy/temperature/memory/latency envelope violations are rejected.
6. A valid proposal is admitted for review but `authorizes_execution` remains false.
7. Same source proposal against mirrored thermal/resource states must produce mirrored or appropriately constrained decisions; scalar-only energy equality is insufficient.
8. Replaying a proposal after organisation epoch advances must fail closed.

## Open work

- Formalize the partial mapping and its preservation conditions in Lean; no such proof is claimed here.
- Define a typed constitution/organisation digest and canonical serialization across ORANTHRA and RDC.
- Add thermal trajectory and parameter-belief references to the proposal once the RDC schema is accepted.
- Implement transport authentication, anti-replay and supervisor-issued admission receipt outside this reference.
- Compare proposal review with a fixed scheduler, exhaustive finite-horizon oracle and belief-space MPC under identical workload and resource boundaries.

## Source alignment

- ORANTHRA v0.20 system architecture: docs/45.
- RDC/ARC whole-machine architecture and temporal organisation (21 Dec 2026): Notion project record.
- RDC/ARC organisation, thermal memory and co-design increment (22 Dec 2026): Notion project record.
- Hardware calibration/lock strategy: ORANTHRA Hardware R&D PR #17 and docs/56.
