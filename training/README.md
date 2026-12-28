# ORANTHRA Model Training Workbench

This directory is for reproducible NIRA, IIPE and related engine-training source, experiment manifests and evaluation code.

## Rules

- Read `docs/68_NIRA_IIPE_MODEL_TRAINING_AND_EVALUATION_v0.26.md` and `datasets/catalog_v0.20.json` before preparing a run.
- Audit exact dataset version, license, purpose, consent, participant/session structure and event labels before any download or preprocessing.
- Raw neural, ocular, somatic and other intimate participant data do not belong in Git.
- Create participant/session/task split manifests before windowing. The split audit must fail on leakage.
- Train signal-only baselines before adding context, cross-modal fusion or large models.
- Keep NONE/ABSTAIN and no-intent intervals; report false activations per hour.
- Record exact code commit, environment, dataset hashes, split hash, seed, configuration, metrics, checkpoint hash and exclusions.
- Treat model outputs as hypotheses. They do not authorize or execute device effects.
- Do not use synthetic fixtures as evidence of recognition performance.
- Never commit raw data, participant identifiers, credentials, access tokens or unapproved model weights.

## v0.28 executable workbenches

- IIPE interaction-event model, split audit and trainer: [training/iipe/README.md](iipe/README.md).
- NIRA BIDS EEG/EMG preflight, pinned NEMAR release audit, sEMG window converter, observed-class masking and interaction-eligibility gates: [training/nira/README.md](nira/README.md).
- IIPE architecture: [docs/69_IIPE_REALTIME_INTERACTION_INTELLIGENCE_v0.28.md](../docs/69_IIPE_REALTIME_INTERACTION_INTELLIGENCE_v0.28.md).
- NIRA real-data pipeline and pinned source-release audit: [docs/70_NIRA_REAL_DATA_PIPELINE_AND_DATASET_AUDIT_v0.28.md](../docs/70_NIRA_REAL_DATA_PIPELINE_AND_DATASET_AUDIT_v0.28.md).
- NEMAR release profiles: [datasets/nemar_source_profiles_v0.28.json](../datasets/nemar_source_profiles_v0.28.json).
- ORA-INTERACTION-01 collection protocol: [datasets/ORA_INTERACTION_01_PROTOCOL_v0.1.md](../datasets/ORA_INTERACTION_01_PROTOCOL_v0.1.md).
- v0.28 implementation status and unresolved engineering decisions: [docs/71_V028_ENGINEERING_STATUS_AND_OPEN_DECISIONS.md](../docs/71_V028_ENGINEERING_STATUS_AND_OPEN_DECISIONS.md).

## Initial sequence

1. ML-026-01: dataset/license/event audit.
2. ML-026-02: participant/session split builder and leakage tests.
3. ML-026-03: signal-only baseline.
4. ML-026-04/05: temporal encoder and artifact-control comparison.
5. ML-026-06/07: IIPE fusion, calibration and false-activation gates.
6. ML-026-08: R0/R1 end-to-end serving and offload benchmark.
7. ML-026-09: independent red-team.

No trained weights or actual GPU run are implied by the presence of this workbench. The v0.28 IIPE and NIRA trainers are reference implementations; do not run them until real-data packs, reviewed source-permission manifests and leakage-audited splits exist.
