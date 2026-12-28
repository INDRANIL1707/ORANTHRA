# ORANTHRA IIPE Training Workbench

This package contains the first trainable, causal interaction-event baseline. It consumes fixed-dimensional features emitted by versioned modality adapters. It is not a raw EEG/EMG model and it does not perform OS authorization.

## Model semantics

- Intent class index 0 is reserved for NO_INTENT.
- Target class index 0 is reserved for NO_TARGET.
- ABSTAIN is a separate binary head.
- A label value of -1 means unannotated/ignored, not a negative example.
- Invalid event steps preserve recurrent state and are excluded from supervised loss.
- Input events must already be causally ordered and carry a registered source-type ID (not a raw device UUID), event-type, evidence role, quality, time, feature-schema revision and provenance. Every source adapter projects into the same configured feature dimension; source identity remains explicit.
- Calibration is performed after training on a distinct calibration partition; this baseline does not claim calibrated probabilities.

The reference model is a GRUCell event encoder with separate intent, target, interaction-state and abstention heads. The model receives both feature values and their per-dimension boolean mask; an unobserved value is not equivalent to a measured zero. A causal TCN and causal Transformer/state-space challenger should be evaluated on the same split and compute budget before the architecture is changed.

## Model-ready NPZ contract

A single NumPy NPZ archive contains one complete interaction sequence per leading row. Use allow_pickle=False-compatible arrays only.

Required keys:
- sequence_id, participant_id, session_id, task_id, candidate_id, stimulus_id: Unicode string arrays of length N;
- candidate_ids, event_ids: Unicode [N,T], retaining stable candidate and event identities for every actual event; padding slots use empty strings;
- session_order is stored in the split TSV for the session-forward regime;
- features: float32 [N,T,F];
- feature_mask: bool [N,T,F], preserving feature-level missingness independently of event validity;
- source_ids, event_type_ids, role_ids: int64 [N,T];
- clock_domains, clock_epochs, calibration_refs, provenance_refs, feature_schema_ids, annotation_refs, privacy_classes: Unicode [N,T];
- event_time_ns, timestamp_uncertainty_ns, valid_until_ns: int64 [N,T]; (valid_until=-1 means no declared expiry)
- quality: float32 [N,T,5];
- time_features: float32 [N,T,3];
- valid_mask: bool [N,T];
- intent_labels, target_labels, state_labels: int64 [N,T], with -1 for unannotated positions;
- abstain_labels: int64 [N,T], values 0/1 and -1 for unannotated positions.

Rows are padded to a common T. Padding has valid_mask=false and label=-1. Do not repeat a sequence across rows to create windows before splitting. Do not fit normalization, vocabulary, imputation or feature selection on validation/test data.

Suggested quality dimensions are valid_fraction, artifact_fraction, SNR-normalized, freshness and clock-uncertainty-normalized. The exact feature and vocabulary mapping is versioned in the dataset manifest.

Time dimensions emitted by the v0.1 packer are log1p(delta_seconds), log1p(timestamp_uncertainty_seconds), and log1p(sequence_elapsed_seconds). They derive from capture time and causal sequence history, never packet arrival or future events.

## Event conversion and split audit

The event contract is defined by schemas/iipe_training_event_v1.schema.json. Convert permission-reviewed adapter event JSONL plus a sequence-level split TSV into the NPZ pack:

    python -m training.iipe.pack_sequences --events /secure/data/adapter_events.jsonl --splits /secure/manifests/splits.tsv --config /secure/manifests/iipe_config.json --output /secure/data/iipe_features.npz --report /secure/manifests/iipe_pack_report.json --split-mode participant_disjoint

The packer preserves event IDs, candidate IDs, source clock domains/epochs, capture timestamps and uncertainty, event expiry, feature-schema revisions, calibration/provenance references, privacy class and annotation references in the NPZ alongside model tensors. It reports sequence-index gaps explicitly; it never fabricates missing events. It fails on inconsistent participant/session/task/candidate/stimulus metadata, unknown vocabulary values, mixed feature-schema revisions for one source type, non-causal event order, event expiry that does not cover the event-time uncertainty interval, and feature-mask shape errors. A single source type must use one registered feature schema and adapter projection in a given pack.

Create a TSV with one row per sequence and columns:
sequence_id, split, participant_id, session_id, task_id, candidate_id, stimulus_id.
The sequence and participant/session/task/candidate/stimulus fields must exactly match the NPZ. One sequence may contain only one candidate; create a new sequence ID for each new candidate even when it belongs to the same participant/session. For session_forward also include session_order.

Run before windowing:

    python -m training.iipe.split_audit splits.tsv --mode participant_disjoint
    python -m training.iipe.split_audit splits.tsv --mode session_forward

Add --stimulus-disjoint only for an experiment whose declared claim requires held-out stimuli/scenario templates.

## Training

The canonical model implementation is src/oranthra/iipe/model.py; training/iipe/model.py is an import shim. Training is permitted only after:
1. exact dataset version, source, licence and purpose permission are pinned;
2. raw/event/feature provenance and annotation integrity are audited;
3. sequence splits are created and the split audit passes;
4. vocabularies and feature normalizers are fit on training data only;
5. no-intent and abstention examples are verified against protocol ground truth.

A reproducible trainer is provided in training/iipe/train.py. Example invocation:

    python -m training.iipe.train --dataset /secure/data/iipe_features.npz --splits /secure/manifests/splits.tsv --config /secure/manifests/iipe_config.json --dataset-manifest /secure/manifests/source_permission.json --preprocessing-manifest /secure/manifests/iipe_pack_report.json --split-mode participant_disjoint --output-dir /secure/runs/iipe-baseline

The preprocessing manifest is mandatory. It must contain the exact output NPZ hash, the same split-manifest hash, a preprocessing_code_sha256 and (for IIPE event packs) the frozen config hash. The trainer validates all of them before fitting. The source_permission.json file must conform to schemas/dataset_source_permission_v1.schema.json and identify dataset_id, version, license_ref, permission_ref, permitted_purposes including model_training, and permission_status="reviewed_for_training". Its exact bytes are hashed into the model run manifest. Add --commercial-training only when commercial training is explicitly permitted in that record. This is an explicit human review gate, not an automated legal determination.

Use config.example.json as a structural template and replace every vocabulary placeholder with a frozen, versioned mapping. Class zero is NO_INTENT for the intent head and NO_TARGET for the target head. The source-permission example is deliberately pending and is rejected by the trainer until a real review is recorded.

The NPZ archive must use the arrays listed above, and its sequence IDs/participant/session/task metadata must exactly match the TSV. The trainer writes a checkpoint, diagnostic metrics report and model_training_run_manifest_v1-compatible provenance record. It reports fixed-vocabulary confusion matrices, per-class precision/recall/F1 and macro metrics over classes with ground-truth support for intent, target, interaction-state and abstention heads. Loss components are weighted by their labelled-event counts. These are diagnostics only; they do not satisfy calibration, false-activation/hour, risk-coverage, user-study or model-promotion gates. Do not invent placeholder labels or report random-weight outputs as model performance.

## Evaluation required before shadow deployment

Report intent/target/state confusion matrices, event-level precision/recall/F1, false activations per hour using actual NO_INTENT exposure, abstention coverage and risk-coverage, NLL, Brier score, reliability diagrams, cross-session and participant-held-out results, p50/p95/p99 end-to-end latency, energy and memory. Model accuracy alone is insufficient.

No trained weights, participant data, or performance claims are included in this repository.


## Live shadow inference and OS handoff

The canonical runtime implementations live under src/oranthra/iipe and src/oranthra/nira; the training/ modules are import paths plus dataset/training utilities.

- IIPEStreamingService performs event-time ordered inference with monotonic watermarks, bounded queues, replay detection, uncertainty/expiry rejection, candidate-scoped evidence history and transactional hidden-state updates.
- IIPEIntentHypothesisAdapter serializes an assessment into os.intent-hypothesis.v1. It fixes risk to unclassified, sets empty parameters, and never emits a command request or permit. Because scores are uncalibrated, mapped non-NO_INTENT outputs remain needs_disambiguation.
- The hypothesis is not IntentEvidence and is not sufficient for IntentCommandBridge. Independent command, target and direct activation evidence must still be collected and rechecked by IntentArbiter; only the OS authority path may consider command construction and authorization.

Run focused tests from the repository root:

    PYTHONPATH=src:. python -m pytest -q tests/test_iipe_stream_model.py tests/test_iipe_streaming.py tests/test_iipe_hypothesis.py tests/test_iipe_sequence_packer.py


## NIRA-to-IIPE evidence adaptation

The canonical bridge is \`src/oranthra/iipe/nira_adapter.py\`. It wraps a NIRA shadow assessment as an IIPE input event with the fixed evidence role \`neural_evidence\`. It does not publish \`command\`, \`target\` or \`activation\`, and it cannot authorize an action.

The bridge accepts an explicit \`projected_features\` vector and \`feature_mask\`. That vector must come from a versioned, tested NIRA-to-common-IIPE projection with exactly the configured IIPE feature dimension. The bridge rejects a dimension mismatch; it does not pad, truncate, or silently reinterpret NIRA class probabilities as common features.

The emitted event retains candidate ID, source clock domain/epoch, clock mapping, timestamp uncertainty, calibration, preprocessing feature-schema ID, provenance, acquisition quality and expiry. IIPE can then evaluate how neural/somatic evidence changes its interaction hypothesis while retaining its source and epistemic role.

A NIRA class prediction is not an OS intent. The separate OS interaction evidence path must still obtain a semantically grounded command, a calibrated spatial target and explicit activation input under its own policy. Neural evidence alone is insufficient to construct a command request.


## OS-side hypothesis inbox

\`ORANTHRAOSRuntime.submit_intent_hypothesis\` accepts the v1 mapping and stores it in a dedicated bounded, expiring \`IntentHypothesisStore\`. The inbox detects duplicate IDs and content conflicts, and can return active proposals by candidate for UI/context presentation.

This inbox is separate from \`MultimodalInteractionCoordinator\`, \`IntentArbiter\` and \`IntentCommandBridge\`. An accepted inbox item is not an evidence event and does not populate the evidence registry. The OS interaction assessment therefore remains incomplete/abstained until independently sourced command, target and direct activation evidence arrive. The command bridge continues to re-read and validate that evidence under its own policy.

The OS inbox stores only the semantic proposal and references. It does not grant a capability, create a permit, invoke a provider or mutate canonical world state.


## Compute-puck composition root

The canonical composition path is \`src/oranthra/iipe/pipeline.py\`, exported as \`ORANTHRAInteractionPipeline\`.

At session creation, the pipeline binds each NIRA modality to its own calibration reference and initializes IIPE's persistent state. On each NIRA window it:
1. validates the window through the resident modality-specific NIRA service;
2. obtains the NIRA embedding and acquisition provenance;
3. applies the configured modality-specific projector;
4. converts the result to a typed \`neural_evidence\` event;
5. ingests the event into IIPE;
6. advances the IIPE event-time watermark;
7. maps resulting assessments to the canonical OS \`IntentHypothesis\` and optionally submits them to the OS hypothesis inbox.

The default \`IdentityNIRAEmbeddingProjector\` is permitted only when the NIRA embedding dimension exactly equals IIPE's input feature dimension. A learned projector must implement the same explicit feature-dimension, feature-schema and projection-reference contract. No class-label probabilities are silently reinterpreted as intent.

Projection failures are held in a bounded retry queue. IIPE backpressure also retains the already accepted NIRA assessment. A watermark cannot advance past a pending NIRA assessment whose uncertainty interval is closed; earlier events can be drained first, then the projection retried. This prevents a backpressured event from being silently skipped as late evidence.

\`ORANTHRAInteractionPipeline\` has no execution method. Its OS sink contract is only \`submit_intent_hypothesis\`; command/target/activation evidence and the separate OS authority path remain mandatory.


## Paired non-neural multimodal baseline

To measure whether EEG/sEMG adds value beyond the non-neural interaction fabric, prepare a paired non-neural dataset from the same event pack and the same split manifest:

    python -m training.iipe.ablate_sources \
      --dataset /secure/data/iipe_all_modalities.npz \
      --config /secure/manifests/iipe_config.json \
      --splits /secure/manifests/iipe_splits.tsv \
      --drop-source nira_eeg \
      --drop-source nira_semg \
      --split-mode participant_disjoint \
      --output /secure/data/iipe_non_neural.npz \
      --report /secure/manifests/iipe_non_neural_ablation.json

Only list neural sources that are present in the frozen vocabulary and the source pack. If the study uses EEG only, remove only \`nira_eeg\`; if the corpus also contains a separately trained sEMG track represented as an IIPE source, remove \`nira_semg\` as well.

The ablation tool preserves the same sequence IDs, candidate IDs, participant/session/task/stimulus metadata and original TSV split assignment. It removes only registered source events, recomputes time deltas/elapsed time over the retained events, preserves invalid-but-present non-neural events and their validity masks, and reports label coverage per split. It fails if a sequence loses all non-neural events, if a candidate is duplicated across sequence IDs, if the split manifest differs, or if any train/validation/test split loses all usable intent labels.

Train the full and ablated packs with the same model configuration, random seed, training budget, validation procedure and split manifest. Use distinct model IDs and preserve both training run manifests. The model architecture and vocabulary dimensions remain the same; removed NIRA source embeddings are simply unused in the baseline run.

Example paired runs:

    python -m training.iipe.train --dataset /secure/data/iipe_all_modalities.npz --splits /secure/manifests/iipe_splits.tsv --config /secure/manifests/iipe_config.json --dataset-manifest /secure/manifests/source_permission.json --preprocessing-manifest /secure/manifests/iipe_pack_report.json --seed 41 --model-id oranthra.iipe.multimodal_with_neural --output-dir /secure/runs/iipe-with-neural

    python -m training.iipe.train --dataset /secure/data/iipe_non_neural.npz --splits /secure/manifests/iipe_splits.tsv --config /secure/manifests/iipe_config.json --dataset-manifest /secure/manifests/source_permission.json --preprocessing-manifest /secure/manifests/iipe_non_neural_ablation.json --seed 41 --model-id oranthra.iipe.non_neural_multimodal --output-dir /secure/runs/iipe-non-neural

Compare participant-level and task-level outcomes, not just pooled event accuracy. Report the retained label counts and no-intent exposure in both arms. The current trainer does not estimate false activations/hour or calibrated risk-coverage; those require the protocol's timed no-intent intervals, a separate calibration partition and the evaluation gate described in the architecture paper.


## Paired-run comparison gate

After both training runs finish, compare them with:

    python -m training.iipe.compare_paired_runs \
      --with-neural-report /secure/runs/iipe-with-neural/metrics_report.json \
      --with-neural-manifest /secure/runs/iipe-with-neural/model_training_run_manifest.json \
      --non-neural-report /secure/runs/iipe-non-neural/metrics_report.json \
      --non-neural-manifest /secure/runs/iipe-non-neural/model_training_run_manifest.json \
      --output /secure/runs/paired-comparison.json

The comparison refuses to compute deltas unless the exact source dataset/permission lineage, split hash, architecture/config, vocabulary, training code, random seed, environment, split counts and labelled test-event counts match. Training-data hashes and checkpoint hashes must differ.

The resulting report gives test accuracy and supported-class macro precision/recall/F1 deltas for intent, target, interaction-state and abstention. It is a diagnostic gate only: participant-level confidence intervals, paired bootstrap/permutation analysis, false activations/hour and calibrated risk–coverage still require a dedicated human-data evaluation programme.
