# MASTER RESEARCH DIRECTIVE — ORANTHRA Kernelized Ecosystem Intelligence

**Repository:** INDRANIL1707/ORANTHRA  
**Branch:** research/oranthra-kernelized-ecosystem-intelligence-v0.1.0  
**Parent:** agentic/v0.22.0-os-layer-sensorium  
**Architecture version:** KEI-0.1

## Mission

Develop a persistent ecosystem-level intelligence architecture that carries user intent, task state, context and verified outcomes across neural/BCI, voice, gaze, gesture, spatial interaction, applications and devices.

This is not a conventional chatbot, multimodal front-end, multi-agent wrapper, skill marketplace or new OS kernel. The research target is whether a typed, composable kernel runtime can provide reliable continuity and outcome accountability across a heterogeneous human–world–compute ecosystem.

## First: repository archaeology

Inspect and map the canonical work before creating abstractions. At minimum reconcile:
- AIE, GIE/CIE, OIS/SIE, NAE/NIRA and IIPE;
- RHWCC B/W/T/M/U/P and the evidence/hypothesis rails;
- Interaction Compiler, Task Capsule and CFR;
- KSOI, Federation and v0.22 Sensorium/OS-layer runtime;
- HAA-0.2 optical, neural, OCSF and IPP architectures;
- existing papers, experiment plans, notebooks, schemas and hardware verification packages.

Record exact paths, versions, commits, implementation status, limitations and dependencies. Do not duplicate an engine or supersede an active contract without a decision record.

## Intelligence-kernel definition

Define a kernel as a logical, typed, bounded computation with explicit:
- input/output semantics and units;
- state scope and read/write set;
- effect class;
- evidence/provenance and uncertainty contract;
- deadline, freshness and expiry;
- resource and placement profile;
- privacy, locality and retention rules;
- abstention, cancellation, failure and recovery;
- implementation identity and version.

Distinguish kernel definition, invocation, graph, task process, provider capability and OS kernel. A kernel must not authorize or execute external side effects. Determine whether this abstraction provides measurable value over a simpler typed workflow runtime.

## Persistent ecosystem intent

Design an intent graph that survives modality and device changes. Preserve the distinction between:
observed event → interpretation hypothesis → resolved intent → user commitment → task plan → CFR authorization → provider execution → acknowledgment → independently verified outcome → memory update.

Integrate the existing Task Capsule rather than replacing it. Define intent state transitions, versioning, conflict handling, task checkpoints, outcome attribution, recovery and user correction.

Memory must be tiered and governed: ephemeral raw buffers, interaction working state, task memory, durable intent/commitment records, outcome episodes and user-approved semantic memory. Do not silently retain raw neural or biometric data. No uncontrolled self-modifying policies or models.

## Integrated modalities and HCI

Design BCI/neural, voice, gaze, gesture, conventional and spatial inputs as source-specific buses that produce evidence with quality, timestamps, calibration, uncertainty, provenance and privacy. Fusion must preserve alternatives, conflicts and NONE/ABSTAIN.

Design the optical engine and HCI as a coupled input/output system. Optical state—field/eyebox, gaze, pose, registration, scanout, image quality, calibration, thermal/power and interlock state—must condition the interaction compiler. The semantic presentation plan must return through the optical pipeline to measured photons and user response.

The local capture-to-photon stabilization path remains deterministic and must not wait on cloud or long-running intelligence inference.

## Compute and component architecture

Derive local/remote kernel placement from latency, freshness, privacy, compute, memory, bandwidth, power, thermal, reliability and data movement. Define the compute blocks and interfaces needed by the logical architecture without claiming custom silicon or PPA.

Component outsourcing does not outsource architectural ownership. ORANTHRA owns the component requirements, interfaces, evidence acceptance, security, integration and verification.

## Scientific and engineering evidence

Separate analytical derivation, software test, synthetic trace, virtual simulation, bench measurement, participant/user study and independent replication.

Build reproducible models using the actual installed toolchain. Blender is for assembly/visual/motion studies, not optical physics. Isaac Sim/Lab is for its declared robotics/sensor/environment use, not a universal substitute for optical, circuit or thermal solvers. Choose the smallest solver that models the governing mechanism and correlate models against higher fidelity or physical measurements.

Every run must pin model, solver, version, inputs, units, boundary/initial conditions, configuration hash, outputs, uncertainty, failures, analysis scripts and reproduction command. Never fabricate an engine run.

## Two-level proof programme

The repository currently has evidence classes and staged verification plans but no canonical document defining the exact user-referenced “two-level direct experimental proof.” Recover it if found in other active records; otherwise keep any proposed decomposition explicitly provisional.

A likely working split is:
1. executable/formal/virtual architecture proof, with matched baselines and injected faults;
2. direct physical integrated-system proof, with calibrated instruments, actual transducers/optics/compute and independent outcome observation.

A simulation is not a physical proof. A bench result is not a universal theorem. A schema-valid record is not automatically a validated result.

## Novelty and prior art

Compare, at minimum:
- Always-On Personal Intelligence (Sensing–Memory–Action continuing loop);
- TypeGo Skill Kernel and embodied OS runtime;
- AIOS agent operating-system kernel;
- current agent orchestration architectures;
- cross-device personal agents;
- multimodal HCI/BCI and spatial interaction research.

Do not claim novelty for always-on assistants, memory, agents, tool orchestration, multimodal fusion, cross-device access, task graphs or resource scheduling individually. State the nearest prior art, exact proposed distinction, technical consequence and falsifier for every novelty hypothesis. If the work is primarily system integration, call it that.

## Mandatory deliverables

1. Canonical architecture inventory and dependency graph.
2. KEI system architecture and formal kernel contract.
3. Kernel graph composition and lifecycle semantics.
4. Persistent intent, memory and Task Capsule continuity.
5. Neural/BCI–voice–gaze–gesture fusion architecture.
6. Optical engine–HCI interaction control/data contract.
7. Distributed runtime, capability registry and authority integration.
8. Compute/memory/interconnect/resource architecture.
9. Prior-art and novelty assessment.
10. Reproducible digital-twin and physics-engine packages.
11. Two-level proof programme with matched baselines and falsifiers.
12. Implementation roadmap, decision records, risk register and versioned integration contracts.

## Execution discipline

- Branch independently from v0.22 Sensorium; expose interfaces to the active product/hardware work.
- Preserve current naming and version discipline.
- No shallow diagrams in place of system engineering.
- No invented dimensions, timings, components, benchmarks or experiments.
- No direct action authority in intelligence kernels.
- No hosted CI retries while compute allowance is unavailable. Run local tests where possible and state exact scope.
- Begin with repository archaeology and architecture definition, then implement the smallest reference model that demonstrates the core continuity/composition properties.
- Continue after the first report. Do not stop at a plan.
