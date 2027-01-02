# ORANTHRA White Paper and Product — Owner Decision Register

**Revision:** 0.1  
**Status:** open decisions; provisional defaults are not approved requirements  
**Owner:** product owner

This register prevents agents from silently turning assumptions into product decisions. Each decision records its selected value, date, rationale, affected requirements/documents, evidence and revisit trigger.

## Decision state vocabulary
- OPEN — owner input required.
- PROVISIONAL — working assumption used to keep research moving.
- APPROVED — owner explicitly selected the decision.
- DEFERRED — evidence or a dependency is not ready.
- REJECTED — option is not retained.
- REOPENED — new evidence requires reconsideration.

## P0 — White paper and application edition

| ID | Decision | Why it matters | Provisional default | State |
|---|---|---|---|---|
| DEC-PAPER-001 | Confirm public definition of ORANTHRA | Governs title, abstract, deck, README and claims | Reality-based human–computer interaction environment spanning software and physical interfaces | PROVISIONAL |
| DEC-PAPER-002 | Confirm first validation workflow and specific physical task | Determines requirements, diagrams, datasets, test plan and product wedge | Engineering/scientific inspection | OPEN |
| DEC-PAPER-003 | Confirm intended user for the first workflow | Changes interaction design, terminology and evaluation | Technical operator/researcher working with physical apparatus | OPEN |
| DEC-PAPER-004 | Confirm physical object/apparatus for the flagship scenario | Needed for a concrete demonstrator and evidence plan | Not selected | OPEN |
| DEC-PAPER-005 | Confirm complete demonstration outcome | Defines success/failure and baseline | Identify target, retrieve attributable information, spatially place it, refine through natural interaction and complete one authorized operation | PROVISIONAL |
| DEC-PAPER-006 | Confirm first interaction modality set | Controls acquisition requirements and complexity | Commodity camera + microphone + conventional input first; gaze/gesture only when useful; neural signals remain optional research | PROVISIONAL |
| DEC-PAPER-007 | Confirm first presentation surface | Defines first demonstrator without committing final optics | Host display/spatial preview first; near-eye optics after bench evidence | PROVISIONAL |
| DEC-PAPER-008 | Confirm public disclosure boundary | Protects unreleased CAD, circuit details, datasets and private implementation | Public-safe thesis, high-level architecture and selected evidence; sensitive internals remain private | PROVISIONAL |
| DEC-PAPER-009 | Confirm application evidence link strategy | Current GitHub repository is private | Public-safe project page plus curated evidence/video | PROVISIONAL |

## P1 — Product requirements and experience

| ID | Decision | Needed detail | State |
|---|---|---|---|
| DEC-UX-001 | First user class | Expertise, training, accessibility assumptions and environment | OPEN |
| DEC-UX-002 | Task context | Indoor/outdoor, bench/lab/factory/field, lighting, motion, hazards and interruptions | OPEN |
| DEC-UX-003 | Object identity model | Known part catalog, marker, visual recognition, spatial scan or user selection | OPEN |
| DEC-UX-004 | Required information | Datasheet, telemetry, schematic, maintenance record, simulation, CAD or mixed | OPEN |
| DEC-UX-005 | Confirmation policy | Which actions may be automatic, require confirmation or are prohibited | OPEN |
| DEC-UX-006 | Correction/recovery | Undo, retry, manual selection, fallback UI and task restoration | OPEN |
| DEC-UX-007 | Session continuity | State that persists across applications/devices and for how long | OPEN |

## P1 — Physical and subsystem direction

| ID | Decision | Needed detail | State |
|---|---|---|---|
| DEC-HW-001 | First prototype tier | Bench-only, host-assisted monocular mule, binocular or hybrid | PROVISIONAL: calibrated bench then host-assisted mule |
| DEC-OPT-001 | Optical output requirement | Task FOV, eye relief, 2D eyebox, luminance/contrast, resolution and transparency | OPEN |
| DEC-OPT-002 | Optical candidate | Reference combiner, waveguide and computational/holographic branches remain open until common metrology | DEFERRED |
| DEC-OIS-001 | Eye/world sensing requirement | Channels necessary for first task | OPEN |
| DEC-NEU-001 | Somatic/neural priority | Incremental task value beyond conventional input | DEFERRED pending baseline |
| DEC-CONN-001 | First device endpoints | Exact host, phone, workstation, display, instrument or machine | OPEN |
| DEC-CMP-001 | First compute partition | Host-only reference, external puck prototype or hybrid | PROVISIONAL: host-backed reference |
| DEC-PWR-001 | Product power/runtime | Duty cycle, average/peak, battery runtime, charging and temperature envelope | OPEN |
| DEC-MECH-001 | Fit and mass constraints | As-worn mass, centroid, nose/ear load, adjustment and service concept | OPEN |

## P2 — Experimental and data decisions

| ID | Decision | Needed detail | State |
|---|---|---|---|
| DEC-DATA-001 | Spatial dataset selection | Exact release, license, calibration, ground truth and split unit | OPEN |
| DEC-DATA-002 | Eye/gaze data source | Public dataset vs internal capture; protocol, license and camera compatibility | OPEN |
| DEC-DATA-003 | Neural/physiological datasets | Exact EEG/EOG/sEMG question, dataset terms and split design | OPEN |
| DEC-DATA-004 | Internal human data | Whether collection is necessary; ethics, consent, privacy, retention and withdrawal | DEFERRED until protocol |
| DEC-TEST-001 | Software test baseline | Exact branch/commit/environment to rerun before quoting current result | OPEN |
| DEC-TEST-002 | Optical bench capability | Instruments, fixtures, source, pupil stage and calibration standards | OPEN |
| DEC-TEST-003 | Spatial ground truth | Tracking/measurement setup and accuracy needed for first demonstration | OPEN |

## Decision request format

For each decision, agents must submit:
1. exact question and options;
2. consequence of each option;
3. dependencies and what cannot yet be frozen;
4. recommended provisional option and rationale;
5. evidence that could reverse the recommendation;
6. exact documents, requirements and diagrams affected.

Do not ask for an irreversible component selection before the use case, measurement plane and verification method are defined.

## Immediate owner decision

**DEC-PAPER-002 / DEC-PAPER-004:** identify the first concrete physical task and object for the flagship demonstration. “Engineering/scientific inspection” is not specific enough to define camera viewpoint, spatial accuracy, required documents, interaction vocabulary, baseline workflow or test apparatus.

A useful answer names: (a) the object/apparatus, (b) what the user is trying to find out or do, and (c) what successful completion looks like.
