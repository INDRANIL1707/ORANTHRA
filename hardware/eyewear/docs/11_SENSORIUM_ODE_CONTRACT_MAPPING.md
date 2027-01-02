# ORANTHRA iWare — Sensorium / OCSF / ODE Contract Mapping

**Status:** integration mapping for review. It does not assume unmerged OS branches are part of main.

## Contract inventory

| Contract | Source | Responsibility | Snapshot |
|---|---|---|---|
| HAA OCSF Stream Envelope v0.1 | hardware/HAA-0.2/specs/ocsf_stream_envelope_v0.1.schema.json | Hardware stream identity, modality, sequence, native capture ticks/domain/epoch/uncertainty, quality, deadline, payload transport | On main |
| OS Input Event v1 | schemas/os_input_event_v1.schema.json on agentic/v0.22.0-os-layer-sensorium | Clock-normalized event, channel/type, source, provenance, privacy, expiry | In open/draft PR #28 lineage; not merged to main |
| OS Command Request v1 | schemas/os_command_request_v1.schema.json on agentic/v0.22.0-os-layer-sensorium | Proposed operation, capability/risk, target device, evidence references, expiry and idempotency | In open/draft PR #28 lineage; not merged to main |
| Spatial SDK | src/oranthra/spatial_sdk.py on agentic/v0.23.0-spatial-sdk-openusd-slam-contracts | Frames, units, transform convention, covariance, tracking/scale state and provenance | Separate branch |
| ODE presentation request | optical_presentation_request_v1.schema.json in this increment | Semantic visual request, anchor, mode, calibration epoch, expiry and fallback | Authored; schema-validated |
| ODE capability / optical measurement | schemas in this increment | Provider capability envelope and calibrated measurand/instrument/raw-hash record | Authored; schema-validated |

Branch contents must be refreshed before integration. This work does not make PR #28 or the spatial SDK branch a dependency of main.

## Input mapping: OCSF to Sensorium

OCSF capture time contains local ticks, clock domain, clock epoch and uncertainty. The Sensorium event uses host-monotonic observed_at_ns after an adapter clock calibration. The adapter must map the *capture event* through a versioned clock map, propagate uncertainty and preserve the original OCSF tuple in immutable provenance. Arrival time remains separate.

If no valid clock map exists, or uncertainty exceeds the task window, mark the event degraded or withhold it from a time-sensitive hypothesis. Do not silently substitute host receive time.

## Unresolved interface gap: quality is not confidence

OCSF quality is structured: valid/degraded/invalid/unknown plus flags and optional score. OS Input Event requires one scalar confidence. They are not semantically interchangeable. Acquisition quality describes saturation, occlusion, contact, sample loss or transport; perception confidence describes model belief about a derived measurement; intent confidence describes a hypothesis; authority is separate.

Do not map OCSF quality.score directly into OS confidence. Preserve the quality report in payload or a referenced evidence record. The OS contract owners should decide whether raw observations use a documented neutral convention, whether confidence is semantic/model confidence only, or whether a quality_ref/measurement_validity field should be added. This remains a review item, not a change made from the hardware branch.

## Model and action path

OCSF capture → quality/clock/calibration validation → Sensorium event → modality-specific perception → calibrated measurement/evidence → SIE spatial association → NIRA/IIPE/WSM inference → task/intent assessment.

When the result is external action: the reviewed intent-command bridge constructs an OS command request from a deployment-owned operation/capability/risk binding. CommandAuthority still decides. A permit is not a completed effect and an acknowledgment is not independent outcome evidence.

When the result is visual presentation: a semantic ODE request is checked against provider capability, calibration and health. The local deterministic controller and independent source interlock select allow/degrade/suppress/safe-off. Learned models never set raw source drive or interlock limits.

## Required end-to-end trace

Store OCSF event ID/raw hash; clock tuple and mapping; sensor/optical calibration and mechanical config hash; derived gaze/pose and model hashes; SIE transforms/covariance; interaction hypothesis and supporting evidence; ODE request/capability snapshot; controller/interlock result; compositor/display timing; photodiode/high-speed-camera measurement; eye-plane record/instrument calibration/analysis hash. External action traces additionally store operation binding, authority decision, permit, provider receipt and independently observed outcome.

## Acceptance checklist

- [ ] OS owner resolves quality-versus-confidence semantics.
- [ ] Capture-time mapping and raw provenance are approved.
- [ ] Spatial frame/covariance/scale/tracking contracts are approved.
- [ ] ODE request/capability and safe-mode contracts are approved.
- [ ] Security owner approves identity, integrity, payload references and privacy.
- [ ] Fault injection covers stale epoch, packet delay, dropped frame, calibration invalidation, abstention, Node C loss and driver/watchdog fault.

This document makes no end-to-end OS or HIL verification claim.