# IIPE/NIRA causal inference and evaluation baseline — v0.16.0

## Scope
This software increment supplies a transparent, deterministic reference for multimodal hypothesis scoring (IIPE), causal CTC greedy collapse (NIRA), dataset-permission gates, participant-group split audits, calibration/coverage metrics, and abstention curves. It is not a trained model, speech recognizer, production data pipeline, or authorization system.

## IIPE hypothesis contract
Each modality submits a calibrated record with source/modality identity, logits, timestamp, timestamp uncertainty, clock-domain declaration, calibration version, and reliability. Evidence is combined only when class vocabularies match, evidence identities are unique, time uncertainty span is within the configured window, and enough modalities are present. Reliability-weighted softmax probabilities are averaged using a configurable temperature.

A hypothesis is accepted only if its top probability, top-vs-runner-up margin, and normalized entropy pass explicit thresholds. Otherwise the decision is abstained. Insufficient support, temporal mismatch, class mismatch, duplicate evidence and zero reliability have explicit statuses. The output is a hypothesis only; it is not an instruction commitment or authorization.

## NIRA CTC reference
The greedy CTC decoder collapses repeated adjacent raw labels and removes blank labels, while retaining cross-chunk previous-token state and absolute frame indices. Snapshot/restore preserves causal decoding state. Token error rate is normalized edit distance. This is a decoder/metric reference, not neural acoustic inference.

## Evaluation/data gates
`DatasetProvenance.require_eligible(purpose)` requires a verified permission reference and an explicitly allowed purpose. Participant-group disjointness is checked across train, validation and test. Evaluation reports coverage, selective accuracy, multiclass Brier score, expected calibration error and a threshold-based risk/coverage curve. Keep final participant groups held out; tune thresholds only on the development/validation split.

## Reproducibility
`notebooks/08_iipe_nira_evaluation_smoke.ipynb` uses only synthetic logits and CTC frame labels. Regression tests cover support and temporal abstention, class alignment, duplicate evidence, stream-safe CTC collapse, snapshot/restore, group leakage, permission checks and evaluation metrics.

## Limits / next experiments
No training, data ingestion, multimodal encoder, participant-held-out run or real ASR corpus is included. Next steps are to pin dataset provenance/permissions, create subject-held-out splits, compare per-modality and late-fusion baselines, measure calibration/coverage risk on validation, lock the decision thresholds, then report final held-out metrics with confidence intervals. Do not use synthetic tests as evidence of real-world recognition accuracy.


## Fusion edge-case corrections
The minimum-support gate counts distinct modality names, not simply multiple sources from one modality. The reported fused event-time uncertainty is expanded around the reliability-weighted timestamp to cover the full earliest/latest uncertainty interval, rather than assuming the weighted timestamp is the interval midpoint.
