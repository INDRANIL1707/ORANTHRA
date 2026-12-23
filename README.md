# ORANTHRA

**A unified computing environment in which human interaction, spatial perception and intelligent systems operate as one.**

ORANTHRA is a research and engineering programme exploring a new relationship between people and computers. Its central idea is to move beyond interaction organised around isolated screens, applications and input devices, towards a continuous environment in which people can engage with information, software and physical devices through spatial, multimodal and context-aware interaction.

The project is not a smart-glasses product, a standalone brain–computer interface, or a voice assistant. It is an integrated human–computer and computing architecture: optical and spatial interfaces, neural and somatic sensing, multimodal interpretation, intelligent information processing, a federated interaction/runtime layer, and a connected ecosystem of devices and applications.

The human, the surrounding environment and the computing system are treated as parts of the same interaction loop.

---

## The system

ORANTHRA is conceived as a distributed environment rather than a single piece of hardware. Different capabilities may reside in lightweight wearables, body-worn sensing modules, personal compute resources, stationary systems and connected devices. Their coordination—not the presence of any one device—is what defines the system.

### Spatial and optical interaction

Optical systems provide the visual interface between digital information and the physical world. The research spans see-through display engines, waveguides and other optical combiners, eye tracking, spatial perception, registration and the physical integration of these systems into wearable form factors.

The objective is not simply to place a display in the user's field of view. The optical and sensing architecture must support stable, legible and contextually placed information while respecting the constraints of field of view, eye box, luminance, visual quality, power, thermal behaviour, comfort and manufacturability.

### Neural, somatic and multimodal interaction

ORANTHRA investigates how interaction intent can be reconstructed from multiple forms of evidence: gaze, eye movement, muscle activity, gesture, motion, speech, contextual perception and, where justified by measured signal quality, non-invasive neural signals.

Neural acquisition and interpretation are treated as distinct problems. The acquisition path must preserve the integrity, timing and quality of physiological measurements; the inference path must account for noise, artifacts, user variation, uncertainty and changing conditions. No modality is assumed to be a direct or infallible command channel.

### Information processing and intelligence

Incoming observations are not merely forwarded as unrelated sensor events. They must be time-aligned, associated with their source and quality, interpreted in context and transformed into structured representations of interaction state and intent.

ORANTHRA's information-processing and intelligence architecture is intended to support multimodal reconstruction, context maintenance, prediction, capability selection and feedback. It connects physical observations to the software and device environment without confusing a model's prediction with permission to act.

### Federated interaction and device environment

The interaction model should extend across applications and devices rather than being confined to one operating system shell or one manufacturer's hardware. A federated runtime and connectivity architecture provides common semantics for device capabilities, interaction state, data exchange, timing, identity and authorized operations.

The intended environment includes wearable interfaces, phones, computers, workstations, displays, peripherals and other compatible systems. Computation can be placed locally or remotely according to latency, energy, privacy, availability and workload requirements.

## Original concept visuals

These original vector studies communicate the wearable form and interaction vocabulary without relying on another company's product photography or promotional renders.

<p align="center">
  <img src="assets/oranthra-eyewear-hinge-concept.svg" alt="Original ORANTHRA spatial eyewear frame and conceptual articulated hinge study" width="100%">
</p>

<p align="center">
  <img src="assets/oranthra-spatial-movement-concept.svg" alt="Original ORANTHRA reach, approach, pinch and release movement study" width="100%">
</p>

The frame and hinge drawing is a concept-level form study, not a final industrial design, mechanical drawing or manufacturing specification. The movement sequence is explanatory, not a claim about a completed gesture-recognition model. Detailed geometry, implementation-sensitive mechanisms and research hypotheses are intentionally not published here.

## The interaction loop

The architecture follows a continuous cycle:

1. **Observe** the user, the physical environment and available device state.
2. **Preserve and synchronize** observations with their timing, source, calibration and quality.
3. **Reconstruct** the interaction state from complementary modalities, retaining uncertainty and alternative interpretations.
4. **Interpret and predict** what the user is attending to, expressing or likely to need.
5. **Resolve capability** across the available application and device environment.
6. **Respond and learn from feedback**, updating the interaction state without bypassing authorization or safety boundaries.

This is a central architectural distinction: ORANTHRA is concerned not only with detecting inputs, but with reconstructing and coordinating meaningful interaction across time, modalities and devices.

## Engineering principles

- **System-level co-design:** optics, sensing, electronics, compute, connectivity, software and physical form are developed as one architecture with explicit interfaces.
- **Evidence before claims:** analytical derivations, simulations, software tests, bench measurements, human studies and integrated-system validation are identified separately.
- **Uncertainty-aware interaction:** observations and inferred intent retain provenance, quality and uncertainty; the system must be able to abstain.
- **Independent authority:** inference proposes; a separate policy and authorization boundary governs consequential operations.
- **Distributed operation:** local functions remain available when remote compute or connectivity is unavailable, and workloads are placed according to measured constraints.
- **Interoperability:** device capabilities and interaction semantics should not be needlessly bound to a single hardware vendor or application.
- **Replaceable subsystems:** components can evolve independently while preserving shared timing, calibration, evidence and interaction contracts.

## Where the project stands

ORANTHRA has moved beyond a product sketch into a multi-domain research and engineering architecture. The repository contains a joined software/reference-contract lineage and a developing hardware workstream. The work covers interaction evidence and hypotheses, neural/somatic reconstruction, optical and spatial systems, device/runtime connectivity, information processing, calibration and trust boundaries, and the physical interfaces needed to integrate them.

The present state is architectural and experimental—not a claim of a completed product. Software reference components and specifications provide a basis for integration and testing. The optical, neural, connectivity and physical-compute systems still require progressive simulation, subsystem characterization, hardware prototypes and correlated end-to-end experiments. In particular, a useful BCI must demonstrate value beyond a strong non-neural baseline; an optical engine must be evaluated at the eye; and timing, power, thermal and connectivity claims must be established on representative endpoints.

The development path is therefore evidence-led: define system contracts, build and validate subsystem models, test them independently, integrate through controlled interfaces, and only then make product-level performance or component-selection decisions.

## Research and engineering entry points

The repository separates the system vision from detailed working specifications, experiments and implementation records.

**System and interaction architecture**
- [System architecture, interaction models and integration documents](https://github.com/INDRANIL1707/ORANTHRA/tree/350d11ad6709d79e78eadc0eac3783752431af78014cbd5fa0b16fdcf0300cb1/docs)
- [Current software/runtime integration review](https://github.com/INDRANIL1707/ORANTHRA/pull/20)

**Hardware engineering**
- [Hardware research, specifications and diagrams](https://github.com/INDRANIL1707/ORANTHRA/tree/main/hardware)
- [Hardware co-design review](https://github.com/INDRANIL1707/ORANTHRA/pull/22)

**Research, datasets and papers**
- [Research papers, datasets and experiment programme](https://github.com/INDRANIL1707/ORANTHRA/tree/350d11ad6709d79e78eadc0eac3783752431af78014cbd5fa0b16fdcf0300cb1)
- [Issues and research questions](https://github.com/INDRANIL1707/ORANTHRA/issues)

The linked software/runtime and research materials are under repository review. Hardware documents are working engineering specifications; their presence does not imply that the described physical systems have been fabricated or qualified.

## Collaboration

Contributions are welcome across optical engineering, waveguide physics, neural acquisition, BCI evaluation, signal processing, embedded electronics, computer architecture, synchronization and networking, spatial computing, CAD, simulation and experimental verification.

A useful contribution identifies the problem and subsystem, states its assumptions, provides traceable sources or reproducible evidence, identifies affected interfaces and describes how the result changes the integrated system. Changes to shared contracts should be coordinated through issues and pull requests so that parallel work does not create incompatible definitions.

- [Open an issue](https://github.com/INDRANIL1707/ORANTHRA/issues)
- [Propose a change](https://github.com/INDRANIL1707/ORANTHRA/pulls)
- [Review current system integration work](https://github.com/INDRANIL1707/ORANTHRA/pull/20)

---

**ORANTHRA is an investigation into a computing environment that is spatial, multimodal, intelligent and continuous across the human and the devices with which they interact.**
