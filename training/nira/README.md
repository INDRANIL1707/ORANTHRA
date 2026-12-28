# ORANTHRA NIRA Dataset Preflight

This package performs a metadata/event-table preflight on a local BIDS EEG or EMG release. It does not decode raw signals, prove event timing against trigger hardware, or grant dataset permission.

Example:

    python -m training.nira.bids_audit /data/nemar/nm001437 --require-events --output artifacts/nira/nm001437-audit.json

Run without --require-events to inventory event availability while reviewing a candidate corpus. Missing events are always reported. A present license file is not a permission decision; read and record the exact terms and intended use.

The audit supports common EEG recording extensions (BrainVision, EDF, BDF, EEGLAB and FIF) under sub-*/eeg and common EMG recording extensions under sub-*/emg. Extend only through tests and a documented dataset-specific adapter. It currently uses the sidecar sampling frequency and event columns as metadata checks; it does not open the binary recording.

After the file-level audit, use the BIDS dataset's own source annotations and ORA-NIRA protocol to verify event meaning, units, reference, preprocessing, clock mapping and participant/session grouping. Generate split manifests before epoching or windowing.
