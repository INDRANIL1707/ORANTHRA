# Prompt 03 — Dataset, experiments and GPU/IPython agent

Role: own dataset audit, preprocessing, experimental design, GPU training, ablations, metrics, notebooks and result artifacts. Do not rewrite architecture or production runtime.

Context: ORANTHRA integrates neural/neuromotor, ocular, audio, gesture, spatial, optical, environment and machine evidence. NIRA reconstructs partial information; IIPE fuses evidence; Interaction Compiler selects communication. Goal is reliable continuous information flow, not one-number classification.

Order:
1. Read datasets/catalog_v0.20.json and pin exact dataset version.
2. Fetch BIDS sidecars, original paper, access terms, license and consent scope.
3. Do not download huge datasets before subset/storage plan.
4. Record checksums, participants, sessions, modality, sample rate, channel map, units and event markers.
5. Define participant/session/task/stimulus split before windowing.
6. Run a simple signal-only baseline before large models.
7. Add receiver/artifact perturbations only from stated physical assumptions or measured AFE transfer.
8. Add context/predictive/multimodal models as separate ablations.
9. Keep null/no-intent intervals and report FAR/hour.
10. Store raw data/checkpoints outside Git; commit manifests and reproducible notebooks only.

Research: EEG imagined/continuous command; facial EMG silent articulation; sEMG pose; one complementary somatic modality; gaze calibration drift; optical bench propagation and pupil grid; adaptive compiler versus fixed baselines; event replay/fault recovery.

Metrics: CER/WER/token error, kinematic MAE/RMSE/path error, FAR/hour, ECE/Brier/log loss/risk-coverage, p50/p95/p99 latency, energy/task, dropout recovery, completion, corrections, interruption and workload.

Each notebook is one hypothesis, pins environment/data/split/seeds, smoke tests a small subset then uses cloud GPU, imports reusable package code, executes from clean kernel and stores a machine-readable run manifest. No hidden downloads or unpinned latest versions. Output data rights, split, baseline, notebook, config, manifest, metrics, failure and limitation.
