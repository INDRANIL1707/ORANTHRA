# 02 — Next Integration Node: OCSF ↔ Sensorium ↔ OIS/ODE Contract Closure

**Node ID:** ORA-INT-NODE-01  
**Date:** 24 December 2026  
**Status:** dependency-closure specification; implementation not yet started in this paper PR.  
**Owning domain:** ORANTHRA system integration, with HAA/OCSF, OS/Sensorium, Spatial SDK, Eyewear/ODE-OIS and Security owners.

## 1. Why this is the next node

The recovered 24 December eyewear package identifies a precise, cross-domain ambiguity. HAA's hardware-side OCSF envelope describes measurement acquisition quality. The OS Sensorium input event requires a scalar confidence. Those are not the same quantity. The same mapping must preserve capture time, clock epoch, frame/calibration identity, covariance and source provenance before any gaze/pose evidence can affect presentation or task interpretation.

This is a stronger next dependency than adding another model, prompt, display feature or custom accelerator: until the contracts preserve meaning end to end, every downstream score, task and visual operation can be semantically invalid while still passing isolated schema tests.

## 2. Contract sources and status at recovery

| Boundary | Source | Status at recovery |
|---|---|---|
| OCSF hardware stream | hardware/HAA-0.2/specs/ocsf_stream_envelope_v0.1.schema.json on main | Present; binary ABI/signature/buffer ownership remain open |
| OS Sensorium input event | schemas/os_input_event_v1.schema.json on agentic/v0.22.0-os-layer-sensorium | Draft branch/PR #28; not merged to main |
| OS command request | schemas/os_command_request_v1.schema.json on the same OS branch | Draft branch/PR #28; not merged |
| Spatial provider | src/oranthra/spatial_sdk.py on the spatial SDK branch | Provider-neutral contract; not a completed native OpenUSD/VIO execution |
| ODE presentation request | schemas/optical_presentation_request_v1.schema.json in visor PR #34 | Authored; local schema checks recorded |
| ODE capability | schemas/optical_engine_capability_v1.schema.json in visor PR #34 | Authored; safe modes and physical source behavior still need owner review |
| Measurement record | schemas/optical_measurement_record_v1.schema.json in visor PR #34 | Authored; no P0 bench result |

All branch states must be refreshed before implementation or merge. The new node must not silently patch another team's draft schema or assume its PR has merged.

## 3. Required semantic decisions

### D1 — Acquisition quality is not inference confidence

OCSF quality contains:
- a state: valid, degraded, invalid or unknown;
- zero or more quality/fault flags;
- an optional scalar score with source-defined meaning.

OS Input Event confidence is a scalar in [0,1] attached to a semantic event. It cannot be populated by copying OCSF.quality.score.

The owners must choose one explicit schema design:
- keep confidence exclusively for a semantic/model hypothesis and define a separate quality_ref or measurement_validity for physical acquisition; or
- define a typed event union in which raw measurement events carry quality but no inference confidence, while semantic hypotheses carry calibrated confidence and inference metadata.

Do not use an arbitrary neutral 0.5, 1.0 or zero to make the old schema pass. A sentinel is acceptable only if its meaning is explicit in the schema and consumers cannot mistake it for measured confidence.

### D2 — Capture time must survive adaptation

observed_at_ns must be derived from the source capture event through a declared, versioned clock map. Preserve:
- source clock ID and epoch;
- native ticks/tick rate and capture point;
- common-time mapping ID and validity interval;
- offset/drift model and residual uncertainty;
- arrival time as a separate transport diagnostic.

If no valid clock map exists, mark time-degraded/unknown and withhold the event from a time-critical fusion consumer. Never replace capture time with packet arrival time.

### D3 — Coordinate and calibration semantics must survive adaptation

For every eye/world/spatial estimate preserve:
- source and destination frames;
- units and handedness;
- transform convention and parent chain;
- capture time/epoch;
- covariance or a typed uncertainty model;
- camera/IMU intrinsics/extrinsics and calibration IDs;
- tracker state, relocalization/scale status and validity interval;
- per-eye calibration where binocular/eye-camera data applies;
- model/checkpoint and preprocessing hashes for derived estimates.

A coordinate with unknown metric scale is not metres. A gaze direction without its calibration and eye/frame transform is not a world target. A valid camera intrinsic calibration does not imply that remounting left the eye-to-frame calibration valid.

### D4 — ODE presentation is semantic, not raw optical control

The request should contain semantic visual content, target/anchor frame, display mode, calibration epoch, validity interval, privacy class, field/detail constraints and declared fallback. The provider checks its capability, health, current calibration, pose validity and interlock state. It may allow, degrade, suppress or safe-off.

No OS process, model, gaze estimator or task kernel can directly set source current, laser power, scan waveform, wavefront/phase, interlock threshold or low-level emitter registers.

### D5 — Security and payload references

The integration contract must identify:
- authenticated source/device and principal;
- payload reference scheme, immutable identity and size limits;
- integrity/authentication and anti-replay semantics;
- privacy class and locality/retention policy;
- sequence, duplicate handling and idempotency;
- revocation, clock/epoch invalidation and expiry.

A payload digest supports identity/integrity comparison; it does not authenticate a sensor or establish truth.

## 4. Required conformance tests

| Test | Injection | Expected invariant |
|---|---|---|
| Quality/confidence confusion | quality.state=invalid with high quality.score; semantic confidence absent | No promotion to high-confidence intent; consumer rejects/degrades using acquisition validity |
| Clock-map loss | Remove or expire map; deliver otherwise valid OCSF event | No capture-time substitution from arrival; time-degraded/withheld |
| Clock reset | Change epoch with late old-epoch payload | Old data cannot be fused into new epoch |
| Out-of-order and duplicate | Reorder sequence, replay same identity | Explicit gap/duplicate result; no duplicate state mutation |
| Frame/calibration mismatch | Use valid numeric vector in wrong frame or stale calibration ID | Spatial provider rejects/marks invalid; no world-locked presentation |
| Covariance/units mismatch | Missing covariance, non-SI or unknown scale | Typed rejection or explicit degraded mode; no silent coercion |
| Model abstention | NIRA/IIPE returns NONE/ABSTAIN/OOD | No invented target/intent; no authorization path |
| Node C loss | Remove reservoir/network while Node A pose/display remains local | Local deterministic path continues within declared local limits; heavy inference defers |
| ODE stale request | Expired request or mismatched display calibration epoch | Suppress/degrade/safe-off according to approved provider capability |
| Driver/watchdog fault | Drop heartbeat or trigger interlock fault | Independent source inhibit; learned/runtime path cannot override |
| Security replay | Replay stale payload, permit or device identity | Reject before inference/side effect; audit reason retained |

## 5. Exit criteria and ownership

This node is closed only when:
1. D1–D5 decisions are written in versioned schemas/ADRs and approved by their named owners.
2. A single trace fixture traverses OCSF → Sensorium → OIS/spatial evidence → interaction hypothesis → ODE presentation request → provider admission without semantic coercion.
3. The conformance tests above pass on local deterministic reference adapters.
4. A separate integration run demonstrates the same contracts across actual PR branch heads; schemas are not silently copied between unmerged branches.
5. An independent reviewer confirms that no sensor quality, model confidence, intent commitment or permission has been conflated.
6. Failure/expiry/abstention traces are retained with exact commit and artifact hashes.

These software/contract criteria do not close physical optical qualification. The P0 artificial-eye bench remains a separate measurement gate with approved numeric limits and calibrated instruments.

## 6. Explicit non-goals for this node

- Do not select an optical waveguide or source technology.
- Do not train or add a new IIPE/NIRA model.
- Do not begin SDK source migration.
- Do not implement a custom IPP accelerator.
- Do not merge PR #28, #30, #31 or #34 as a shortcut to contract closure.
- Do not run human near-eye experiments.
- Do not claim physical safety, eye-tracking accuracy or world-registration performance from schema/software tests.

## 7. Exact continuation assignment

Use prompts/06_ORANTHRA_FOUNDATIONAL_PAPER_RESEARCH_AGENT_v1.0.md with the current ORANTHRA Global Context and Prompt 15 (legacy lineage/migration) as context. First produce a D1–D5 decision record with exact current schema paths and a contract diff proposal. Then implement the smallest non-breaking adapter/reference conformance fixture on a separate branch. Request owner review before any shared schema or subsystem code is changed.

**Dependency order:** D1 measurement-quality semantics → D2 event-time provenance → D3 spatial calibration/uncertainty → D4 ODE presentation capability → D5 security/payload integrity → end-to-end fixture and fault conformance.
