# ORANTHRA NIRA Training Workbench

This workbench provides a first causal temporal encoder and a reproducible trainer for one physiological modality and one task vocabulary at a time. EEG and sEMG must be configured and trained independently. The model is an event/window decoder, not an unrestricted thought-to-text system and not an authorization engine.

## Current components

- \`bids_audit.py\`: inventories EEG/EMG recordings, sidecars and event TSVs in single-session and session-nested BIDS layouts. It does not read raw samples or compare event timing with hardware triggers.
- \`model.py\`: channel-aware causal dilated temporal encoder, with channel/sample masks, quality conditioning and separate task/abstention heads.
- \`train.py\`: permission-gated trainer over a preprocessed window NPZ, with participant-disjoint or session-forward splits and run provenance.
- \`../iipe/split_audit.py\`: shared sequence/window split leakage auditor.

## Model input

The model receives a completed window:

- \`signal\`: float32 [B,C,T], with one fixed ordered channel map and one declared sampling rate;
- \`channel_mask\`: bool [B,C], indicating which physical channels were present/valid;
- \`sample_mask\`: bool [B,T], indicating valid sample positions;
- \`quality\`: float32 [B,4], with the declared quality vocabulary, initially valid fraction, artifact fraction, normalized SNR and saturation/clipping fraction.

It returns task-class logits, a separate abstention logit, a learned embedding and a valid-window flag. The resident `NIRAInferenceService` owns the model for one declared modality, binds sessions to one calibration/preprocessing revision, validates event-time/clock uncertainty, expiry, replay and input contracts, and emits only uncalibrated shadow assessments. Class zero must be \`NO_CONTROL\`; abstention is not the same as no control. The causal temporal encoder can be used on rolling windows, but this first trainer evaluates completed windows rather than claiming sample-by-sample continuous decoding.

Do not pool EEG and sEMG into one training archive. The current modality ID, ordered channel names, sampling rate, bandpass and preprocessing reference belong in the frozen config and run report.

## Model-ready NPZ contract

Use NumPy arrays compatible with \`allow_pickle=False\`:

- \`window_id\`, \`participant_id\`, \`session_id\`, \`task_id\`, \`stimulus_id\`, \`recording_ref\`: Unicode arrays [N];
- \`window_start_sample\`, \`window_end_sample\`: int64 arrays [N], half-open interval [start,end);
- \`signal\`: float32 [N,C,T];
- \`channel_mask\`: bool [N,C];
- \`sample_mask\`: bool [N,T];
- \`quality\`: float32 [N,4];
- \`class_labels\`: int64 [N], class zero NO_CONTROL, -1 unannotated;
- \`abstain_labels\`: int64 [N], values 0, 1 or -1 unannotated.

The training split TSV uses one row per window and columns \`sequence_id\` (equal to window_id), \`split\`, \`participant_id\`, \`session_id\`, \`task_id\`, \`stimulus_id\`; for \`session_forward\`, include integer \`session_order\`. Split windows before any augmentation or overlapping-window generation. No adjacent windows or repeated stimuli may cross an evaluation partition unless the declared experiment explicitly tests that regime.

The window conversion adapter is dataset-specific and must be added only after the recording format, channel metadata, trigger/event source and label semantics are verified. This workbench deliberately does not manufacture windows from unverified cue order or fill null intervals with NO_CONTROL labels.

## Configuration and invocation

Copy \`config.template.json\`, then replace channel names with the exact ordered labels from the pinned dataset release, fill the exact sample rate and preprocessing lineage, and freeze the task vocabulary. \`NO_CONTROL\` must remain class zero. The config is not a dataset adapter.

    python -m training.nira.bids_audit /secure/data/dataset --require-events --require-channels --label-column trial_type --require-supervised-labels --require-timed-labels --output /secure/audit/bids-report.json

After the file/event audit and a separate signal/annotation/permission review, prepare the NPZ and split manifest, then run:

    python -m training.nira.train --dataset /secure/data/nira_windows.npz --splits /secure/manifests/nira_splits.tsv --config /secure/manifests/nira_config.json --dataset-manifest /secure/manifests/source_permission.json --preprocessing-manifest /secure/manifests/nira_window_conversion_report.json --split-mode participant_disjoint --output-dir /secure/runs/nira-eeg-baseline

The preprocessing manifest is mandatory and must carry the exact output NPZ hash, split-manifest hash and preprocessing_code_sha256. The trainer validates these values before fitting. The source permission record must conform to \`schemas/dataset_source_permission_v1.schema.json\`, explicitly permit \`model_training\`, and have a human-reviewed status. Use \`--commercial-training\` only with explicit commercial-training permission.

## Required comparisons

For EEG, compare task-appropriate conventional baselines (for example CSP/LDA or covariance/Riemannian baselines for paradigms where assumptions apply) against this compact causal temporal encoder. Do not use one paradigm's benchmark to claim performance on another.

For sEMG, compare temporal/signal-feature baselines and compact sequence models; silent-articulation labels are neuromotor targets, not imagined-speech EEG targets.

Report participant-held-out and future-session performance separately. Required follow-up metrics include event-level precision/recall, false activations/hour over actual NO_CONTROL exposure, abstention risk-coverage, NLL/Brier/calibration, per-participant results, latency and energy. The trainer's window accuracy/macro-F1 are diagnostic only.

## Evidence boundary

No participant model weights, real-data performance, clinical efficacy or hardware acquisition performance are claimed. Dataset file presence is not permission. A valid event TSV is not proof that events align to physical triggers. The first NIRA release gate requires exact dataset/version/license review, signal-unit/reference audit, event timing verification, leakage-safe splits and reproducible baseline reports.


## Compute-puck resident inference service

The canonical runtime is \`src/oranthra/nira/runtime.py\`. Create one service per loaded modality/checkpoint, then create a session bound to its current calibration reference. The service keeps the model resident on the selected local device and accepts a completed, preprocessed signal window from the protected acquisition store.

The service refuses a window when its modality, ordered channel names, sample rate, preprocessing revision or calibration reference differs from the resident model/session. It also refuses windows with clock uncertainty above the configured budget, non-final event-time intervals, future/pre-session timestamps, expiry, stale age, out-of-order sequence, duplicate identity, invalid quality, missing channels/samples or non-finite samples.

A successful result contains class scores and an abstention score explicitly marked \`uncalibrated\`, \`shadow_only\` and \`authority=none\`. It retains the source clock domain/epoch, clock mapping, calibration, preprocessing and provenance references. It does not publish COMMAND or ACTIVATION evidence and cannot authorize an operation.

Example construction in an application adapter:

    service = NIRAInferenceService(
        model=loaded_model,
        model_id="oranthra.nira.eeg",
        model_version="0.1.0",
        checkpoint_sha256=checkpoint_sha256,
        device="cuda",
    )
    service.create_session(
        session_id=session_id,
        calibration_ref=calibration_ref,
        started_at_ns=monotonic_now_ns,
    )

The acquisition adapter remains responsible for validating the analog front end, sample counters, physical units, channel montage, anti-aliasing, clock mapping and signal preprocessing before it constructs a window. This service validates the declared software contract; it does not certify sensor hardware or clinical safety.

Focused tests are in \`tests/test_nira_runtime.py\`. They are source-level regression definitions until the repository runner executes them.


## NIRA runtime-to-IIPE integration

The compute-puck resident service is implemented in \`src/oranthra/nira/runtime.py\` and exported from \`oranthra.nira\`. The training workbench's \`runtime.py\` is an import path, not a second implementation.

Each accepted NIRA window yields an uncalibrated task assessment plus its embedding, quality vector, candidate/window/stream identity, source clock domain/epoch, clock mapping, calibration, preprocessing and provenance references. The event-time uncertainty interval must be closed before inference; session and stream order is enforced.

The canonical NIRA-to-IIPE bridge is \`src/oranthra/iipe/nira_adapter.py\`. It requires a separately versioned projected feature vector and feature mask of the IIPE model's exact input dimension. It emits only \`neural_evidence\`; it cannot emit command, target or activation roles. The feature projector and its output dimension remain explicit research decisions and must be evaluated rather than hidden behind padding/truncation.

Runtime tests are defined in \`tests/test_nira_runtime.py\` and \`tests/test_nira_iipe_adapter.py\`. Passing status is not claimed until a functioning CI runner executes them.
