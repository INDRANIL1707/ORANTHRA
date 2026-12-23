# ORANTHRA

ORANTHRA is a research and engineering programme for a heterogeneous human–computer interaction and computing environment. Its long-term direction combines optical spatial interaction, multimodal HCI, neural/neuromotor sensing, an information-processing substrate and a vendor-independent device/runtime ecosystem.

## Current hardware release

**HAA-0.2 — Hardware Architecture and Experiment Baseline** is the physical hardware and hardware-interface workstream. It is separate from the software/runtime lineage and from the independent RDC/ARC computational-substrate programme.

Start here: hardware/HAA-0.2/README.md.

## HAA-0.2 architecture

- H1 Neural Acquisition Engine: EEG/EOG/sEMG electrodes, low-noise AFE, ADC, clocking, contact/quality monitoring and acquisition transport.
- BCI Engine: separate closed-loop inference and feedback system. It emits calibrated intent hypotheses with a mandatory NONE/ABSTAIN state; it does not issue direct hardware commands.
- H2 Optical Engine: microdisplay/source, collimation, in-coupler, waveguide, one-/two-dimensional pupil expansion, out-coupler, eye-box, calibration and local display timing.
- H3/H4 HCI Engines: eye tracking, environmental perception, IMU, voice/audio, gesture, touch and haptics.
- H5 IPP: proposed temporally aware stream-processing, DMA, association, bounded buffering and dispatch architecture.
- H6 Heterogeneous Compute: CPU/GPU/NPU/DSP and intelligence runtime.
- H7 OCSF: logical connectivity, time, QoS, identity, security and recovery fabric over established physical interfaces.
- H8 External Device Fabric: phones, PCs, workstations, peripherals and authorized external devices.

## Architecture invariants

1. Optical stabilization remains local and deterministic; it does not depend on a wireless round trip or neural inference.
2. Neural acquisition and BCI inference are different engineering systems.
3. A non-neural multimodal baseline is tested before attributing value to scalp EEG.
4. OCSF is a logical layer over standard buses and radios, not a proprietary physical bus.
5. IPP is a software/FPGA research hypothesis. Custom silicon is gated on measured workload advantage.
6. Model confidence is not authorization; policy and consequence-sensitive confirmation remain independent.
7. Simulation, rendering, bench measurement, human recording and product qualification are distinct evidence classes.

HAA-0.2 is an architecture and experiment package. It does not claim a fabricated waveguide, neural PCB, integrated eyewear, FPGA implementation, custom silicon, measured product power/thermal envelope or clinical BCI.


## Software/runtime integration history (v0.19–v0.21)

## Baseline and provenance

- Integration base: `development/v0.7.6-aie` at `fb3b8775780726e69d41d07853239e69bb9678cf5c1eb77507e354b034085f67`.
- Local reference baseline retained separately: v0.12.0 source ZIP SHA-256 `e674ec24bc952b8d04f28e50446f211f2c09d24aa98a6761fb721fceb536e1f9`.
- Local re-import bundle SHA-256 `7eca22537b2b8d08997199d99325c171ab3e1ee4855bf5dd6525d3ed3f4bc18c`; local snapshot commit `5ee8ff19da42d7b2d9f9bb6cc47026cf75b8fb5`.
- Node files are reused by their exact existing Git blob IDs; this integration commit does not manually rewrite their contents. `README.md`, integration notes, manifest and whole-tree CI are newly authored.

## Included nodes

- **AIE DSP** — `agentic/v0.12.0-aie-dsp-completion` at `aa9bbe605b91e6645c946efa9c717d0fc96bfe3ba6d2912d0e68f48135153672`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/5); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50660569779).
- **GIE/CIE** — `agentic/v0.13.0-gie-cie-adapters` at `91514b2ca9e66d63f1a2cd9aa9077abd14e1f382ecf646eb29f1b5ab5ddd4c7f`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/7); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50662599164).
- **SIE/OIS** — `agentic/v0.14.0-sie-ois-spatial-foundation` at `fb312bd5316f01f6adbf8aa2c1e2a48c987029c07e925a56cc764bbf08def6b8`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/8); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50662991795).
- **ODE** — `agentic/v0.15.0-ode-grating-feasibility` at `a269f659c06189e4932a4fab0f01da26b05674b11645ff0201709321157f801e`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/10); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50671700897).
- **IIPE/NIRA** — `agentic/v0.16.0-iipe-nira-evaluation` at `b3526d870c4575f3dc7b58e9e2676262d8cac2d33b93cd28d5ab12d65e665f93`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/11); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50671972295).
- **CFR/KSOI/Federation** — `agentic/v0.17.0-cfr-ksoi-federation` at `26f302ffcba31ad21f5334913a658bf34ed20112f7f2bf10df1b5a9ae66e065a`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/12); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50672257347).
- **RDC/INT** — `agentic/v0.18.0-rdc-int-conformance` at `5cb0d12d184041061d02d7019ae57adfaf8af23b2d302fff67fcffa1fe2bfc1c`; [individual review](https://github.com/INDRANIL1707/ORANTHRA/pull/14); [passing node CI](https://github.com/INDRANIL1707/ORANTHRA/actions/runs/50672494226).

## Full-tree validation

The integration workflow runs `python -m compileall -q src tests` and `PYTHONPATH=src python -m pytest -q` across all included node tests in the combined tree on Python 3.10–3.13. The node-specific green CI runs are useful component evidence, but only this composite workflow tests the merged tree. It does not run physical devices, GPU workloads, an RCWA/FDTD solver, or trained model evaluation.

## Functional and safety boundaries

- AIE, GIE/CIE, SIE/OIS, ODE, IIPE/NIRA, CFR/KSOI/Federation and RDC/INT are CPU reference contracts.
- Audio VAD is an untrained energy baseline; resampling is linear interpolation.
- Optical screening is scalar; the manifest has no pinned wave-optics solver result.
- IIPE returns a hypothesis only; CFR authorization remains a separate step.
- CFR provider delivery is at-least-once; external idempotency/reconciliation remains necessary.
- Federation identity verification is an input from a host trust adapter, not cryptographic verification implemented here.
- Virtual-bus percentiles are simulated, not hardware timing.

## Release gates

1. Review combined CI before accepting this branch.
2. Resolve the existing Apache-2.0 versus proprietary/research metadata inconsistency before broad merge.
3. Keep `main` unchanged until explicit review/merge approval.
4. Preserve local v0.12.0 ZIP, Git bundle and wheel; the archive and bundle are independent recoverability copies and the bundle has imported-archive ancestry, not upstream ancestry.


## ORANTHRA v0.20 research and engineering

See docs/ORANTHRA_V020_README.md for the RHWCC system architecture, neural/somatic reconstruction, optical/spatial engine, federated OS/connectivity, product ecosystem, dataset atlas, papers, agent prompts and test instructions. This release is additive to the v0.19 joined baseline. No trained model or hardware validation is claimed.


## ORANTHRA v0.21 — calibration and RDC organisation integration

The current umbrella review branch adds a reference-only RHWCC↔RDC organisation bridge, constitution-constrained supervisor-review proposals, CAL-C0–C5 evidence separation from CMD-C0–C3 authority, and a calibration governance chain:

- `src/oranthra/calibration_graph.py`: immutable calibration records, fingerprints, explicit dependency DAG, validity intervals and selective invalidation.
- `src/oranthra/calibration_journal.py`: durable status-transition events in CFR's hash-chained journal, with identity validation and idempotent restart replay.
- `src/oranthra/calibration_use.py`: consumer-specific required CAL levels and **per-level** evidence-class policies; a valid target requires valid ancestors and approved evidence for each level.
- Schemas and regression tests are under `schemas/` and `tests/`; design/acceptance notes are docs 55–60.

A calibration assessment or accepted calibration-use decision is not a command authorization, instrument attestation or proof of physical truth. The current v0.21 code/tests are submitted but not reproduced in this session. GitHub Actions runner-startup failures are tracked in [issue #24](https://github.com/INDRANIL1707/ORANTHRA/issues/24); recent jobs have failed before exposing executable steps or logs. Review the exact state in [PR #20](https://github.com/INDRANIL1707/ORANTHRA/pull/20). Keep hardware L0/L1/L2 locks open until calibrated P0 bench evidence supports numeric requirements and component selection.


## ORANTHRA v0.24 — reality-driven HCI and OS intent runtime

The OS-layer review now adds a reference intent/experience path on top of the v0.22 Sensorium ingress and command authority boundary. This is a user-space reference, not a bootable OS or production security boundary; the PR remains open and unmerged.

- **Architecture:** [Reality-driven HCI and intent runtime](docs/62_REALITY_DRIVEN_HCI_AND_INTENT_RUNTIME_v0.24.md)
- **Research and acceptance register:** [OS-layer research register](docs/63_OS_LAYER_RESEARCH_AND_ACCEPTANCE_REGISTER_v0.24.md)
- **Implementation:** \`src/oranthra/intent_runtime.py\`
- **Contracts:** \`schemas/os_intent_evidence_v1.schema.json\`, \`schemas/os_intent_hypothesis_v1.schema.json\`, \`schemas/os_intent_assessment_v1.schema.json\`, \`schemas/os_spatial_target_v1.schema.json\`, and \`schemas/os_experience_state_v1.schema.json\`
- **Tests/example:** \`tests/test_intent_runtime.py\`, \`tests/test_os_contract_schemas.py\`, and \`examples/intent_runtime_minimal.py\`

The interaction-facing model communicates, clarifies and previews; kernelized intelligence plans and proposes candidate operations. Both cross the OS semantic boundary. Evidence is role-, quality-, freshness-, uncertainty- and provenance-aware. Gaze is not automatically activation; neural evidence is not a command; competing target/action hypotheses require disambiguation; \`ready_for_authority\` is not permission. The experience state distinguishes intent, authority, dispatch, verification and unknown side-effect outcomes.

**Local evidence:** 31 focused tests passed; compileall passed; the five new v1 JSON Schemas were validated locally against Draft 2020-12. The repository’s existing event/command schemas were also retrieved and checked for valid JSON. No hosted Actions run, real-device test, human-participant study, physical timing result, or product-safety qualification is claimed by this increment. Follow the research register for staged acceptance gates.


## ORANTHRA v0.25 — intent-to-command handoff

This OS-layer node adds a narrow handoff from v0.24's evidence-backed assessment into the existing \`os.command.v1\` request contract. It is intentionally **not** an authority or execution implementation.

- **Design and acceptance criteria:** [Intent-to-command handoff v0.25](docs/64_OS_INTENT_TO_COMMAND_HANDOFF_v0.25.md)
- **Bridge:** \`src/oranthra/intent_command_bridge.py\`
- **Reviewed operation/capability/risk mapping:** \`schemas/os_operation_binding_v1.schema.json\`
- **Tests:** \`tests/test_intent_command_bridge.py\` and the extended \`tests/test_os_contract_schemas.py\`
- **Synthetic example:** \`examples/intent_command_handoff.py\`

The bridge re-assesses current evidence across all provided candidates, refuses unknown operations, obtains capability/risk only from a deployment-owned binding, preserves evidence/event/provenance references, carries the semantic target separately from the selected execution device, and limits request expiry to the shortest evidence validity/age bound and configured request TTL. It produces only a \`CommandRequest\`; the existing \`CommandAuthority\` must still evaluate grants, provider trust, target scope, locality, risk and confirmation. No provider or physical effect is executed.

**Validation status for this node:** focused tests are authored but have not been independently executed in this tool session. The manual conformance workflow is defined but not dispatched because the included hosted compute allowance has been reported exhausted. No hosted CI pass is claimed. This remains a user-space reference node; durable side-effect reconciliation, authenticated IPC, provider-side permit verification and physical/user-study validation remain future gates.


## Legacy semantic continuity — NEXUS lineage to ORANTHRA

The current review also records a source-grounded continuity audit against the [legacy NEXUS OS architecture at a pinned commit](https://github.com/INDRANIL1707/NEXUS/blob/24f245aa56cec6fbaf17709f3a98fa45fa8d5bb9/nexus-os/NEXUS_OS_README.md). This is historical lineage, not a second active programme.

- **Register:** [Legacy OS semantic continuity register v0.1](docs/65_LEGACY_OS_SEMANTIC_CONTINUITY_REGISTER_v0.1.md)
- The earlier Intent IR explicitly includes \`verb\`, a \`targets\` list, \`parameters\`, \`context_refs\`, \`confidence\`, \`urgency\`, \`reversibility\` and \`evidence\`.
- Current v0.24/v0.25 runtime contracts do **not** yet fully preserve all of these: especially multi-target intent, explicit context refs, urgency and reversibility. These are documented as compatibility gates, not silently treated as implemented.
- The legacy architecture's provider-independent capability graph, workload-aware compute fabric, structured user-controlled memory, terminal-independent state and staged app-compatibility ladder remain design constraints for future OS-layer nodes.
- The next contract-expansion node must use the exact additional archive references when available, add round-trip fixtures and explicit field-loss reporting, and keep model proposal confidence separate from per-modality evidence quality and policy authority.
