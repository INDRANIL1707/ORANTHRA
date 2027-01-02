# ORANTHRA — Thiel Fellowship Deck Outline

**Purpose:** optional supporting deck for the individual fellowship application.  
**Status:** narrative outline only; not a submitted deck.  
**Rule:** keep the deck centred on ORANTHRA. RDC and INT are separate research programmes and should appear only as relevant technical context, not as competing venture pitches.

## Slide 1 — ORANTHRA: a new human–compute environment

**Headline:** Computing should adapt to human intent and context, not force people to translate every goal into app-specific commands.

- Integrated human–compute environment.
- Intent/context layer across applications and devices.
- Spatial and wearable interfaces as an eventual interaction surface.
- IIPE as the immediate buildable entry point.

**Visual:** one clean original architecture illustration: person/context → IIPE → semantic runtime/capability fabric → existing devices and applications. Avoid competitor product imagery.

## Slide 2 — The interaction problem

**Headline:** Computing is capable, but interaction remains fragmented.

- Users move between apps, devices and modality-specific command systems.
- Context and task continuity are repeatedly reconstructed.
- Assistants may infer what a user means without distinguishing evidence, inference and authorization.
- A useful system must handle ambiguity, stale information and correction.

**Evidence:** use documented workflows and observed task friction; do not invent customer interviews or market traction.

## Slide 3 — The core insight

**Headline:** The missing layer is a semantic interaction and capability runtime.

- Separate what was said, observed, inferred, predicted and authorized.
- Preserve source, timestamp, quality, provenance and expiry.
- Resolve capabilities independently from model inference.
- Keep user authority and OS permissions outside the model.

**Visual:** typed interaction lifecycle, not a generic chatbot diagram.

## Slide 4 — IIPE: the first technical wedge

**Headline:** Reconstruct intent from asynchronous evidence; abstain when evidence is insufficient.

Show the pipeline:
1. evidence intake/authentication;
2. time and quality checks;
3. temporal association;
4. modality encoding/fusion;
5. semantic reconstruction;
6. context grounding;
7. prediction;
8. bounded projection;
9. calibration/abstention;
10. typed hypothesis with provenance and expiry.

**Visual:** use the existing ORANTHRA IIPE dataflow and an original interaction trace.

## Slide 5 — What exists today

**Headline:** A tested software reference, not a claimed finished product.

- ORANTHRA v0.7.0: 171 tests passed in a fresh local run.
- 17 JSON Schemas passed meta-validation.
- Notebook/source/package validation passed.
- Wheel built and imported from a clean target.
- Deterministic dry-run vertical slice records observations, instruction hypothesis, task/commitment trace and policy decision.

**Mandatory qualification:** demo inference is injected and deterministic; IIPE reference model is untrained; no real provider side effect, real sensor acquisition or wearable hardware is demonstrated.

**Visual:** one screenshot/diagram of the trace and a small evidence-status panel.

## Slide 6 — The engineering architecture

**Headline:** Software first; physical integration is evidence-gated.

- Semantic ABI and typed contracts.
- Core runtime and continuity/task state.
- IIPE and replaceable inference providers.
- Capability/provider resolution and authorization.
- OCSF/connectivity and host adapters.
- Optical/spatial engine, neural acquisition and distributed compute as separate but integrated hardware tracks.

**Visual:** HAA-0.2 system architecture, simplified for external readers.

## Slide 7 — Optical and neural roadmap

**Headline:** The eventual interface is a coupled optical, sensing and computation problem.

- Near-eye display families remain competing candidates.
- Evaluate FOV, continuous eyebox, eye relief, eye-plane luminance, MTF, distortion, colour, efficiency, thermal/power, calibration and manufacturing together.
- Neural/BCI is a research track; non-neural multimodal interaction is the first baseline.
- No final optical engine, universal neural decoder or consumer-ready wearable is claimed.

**Visual:** original engineering concept art and a metric Pareto plot only if all data is sourced and normalized.

## Slide 8 — Product entry point and market hypothesis

**Headline:** Prove a high-frequency workflow before owning the whole hardware stack.

- Initial product hypothesis: hands-busy, context-heavy work where retrieving information and operating devices interrupt physical tasks.
- Start with a PC/phone/simulator vertical slice and supported providers.
- Test task completion, correction burden, latency, false activation and retention.
- Professional workflows may precede mass-market eyewear, but this is a hypothesis pending user evidence.

**Do not claim:** market share, customer demand, revenue or unit economics without actual evidence.

## Slide 9 — Why this can become a company

**Headline:** The defensible asset is the integrated interaction/runtime system, not a single gadget.

- Semantic runtime and typed capability ecosystem.
- Cross-modal interaction and continuity.
- Hardware/software co-design where measured advantages justify vertical integration.
- Developer tools and provider ecosystem.
- Existing device ecosystems are distribution/compatibility opportunities and serious competitors.

**Competition:** acknowledge Meta, Apple, Google, Android XR and specialist optics/BCI companies. Do not claim incumbents are incapable.

## Slide 10 — Why now / what the Fellowship accelerates

**Headline:** A small team can test the semantic interaction layer before capital-intensive hardware.

- Immediate next milestone: calibrated IIPE evaluation on controlled real tasks with strong baselines.
- Next: host adapters, provider sandbox and cross-device workflow.
- Later: optical coupon/bench correlation and neural/neuromotor experiments.
- Fellowship value: concentrated execution time, technical network, collaborators, customer discovery and access to specialist talent.

**The ask:** support the founder in accelerating a concrete, already-under-development venture—not funding three unrelated speculative programmes.

## Presenter notes

- Use the 171-test and dry-run evidence accurately.
- Show the demo and explain that it uses deterministic injected inference.
- Be prepared to explain the difference between the untrained IIPE architecture and a trained, evaluated intent model.
- Explain why the first useful product does not require custom glasses.
- Explain what would falsify the initial product wedge.
- Keep the school-leaving condition separate from the technical pitch; accepting the fellowship would require a deliberate family/education decision.
