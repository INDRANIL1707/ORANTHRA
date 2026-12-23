# ORANTHRA OS Layer and SDK Architecture

This document defines the software-level OS layer for ORANTHRA: the boundary where
voice, gaze, gesture, BCI, optical context, conventional input and system events are
normalized, fused, authorized and routed into reproducible execution receipts.

## 1. What the OS layer is

ORANTHRA is not a single assistant model sitting above ordinary apps. The OS layer is
the coordination layer that keeps the system modular while allowing many input buses to
act together.

The OS layer is responsible for:

- ingesting independent input streams without forcing them into one shared bus;
- preserving time, provenance, confidence and modality identity;
- compiling sensorial evidence into an intent candidate;
- applying a policy and authority gate before any action;
- routing the committed action to the correct executor or device adapter;
- writing a receipt so the action can be audited, replayed or rejected later.

## 2. Core design principles

### Many buses, not one bus
Each modality keeps its own bounded path. Voice does not wait behind gesture. Gaze does
not have to become a synthetic text input before it can contribute. The OS layer treats
each stream as first-class evidence.

### Observation before instruction
An incoming event is first an observation. It becomes an instruction only after it is
normalized, cross-checked, fused and admitted by policy.

### Local compute, local policy
The reference architecture keeps inference and authority local unless a transport or
execution adapter explicitly requires a remote step.

### Receipts are mandatory
Every committed action must emit a receipt. Receipts are the audit boundary between
intent and effect.

### Safety is a separate gate
Confidence is not authority. Modality confidence, user confirmation, device trust and
capability scope are separate checks.

## 3. Layer map

### L0 — Device and adapter layer
Captures raw data from microphones, cameras, eye trackers, gesture sensors, IMUs, BCI
devices, touch surfaces, keyboards and system event streams.

### L1 — Normalization layer
Converts heterogeneous inputs into typed observations with timestamps, source identity,
frame labels, confidence values and provenance tags.

### L2 — Multibus fusion layer
Keeps per-modality buses separate while assembling synchronized evidence for downstream
reasoning.

### L3 — Intent synthesis layer
Creates a compact instruction candidate from the strongest available evidence. This is
where a user’s voice, gaze, hand gesture or system cue becomes a proposed action.

### L4 — Authority and policy layer
Decides whether the proposal can execute locally, needs confirmation, or must be blocked.

### L5 — Execution routing layer
Sends the approved action to the relevant executor, application adapter or device bridge.

### L6 — Audit and replay layer
Stores receipts, rejected proposals, the evidence set used for a decision and the route
chosen for execution.

## 4. SDK surface

The reference SDK should expose a small number of stable objects:

- `Observation` — normalized sensor or system evidence.
- `Intent` — a compiled instruction candidate.
- `AuthorityDecisionRecord` — the policy outcome for an intent.
- `ExecutionReceipt` — the visible result of the routing step.
- `ORANTHRAOSLayer` — the orchestrator that connects the pieces.
- `SensorialBus` — a bounded FIFO bus for each modality.

This keeps the SDK lightweight while leaving room for hardware adapters, cloud bridges
and device-specific implementations later.

## 5. Repository structure

The current source tree should read like a product, not a loose experiment.

- `src/oranthra/` — runtime modules and reference implementations.
- `tests/` — executable validation for the contracts.
- `docs/` — architecture notes, proofs of concept, research summaries and acceptance criteria.
- `notebooks/` — reproducible exploratory analysis and smoke checks.
- `datasets/` — synthetic or curated fixtures with provenance notes.
- `optics/` — optical manifests and trade-study inputs.
- `sync/` — integration and release manifests.

The OS layer work should stay under `src/oranthra/` and `docs/`, while the paper and
product narrative should remain in the documents rather than being scattered across code
comments.

## 6. Latency and control goals

The reference work should preserve a low-overhead path from observation to intent to
receipt. Targets can be tightened later, but the architecture should assume:

- bounded ingress queues;
- deterministic selection rules;
- no hidden cross-modal coupling;
- explicit confirmation for higher-risk commands;
- and no command execution without an auditable decision trail.

These are software design goals, not measurements of the physical sensor stack.

## 7. What this does not claim

- No claim of a finished kernel, driver stack or wearable firmware.
- No claim of a production voice or BCI model.
- No claim of physical latency, optical performance or human-subject validation.
- No claim that local compute alone makes the system secure.
- No claim that intent synthesis is equivalent to authorization.

## 8. Immediate next step

The next code increment should keep the OS-layer reference model small but concrete:
add the typed module, add tests for multi-bus fusion and policy decisions, and update the
README so new contributors understand the OS-layer boundary first.
