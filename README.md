# ORANTHRA — combined node integration candidate v0.19.0

This branch combines the currently validated remote node increments into one tree for cross-node compilation and regression testing. It is a validation/review candidate, not a claim that the local v0.12.0 archive ancestry fast-forwards into upstream history.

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
