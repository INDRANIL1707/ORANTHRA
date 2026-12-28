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


## Pinned NEMAR release profiles

Two source-specific profiles are maintained in datasets/nemar_source_profiles_v0.28.json:

### EEG — nm001812 v1.0.2

The exact BIDS tree contains 15 continuous 500 Hz recordings, each with 64 EEG channels and 3 MISC channels. It has no per-trial events.tsv; the associated BrainVision .vmrk files contain zero MkN= entries. The source README says trial timing must be recovered from the upstream FIF annotation source, DOI 10.5281/zenodo.15516012. The EEG BIDS data files in GitHub are Git-annex objects; a local clone must materialize them.

This release is blocked for supervised trial decoding until FIF event annotations are recovered and exactly aligned to the continuous recording sample clock. Do not generate labels from trial order.

### sEMG — nm001437 v1.0.0

The exact BIDS-EMG tree contains 100 session files (20 participants × 5 sessions), each at 512 Hz with six EMG channels, 400 seconds and 100 labelled 4-second trials. Trial labels appear in each session's events.tsv. The release is a preprocessed derivative: acquired at 2048 Hz, upstream notch and 20–210 Hz filtering, then downsampled to 512 Hz and segmented into 2048-sample trials. The NIRA adapter must not repeat those preprocessing operations.

This supports a separate 100-word silent-articulation classification benchmark. It contains no continuous no-control exposure, so it does not train or validate free-running false activations/hour. Keep the NO_CONTROL class reserved but unobserved; never fabricate negative examples.

Run the pinned-release audit after downloading the exact dataset version and materializing its Git-annex objects:

    python -m training.nira.audit_nemar_release /secure/data/nm001812 --dataset-id nm001812 --output /secure/audit/nm001812-release-audit.json

    python -m training.nira.audit_nemar_release /secure/data/nm001437 --dataset-id nm001437 --output /secure/audit/nm001437-release-audit.json

The audit verifies source version/type/license hash, participant/session/recording counts, channel type counts and order, sampling rate, marker/event structure, trial timing, and Git-annex signal-object availability. It does not decode signal samples or establish physical-unit accuracy.

## Physical-unit conversion

MNE's internal representation for EEG/EMG is SI Volts. For the BIDS sidecars here, whose channel units are µV, convert explicitly after reading the correctly ordered modality channels:

    signal_uV = raw.get_data(picks=ordered_channels) * 1e6

Record the input unit, output unit, scale factor and the source channel table hash in the preprocessing report. For nm001437, this is a unit conversion only: do not apply the upstream filters or downsample a second time. For nm001812, do not create training windows until the FIF annotation alignment gate passes.


### NEMAR nm001437 quality feature schema

The pinned silent-articulation adapter records the following four observed proxies in this exact order:

1. finite sample fraction;
2. exact repeated-adjacent-sample fraction (flatline proxy);
3. robust outlier fraction using absolute robust z-score greater than 8;
4. fraction of samples belonging to repeated minimum/maximum plateaus of at least three samples.

These are numeric quality covariates, not a clinically validated artifact detector, physiological SNR estimate or hardware-rail clipping detector. Their names are stored in the generated NIRA configuration and preprocessing manifest. Any new data adapter must supply its own ordered quality names and versioned semantics; it must not reuse these names by dimensional coincidence.


## Reproducible NEMAR sEMG conversion

The pinned nm001437 converter is source-controlled at training/nira/prepare_nemar_semg.py. It accepts the exact v1.0.0 BIDS derivative only after audit_nemar_release verifies the 20 × 5 participant/session inventory, all 100 session event tables, six-channel typed maps, 512 Hz sidecars, 100 four-second trials per session, total 10,000 trials, and materialized BDF objects.

A version-pinned download can be prepared with the NEMAR Python client. Install the client and MNE reader dependency:

    python -m pip install "nemar-py[datalad]" "mne==1.13.2"

Retrieve the named release rather than following a floating latest version:

    nemar-py download nm001437 --tag v1.0.0 -o /secure/data/nm001437

Then run the converter in either split regime:

    python -m training.nira.prepare_nemar_semg \
      --dataset-root /secure/data/nm001437 \
      --output-dir /secure/runs/nm001437-semgsplit \
      --split-mode participant_disjoint \
      --seed 41

    python -m training.nira.prepare_nemar_semg \
      --dataset-root /secure/data/nm001437 \
      --output-dir /secure/runs/nm001437-sessionforward \
      --split-mode session_forward \
      --seed 41

participant_disjoint assigns 12 participants to training, 4 to validation, and 4 to test. session_forward uses sessions 1–3 for training, session 4 for validation, and session 5 for test within each participant. The latter tests within-participant temporal drift; it is not a test of unseen-person generalization.

The converter creates:
- nira_nm001437_semg_windows.npz: 10,000 non-overlapping 6 × 2,048 µV windows;
- nira_splits.tsv: one row per original source trial, carrying participant, session, word and split identity;
- nira_semg_config.json: exact channel order, sample rate, preprocessing reference, word class vocabulary, observed class support and ordered quality-feature schema;
- nira_preprocessing_manifest.json: source files and hashes, exact split hash, converter-code hash, output/config hashes, unit scale, trial geometry and data-eligibility facts.

No filtering or resampling is performed by this converter. The released BDF is already processed upstream at 512 Hz with 20–210 Hz filtering and mains notch, then segmented into 4-second epochs. MNE reads electrophysiology data in Volts; the adapter multiplies by 1e6 to provide the microvolt scale declared by the BIDS channel sidecar. It records this transformation in the preprocessing manifest. It does not apply another gain, filter or resampling operation.

The four quality features are numerical proxies, not a validated artifact detector or physical SNR:
1. fraction of channels marked good in the BIDS channel status table;
2. fraction of exactly repeated adjacent samples over good channels;
3. fraction of robust absolute z-scores above 8 over good channels;
4. fraction of samples in repeated minimum/maximum plateaus of at least three samples over good channels.

The exact names and order are recorded in the model config and preprocessing report. They must not be described as SNR, electrode-contact quality or amplifier clipping detection.

### The resulting model is not a live command sensor

The converter preserves target-word labels as classes 1–100. Class 0 remains NO_CONTROL, but it is unobserved. Abstention labels are all -1 (unannotated). The generated model config therefore declares:
- observed_class_ids = [1, ..., 100];
- interaction_evidence_eligible = false;
- no_control_sample_count = 0;
- no_control_exposure_s = 0;
- no abstention outcomes observed.

The NIRA model masks unobserved classes from its output distribution and refuses training targets outside observed support. The NIRA-to-IIPE adapter rejects a checkpoint that is not explicitly interaction-eligible. The trainer will not accept interaction_evidence_eligible=true unless the preprocessing manifest contains a reviewed task/annotation gate, real timed NO_CONTROL exposure, both abstention labels, and both outcomes in train, validation and test.

To train the target-word benchmark, first review the dataset-purpose permission record and then use the generated files:

    python -m training.nira.train \
      --dataset /secure/runs/nm001437-semgsplit/nira_nm001437_semg_windows.npz \
      --splits /secure/runs/nm001437-semgsplit/nira_splits.tsv \
      --config /secure/runs/nm001437-semgsplit/nira_semg_config.json \
      --dataset-manifest /secure/manifests/nm001437-training-permission.json \
      --preprocessing-manifest /secure/runs/nm001437-semgsplit/nira_preprocessing_manifest.json \
      --split-mode participant_disjoint \
      --seed 41 \
      --model-id oranthra.nira.nm001437.sem-word-classifier \
      --output-dir /secure/runs/nm001437-semgsplit/model

This produces a task-only offline classifier checkpoint. It cannot be sent through the live NIRA-to-IIPE neural-evidence adapter. The model can be evaluated for word-classification, participant/session generalization and calibration-budget requirements; it cannot substantiate online command detection or false activations per hour. No training has been performed by adding this converter to the repository.


### Loss and evaluation accounting

The NIRA trainer aggregates class and abstention losses separately by their actual valid labelled-window counts. An invalid window or a -1 abstention label does not contribute a zero-valued loss to the denominator. The total diagnostic objective is reported as the class mean plus 0.5 times the abstention mean for heads that have supervision. Evaluation output includes the labelled counts for each head and uses the same calculation independently of batch partitioning.
