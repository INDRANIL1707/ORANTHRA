# KEI Prior-Art, Novelty Boundary and Two-Level Proof Programme v0.1

**Status:** initial prior-art map and proposed proof structure. This is not a patentability opinion or a completed experiment.

## 1. The novelty problem is real

The broad idea of a continuous assistant, a multimodal user interface, a stateful task graph, a model/tool orchestration system, a memory layer or a kernel that arbitrates resources is already represented in the research and product landscape.

ORANTHRA must not claim novelty for:
- “always-on personal AI” as a general goal;
- Sensing/Memory/Action as three functional modules;
- a kernel that schedules agent/model/tool resources;
- a kernel that arbitrates physical subsystems among concurrent tasks;
- multimodal speech/gaze/gesture fusion;
- an OS-like agent runtime;
- portable task state or cross-device agent access by itself;
- a memory-enabled autonomous assistant;
- an optical HCI system that receives speech and gesture.

The claim, if any, must be a specific architectural mechanism with measurable consequences.

## 2. Prior-art map

| Work/system | Relevant overlap | Boundary/limitation relevant to KEI |
|---|---|---|
| Always-On Personal Intelligence (Liu et al., preprint posted 9 Nov 2026) | Continuing personal loop; Sensing, Memory, Action; six directed channels; L0–L5 loop-closure levels; HALO read/run audit | Closest prior art for continuous personal intelligence and outcome/memory feedback. KEI cannot claim novelty for the loop, persistent context or action-to-memory feedback alone. Its published priorities explicitly include Memory→Sensing and Action→Memory. |
| TypeGo: An OS Runtime for Embodied Agents (Chen, Schott, Zhong, arXiv July 2026 / SOSP 2026 programme) | Skill Kernel, typed physical subsystems, concurrent task processes, preemption/resumption, asynchronous planning loops and speculative skill streaming | Closest prior art for the word “kernel” and embodied resource arbitration. It focuses on a robot body and skills/processes, not the full human/device/application ecosystem with persistent user intent, modality transitions and optical HCI. |
| AIOS: LLM Agent Operating System (Mei et al., COLM 2025) | OS kernel services for agent scheduling, context, memory, storage, tool management and SDK | Establishes that LLM/agent resource management and an agent OS kernel are not novel by themselves. |
| Qualixar OS (2026 preprint) | Application-layer orchestration for heterogeneous multi-agent systems, execution topologies, routing and memory | Prior art for agent orchestration and capability routing; preprint claims require independent scrutiny and are not treated as validated performance evidence. |
| Kulo (self-hosted cross-device personal multi-agent hub) | One persistent assistant across computers/mobile/CLIs, memory, delegated agents, voice and multi-device execution | Product-level overlap for the “one assistant across devices” proposition. Compare behavior and architecture, not marketing language. |
| Microsoft Semantic Kernel Agent Architecture | Stateful agent threads, concurrent agents and orchestration patterns (sequential, concurrent, handoff, group chat and Magentic) | Prior art for agent orchestration APIs; KEI must demonstrate continuity and typed evidence/authority benefits beyond these patterns. |
| Heinrich et al., ICMI 2025, systematic review of multimodal fusion | Review of 50 speech/spatially expressive HCI systems and their fusion methods | Reports that descriptive late fusion is prevalent and reusable/tool-supported approaches are limited. This supports investigation of reusable typed interfaces, not an automatic novelty claim. |
| Spatial computing interface systems (e.g., Vision Pro interaction research) | Combined gaze, gesture and voice for spatial selection and interaction | Multimodal spatial HCI is established; KEI must show persistent task/intent and optical-runtime integration, not merely modality fusion. |

## 3. Candidate distinction to investigate

A defensible research contribution may lie in a **persistent intention graph and evidence-accountable kernel runtime** that connects:
1. the user's continuing intentions and corrections;
2. heterogeneous body and environmental evidence;
3. B/W/T/M/U/P reciprocal state;
4. typed, resource/privacy/temporal/effect-constrained intelligence kernels;
5. modality/device-independent task continuity;
6. interaction compilation across optical, voice, haptic, spatial and conventional endpoints;
7. per-operation authority and provider receipts;
8. independently observed outcomes that update the intent and memory record.

The distinction is not any one box. It is the end-to-end semantics and demonstrable properties of the coupled architecture.

Potential testable claims:
- **C1 — Intent continuity:** the same committed intent remains traceable through input modality and device transitions without losing its scope, source evidence or unresolved state.
- **C2 — Kernel substitutability:** a kernel implementation can be replaced while preserving contract-level task outcomes and authority boundaries.
- **C3 — Evidence-accountable outcome memory:** every durable outcome can be traced to the evidence, hypotheses, plan, policy decision, provider receipt and observation that support it.
- **C4 — Optical/HCI coupling:** the presentation compiler uses live optical/spatial validity and can fall back without losing task continuity.
- **C5 — Locality-aware composition:** graph placement respects freshness, privacy, resource and thermal constraints and makes missing models explicit.

These are research hypotheses. A prior-art review may show that one or more are already established elsewhere.

## 4. Proposed two-level direct proof structure

The v0.20–v0.22 repository contains evidence classes and a staged verification plan, but no explicit canonical object titled “two-level direct experimental proof” was found in the reviewed branch. The following decomposition is therefore **provisional** and should be reconciled with the user's intended two-level formulation before any terminology is frozen.

### Proof-I — Executable architecture and virtual-system proof

Question: Does KEI's formal model and executable reference preserve intent, evidence, composition, authority and outcome invariants under controlled virtual tasks and injected faults?

Required:
- kernel schemas, composition validator and lifecycle implementation;
- intent/task state machine and event-sourced outcome linkage;
- deterministic multimodal event replay with controlled timing/uncertainty;
- multiple virtual devices and provider failures;
- optical/HCI scene state and spatial registration model;
- digital-twin execution with declared physics/solver boundaries;
- matched baseline against v0.22 Sensorium + IIPE/Interaction Compiler + Task Capsule without KEI orchestration;
- ablations for intent graph, memory feedback, kernel contracts, locality placement and optical state feedback.

Primary outcomes: task identity continuity, task-resume correctness, false intent continuation, stale-state rejection, authority violations (target zero), state conflicts/reconciliation, route/placement errors, latency distributions and reproducibility.

A simulation proves behavior of the declared model under its assumptions. It does not prove physical optical, sensor, thermal or neural behavior.

### Proof-II — Direct physical integrated-system proof

Question: Does the architecture retain those properties when real transducers, optical output, compute, devices, human timing and physical uncertainty are present?

Required:
- an instrumented P0/P1 system with identified hardware/firmware/configuration;
- microphone/voice, gaze/eye, gesture/IMU and neural/somatic channels only where acquisition is qualified;
- an actual optical output path measured at the relevant eye-plane/fixture;
- a common calibrated event/trigger system and independent photodetector where required;
- physical device/app provider and at least one cross-device task handoff;
- direct observation of provider effects and recovery after interrupted acknowledgments;
- human interaction only under suitable ethics, consent, privacy and safety review;
- matched conventional baseline and preregistered primary endpoints.

Primary outcomes: task completion and errors, false activation, correction/interruption effort, cross-device resume success, measured latency/uncertainty, optical/spatial registration, power/thermal response, outcome attribution and fault recovery.

Physical measurements must be direct and instrumented. A synthetic BCI signal is an acquisition-chain test, not a user BCI result. A rendered optical scene is not eye-plane photometry. A simulator's completion flag is not a provider-side observed effect.

## 5. Experimental matrix

| Question | Baseline | KEI condition | Falsifier |
|---|---|---|---|
| Does intent persist across modalities? | Restart/reinterpret each modality independently | Shared intent ID and versioned evidence links | No reduction in lost/duplicated intent or correction effort |
| Does device handoff preserve task state? | Reopen app and manually reconstruct context | Task Capsule + intent graph + verified checkpoint | Handoff is no more reliable or takes more effort |
| Do kernels improve replaceability? | Direct, fixed agent/tool chain | Typed kernel contract and graph validation | Additional contracts add cost without reducing integration errors |
| Does outcome memory improve recovery? | Summary-only memory | Decision/receipt/observation attribution | No improvement over summary-only or creates harmful stale memory |
| Does optical state improve HCI? | Fixed notification/display logic | Interaction compiler conditioned on optical/spatial validity | No improvement in task outcome, interruption or stale overlay exposure |
| Does local/remote placement help? | Fixed placement | Resource/privacy/freshness-aware placement | No benefit after network, serialization and energy overhead |
| Does BCI add value? | Voice/gaze/gesture/sEMG task baseline | Baseline plus qualified neural signal | No held-out incremental value after artifact controls |

## 6. Digital-twin and physics-engine requirements

A virtual model must answer a declared engineering question, not produce a visually convincing demo.

- **Blender:** assembly geometry, hinge motion, exploded states, camera/eye/display datums and visual inspection. Render quality is not mechanical or optical validation.
- **OpenUSD:** common scene representation, versioned objects/materials/transforms and exchange across tools.
- **Isaac Sim / Isaac Lab:** sensor/robot/environment tasks, motion, contact, control and scenario-level testing when the relevant hardware/software is available.
- **Dedicated rigid/multibody engine:** mechanical hinge, fit, contact, drop/shock and kinematic analysis with explicit material/constraint model.
- **Optical model:** ray/field/wavefront or waveguide-specific solvers; Blender is not an optical solver.
- **Circuit model:** AFE, power and signal-chain analysis; a software DSP simulation cannot stand in for analogue measurements.
- **Thermal model:** RC/FEM/CFD according to the governing physical process; a single package temperature is not a full spatial thermal map.

The current execution environment has OpenSCAD, CadQuery/OCC, Trimesh, NumPy and SciPy. Blender, Isaac Sim/Lab, MuJoCo, PyBullet, OpenUSD/PXR, ngspice and FreeCAD are not installed in this session. No Blender or Isaac simulation has been run here. Prepare reproducible models/scripts and run only engines that are actually available; do not label a surrogate as Isaac/Blender physics.

## 7. Publication and novelty gate

A paper may claim:
- architecture proposal when definitions and interfaces exist;
- executable reference when source and tests exist;
- simulated result only after a named solver/model was run and artifacts saved;
- bench-measured result only after direct instrument records and calibration lineage exist;
- user result only after approved protocol and participant-level analysis;
- novelty only after comparison and falsification against closest prior art.

Reject claims whose improvement disappears after including sensing, encoding, state, synchronization, network, display, power, calibration, safety, human correction and lifecycle costs.

## 8. Initial source register

- Liu et al., “Always-On Personal Intelligence: A Roadmap Towards Continuing, Self-Evolving Loops,” preprint posted 9 November 2026: https://www.preprints.org/manuscript/202611.0793
- Chen, Schott and Zhong, “TypeGo: An OS Runtime for Embodied Agents,” arXiv:2607.05482 (6 July 2026): https://arxiv.org/abs/2607.05482
- Mei et al., “AIOS: LLM Agent Operating System,” COLM 2025: https://doi.org/10.52202/087201-0412
- Qualixar OS, “A Universal Operating System for AI Agent Orchestration,” arXiv:2604.06392 (7 April 2026): https://arxiv.org/abs/2604.06392
- Heinrich et al., “A Systematic Review of Fusion Methods for the User-Centered Design of Multimodal Interfaces,” ICMI 2025: https://doi.org/10.1145/3716553.3750790
- Microsoft Semantic Kernel, Agent Architecture: https://learn.microsoft.com/en-us/semantic-kernel/frameworks/agent/agent-architecture
- Kulo, self-hosted cross-device personal multi-agent hub: https://github.com/moonoops/Kulo

This is a starting bibliography, not an exhaustive patent or academic prior-art search.
