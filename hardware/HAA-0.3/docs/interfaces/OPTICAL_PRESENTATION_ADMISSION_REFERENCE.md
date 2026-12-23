# Optical-to-HCI Presentation Admission Reference v0.7

**Status:** deterministic software reference for the optical/HCI interface. Not optical safety certification, display driver firmware or direct hardware control.

## Purpose

The optical engine is an active physical subsystem. It reports whether geometry, calibration, time, scanout and interlock conditions permit a presentation mode. HCI supplies a semantic \`PresentationPlan\`; the local compositor asks a deterministic admission function before it binds that plan to photons.

The critical separation:
- HCI/KEI may request a presentation mode and content reference.
- OpticalStateReport describes physical state and evidence.
- The admission function accepts, rejects, defers or chooses a non-optical fallback.
- The display/source controller and independent hardware interlock retain physical authority. This reference never enables the source or writes low-level registers.

## Contract fields

\`OpticalStateReport\` binds configuration and calibration IDs to a clock/epoch, report time, uncertainty, optical quality, interlock state, scanout period and a pose snapshot (timestamp, epoch, coordinate frame and upper error bound).

\`PresentationPlan\` binds semantic content to intent ID/version, anchor mode, target frame, expiry, maximum optical-state age, pose age, clock uncertainty and pose error, plus an explicit fallback list.

The numerical limits are caller-supplied requirements. No universal age, error or uncertainty threshold is baked into the reference.

## Admission rule

A world-locked presentation is admitted only when all of the following hold:
1. plan has not expired and did not originate in the future;
2. optical report is fresh at the decision time;
3. optical quality is QUALIFIED;
4. calibration remains current;
5. independent interlock reports CLEAR;
6. clock uncertainty is within the plan's bound;
7. pose epoch matches optical report epoch;
8. pose frame matches the requested target frame;
9. pose age and upper error bound are within the plan's constraints.

If any predicate fails, the first explicitly permitted non-optical fallback is selected. Otherwise the plan is deferred or rejected. Head-locked/screen-fixed modes do not require a world-frame match, but still require valid calibration, report freshness, qualified optical state and clear interlock in this reference version.

No fallback is silently invented. A plan that offers no fallback is rejected when optical admission fails.

## Code and tests

- \`hardware/HAA-0.3/models/presentation_admission.py\`
- \`hardware/HAA-0.3/tests/test_presentation_admission.py\`

The model outputs reason codes. It deliberately avoids making the presentation decision from a learned model score. The model cannot repair invalid optics or stale pose by increasing semantic confidence.

## Limits

No compositor or display controller has been integrated. Scanout is carried as state but the reference does not prove frame deadline feasibility. It does not model pupil/eyebox coverage, eye relief, MTF, field-dependent distortion, color, retinal exposure, waveguide efficiency or optical tolerances. The report's \`calibration_current\`, \`quality\` and \`interlock_state\` must be produced by verified subsystem implementations; this function does not independently measure them.
