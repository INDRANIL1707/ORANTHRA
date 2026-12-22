# ADR-0005: Neural acquisition is separate from BCI intent and action authority

- Status: Proposed; owner decision required
- Date: 2026-12-22

## Context

“Neural engine” can ambiguously refer to electrodes/AFE/ADC, signal-quality estimation, feature/representation computation, decoder, user adaptation, intent policy or medical stimulation. These have different evidence requirements, timing and safety assumptions. A modality winner cannot be inferred without a task and baseline.

## Decision proposal

Keep five replaceable layers: transducer/contact; analogue front end and anti-alias; sampled/time-stamped capture and transport; signal-quality/preprocessing/representation; task-conditioned BCI/interaction inference. A sixth independently protected command gate decides whether any output can become an action.

For the initial consumer/prosumer design, compare non-invasive modalities on one task: sEMG versus EEG where task-relevant, optionally EOG/IMU/gaze or other somatic channels as side-information. Use no-neural, conventional-input and single-modality baselines. Invasive intracortical systems and direct neural stimulation are out of the baseline product scope and require their own clinical/safety and regulatory programme.

Characterize input-referred noise, dynamic range, common-mode rejection, input impedance/bias, channel crosstalk, sample-clock stability, anti-alias response, electrode impedance/contact quality, motion artefact, saturation recovery, dropped samples, isolation/leakage and power. Report false activation per hour/task, sensitivity/specificity or task error, abstention, calibration burden and cross-user/session/donning/device generalization—not only window accuracy.

## Consequences

A trained intelligence model can later contribute only through a versioned inference contract with bounded inputs, quality signals, latency, confidence calibration and abstention. It cannot bypass deterministic local command authorization or a physical interlock. The current branch contains no trained user model or medical claims.
