# ORANTHRA OS Layer — Research and Acceptance Register v0.24

**As-of date:** 23 December 2026  
**Purpose:** evidence-traceable register for spatial HCI, multimodal intent, ecosystem adapters, security/privacy, and UX evaluation.  
**Status:** research synthesis and proposed engineering gates—not a release approval, patent opinion, or report of physical experimentation.

## 1. Research conclusion

The practical direction is neither “replace OpenXR with another scene graph” nor “combine every model into one super-model.” ORANTHRA should add a higher-level OS semantics and policy layer across existing standards and engines. The core problem is preserving consistent meaning for attention, language, spatial grounding, deliberate activation, task context, authorization, execution and outcome verification across modalities, applications, devices and compute backends.

Near-term work should be contract-first and evidence-first. Existing adapters are candidates where licensing, quality, device coverage and user value fit. ORANTHRA owns the universal command lifecycle, typed intent/evidence contracts, user-visible ambiguity and recovery, policy mediation, locality and provenance. Any new neural model/hardware layer must be justified by a bounded use case, evidence, ethical review and measured performance.

## 2. Evidence grades

| Grade | Evidence class | Appropriate use |
| --- | --- | --- |
| A — normative/current official | Standards, official specs, platform UX guidance, official project docs | Define interoperability constraints or design considerations within their stated scope |
| B — empirical/peer-reviewed | Primary studies and peer-reviewed papers | Form hypotheses and evaluation protocols; avoid generalizing beyond the measured task/population |
| C — upstream open source | Repositories, APIs and license text | Candidate adapter evaluation; not proof of product quality, support or full compatibility |
| D — ORANTHRA artifacts | Branch code, schemas and local tests | Evidence of implementation shape and tested local invariants only |
| E — proposal | Untested architecture, predictions and design choices | Must remain labelled proposed and receive a falsifiable acceptance gate |

A demo, project description, standards page or patent publication does not establish superior UX or novelty. A prior-art scan is not a freedom-to-operate opinion.

## 3. Primary research and standards

### 3.1 Gaze and language: grounding rather than universal pointer input

- **2026 scoping review:** [Gaze and speech for multimodal interaction (DOI: 10.1145/3772318.3791662)](https://doi.org/10.1145/3772318.3791662). The review maps studies from 1991–2025 and discusses explicit vs implicit gaze, grounding and ambiguity, adaptivity, temporal alignment and privacy. **Use:** motivate explicit evidence roles, event-time alignment, privacy analysis and comparative user testing. **Limit:** a scoping review does not validate the ORANTHRA runtime.
- **GazePointAR, CHI 2024:** [Context-aware multimodal assistant with gaze, pointing and conversational context (DOI: 10.1145/3613904.3642230)](https://doi.org/10.1145/3613904.3642230). A close precedent for grounding spoken references through gaze, pointing and conversation state. **Use:** design ambiguous-target and conversational-continuity cases. **Limit:** its device/tasks/results do not predict performance on ORANTHRA hardware.
- **Eye gaze for spoken language understanding (Microsoft Research, 2014):** [Research paper/project page](https://www.microsoft.com/en-us/research/publication/eye-gaze-spoken-language-understanding-multi-modal-conversational-interactions-2/). A foundational empirical investigation into gaze-assisted reference resolution. **Use:** historical grounding and benchmark inspiration, not an ORANTHRA target threshold.
- **Gaze interaction and the Midas-touch problem:** [Rantala et al., Journal of Eye Movement Research PDF](https://homepages.tuni.fi/oleg.spakov/publications/Rantala_JEMR_17.pdf). Looking is often involuntary; feedback and separate deliberate activation help distinguish attention from commitment. **Use:** attention ≠ selection ≠ activation.

### 3.2 Standards and spatial platforms

- **OpenXR 1.1:** [Khronos Registry specification](https://registry.khronos.org/OpenXR/specs/1.1/html/xrspec.html), [Khronos announcement](https://www.khronos.org/news/press/khronos-releases-openxr-1.1-to-further-streamline-cross-platform-xr-development). It standardizes common XR application/runtime interactions, action/input abstraction and tracking/rendering paths. **OS boundary:** it is an adapter/interoperability layer, not ORANTHRA task semantics, cross-device intent continuity, privacy policy, command authority or outcome reconciliation.
- **W3C WebXR Device API (2026 Candidate Recommendation Draft):** [Specification](https://www.w3.org/TR/2026/CRD-webxr-20261029/). Useful for web XR session and input-source projection. **Boundary:** input-source abstraction is not an OS-level semantic or authority kernel; draft requirements can evolve.
- **Android XR spatial entities:** [XR_EXT_spatial_entity documentation](https://developer.android.com/develop/xr/openxr/extensions/XR_EXT_spatial_entity). Useful for interoperability with physical, virtual and app-defined spatial entities. **Boundary:** ORANTHRA still needs explicit relationships between sensor evidence, target identity, user intent and permission.
- **Apple visionOS design guidance:** [Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/designing-for-visionos). Covers spatial interaction, eye/hand input, comfort and presentation choices. **Use:** cross-check feedback and comfort. **Boundary:** platform guidance is not the universal ORANTHRA model.
- **OpenUSD units:** [NVIDIA OpenUSD units overview](https://docs.nvidia.com/learn-openusd/latest/beyond-basics/units.html). Scene interoperability must preserve unit, axis and transform conventions. **Use:** SDK/scene adapter references. **Boundary:** the OS target contract is not a second scene graph.
- **ISO 9241-210:2019:** [Official ISO record](https://www.iso.org/standard/9241-210). The edition was reviewed and confirmed in 2025. **Use:** human-centred design activity across the interactive-system lifecycle.
- **WCAG 2.2:** [W3C Recommendation](https://www.w3.org/TR/WCAG22/). **Use:** compatible web and conventional-surface accessibility. **Boundary:** WCAG alone does not qualify spatial, gestural, somatic or BCI UX.

### 3.3 Candidate open-source adapter ecosystem

- **BrainFlow:** [Upstream GitHub](https://github.com/brainflow-dev/brainflow). Describes a common API for acquisition/processing of EEG, EMG, ECG and other biosensor data and states MIT licensing. **Candidate use:** supported-board acquisition/processing adapters. **Gates:** board/driver validation, signal-quality checks, version/license review and measured latency/energy.
- **Lab Streaming Layer (LSL):** [Introduction](https://labstreaminglayer.readthedocs.io/info/intro.html), [time synchronization](https://labstreaminglayer.readthedocs.io/info/time_synchronization.html). Provides timestamps and clock-offset measurements, with explicit choices about online correction and offline synchronization. **Candidate use:** research capture and synchronized streams. **Limit:** it does not guarantee hard real-time alignment for every source; validate clocks, drift, uncertainty, loss and corrections.
- **MediaPipe Gesture Recognizer:** [Google AI Edge documentation](https://developers.google.com/edge/mediapipe/solutions/vision/gesture_recognizer). Exposes gesture categories and hand landmarks in image/world coordinates. **Candidate use:** vision/gesture adapter. **Gates:** calibration, temporal provenance, quality, user variability and proof that recognition cannot grant authority.
- **OpenBCI GUI:** [Upstream repository](https://github.com/OpenBCI/OpenBCI_GUI). A possible research acquisition, stream and visualization tool in supported setups. **Limit:** not automatically a production dependency.
- **Whisper:** [Upstream repository](https://github.com/openai/whisper). A possible replaceable voice-recognition provider. **Gates:** version and model review, supported languages/noise, measured task quality, privacy and distribution licensing.

This shortlist is non-exclusive. Before bundling or selecting a component, review its exact version, hardware coverage, maintenance, license/notices, model/data terms, dependency supply chain, threat surface, target platforms, performance, power, and biometric/privacy implications. Upstream compatibility is not inherited by the ORANTHRA product automatically.

### 3.4 Dataset and licensing cautions

- **GazeCapture:** [Official repository and license note](https://github.com/CSAILVision/GazeCapture). Upstream states the released code, models and data are for research use only. **Consequence:** do not use for commercial training/bundling without a separately confirmed rights basis.
- **GazeBase:** [Scientific Data paper](https://www.nature.com/articles/s41597-021-00959-y). A longitudinal eye-movement dataset useful for studying within-person change. **Gate:** review exact license/access terms, task fit and consent constraints before use.
- **BCI Competition IV:** [Official data page](https://www.bbci.de/competition/iv/download/index.html). Candidate data for specified paradigms only. **Limit:** task-specific benchmark results do not establish general-purpose silent-intent decoding or everyday user acceptance.

Every dataset experiment must pin version, source, checksum, license/consent terms, participant split, preprocessing, calibration, model/config hash, exclusions and metric definitions. Check participant leakage and train/test contamination before reporting results.

### 3.5 Security and privacy

- **NIST SP 800-207 Zero Trust Architecture:** [NIST publication](https://csrc.nist.gov/pubs/sp/800/207/final). Rejects implicit trust based solely on network/device location and treats authentication and authorization as distinct. **Use:** provider identity and resource/effect authorization remain separate. **Limit:** naming a trust framework does not implement a cryptographic trust system.
- **NIST Privacy Framework 1.0:** [NIST publication](https://csrc.nist.gov/pubs/cswp/10/nist-privacy-framework-version-10/final). **Use:** identify, assess and manage privacy risks across capture, processing, retention, sharing and recovery. **Limit:** a design statement is not evidence of implemented controls.

## 4. Proposed engineering decisions

| ID | Decision | Rationale | Required evidence |
| --- | --- | --- | --- |
| R-01 | Intent/experience semantics live in the OS, not a window or SDK | Stable meaning across spatial and conventional surfaces | Same task across window, spatial and alternate input projections |
| R-02 | Keep the interaction model and kernelized intelligence distinct behind a shared semantic contract | Separates dialogue/clarification from planning/scheduling and permission | Tests prove neither can forge or amplify authority |
| R-03 | Use typed evidence, uncertainty intervals and reasoned abstention | Modalities differ in calibration, timing and failure mode | Conflict/quality/freshness tests and held-out evaluation |
| R-04 | Semantic target identity carries optional qualified spatial binding | Meaning is preserved without duplicating the SDK scene graph | Stale pose, frame change and calibration rollover tests |
| R-05 | READY_FOR_AUTHORITY is explicitly not permitted | Prevent intent recognition from bypassing policy | Schema forbids permit fields; authority validates separately |
| R-06 | UNKNOWN outcome is separate from FAILED/COMPLETED | Prevent false success and duplicate side effects | Crash/timeout/reconciliation tests with a real provider boundary |
| R-07 | Synest preserves invariants or explicitly narrows behavior | Avoid leaking legacy platform semantics into the OS | Conformance vectors for identity, permission, order, cancel, errors and locality |
| R-08 | Conventional input/output remains first-class | No modality works for everyone or every task | Accessibility and matched-task tests |
| R-09 | BCI/neural signal is qualified evidence, not sole authority | Present-day systems are paradigm- and quality-dependent | Defined task, consented data/device evidence and failure analysis |
| R-10 | Local-first is enforceable eligibility, not a preference | Protect sensitive data; prohibit hidden cloud fallback | Provider trace proving no remote path for local-only requests |

These are proposed architecture decisions under review. They do not establish scientific novelty, validated product benefit or freedom to operate.

## 5. Work packages and acceptance gates

### Gate A — Semantic contracts (reference increment)
- [x] Define typed evidence roles, event-time uncertainty, expiry, provenance and confidence quality.
- [x] Add deterministic assessment states: ready-for-authority, disambiguation, incomplete and abstain.
- [x] Add versioned UX-state transitions with explicit unknown-outcome semantics.
- [x] Add v1 JSON Schema contracts and tests rejecting extra authority fields.
- [ ] Approve schema-evolution policy, canonical serialization and cross-language vectors.
- [ ] Define operation/capability taxonomy shared with the existing OS command authority.

### Gate B — Authority and recovery integration
- [ ] Connect intent assessment to OS authority without allowing model-side direct execution.
- [ ] Bind confirmation to exact request, principal, target, provider, risk and validity window.
- [ ] Integrate durable journal/outbox and correlated request/receipt/outcome events.
- [ ] Test crash, interruption, idempotency, retry and external-state reconciliation.
- [ ] Implement authenticated IPC, receiver-side permit verification and revocation.

### Gate C — Replay and conformance
- [ ] Add pinned replay manifests for synthetic and consented recorded voice/gaze/gesture/pose/physiology.
- [ ] Record source/model/calibration/config versions and artifact hashes.
- [ ] Cover reorder, missing/stale/conflicting events, clock drift/jumps, calibration rollover, overload and provider loss.
- [ ] Run full repository tests and supported-Python matrix when hosted compute is available; no hosted CI result is claimed here.

### Gate D — Synest projection
- [ ] Select one high-value vertical (for example, a local document workflow or one supported XR task).
- [ ] Implement one adapter preserving target/capability/authority/outcome semantics end-to-end.
- [ ] Test success, denial, unknown, cancellation, idempotency, permissions, stale state and locality.
- [ ] Compare the same task across two input modalities and two presentation projections.

### Gate E — Human factors and datasets
- [ ] Approve study protocol, measures, exclusions, participant protections and analysis plan.
- [ ] Benchmark C0–C6 baselines before claiming multimodal improvements.
- [ ] Test held-out participants/environments and calibrate confidence rather than assuming scores are probabilities.
- [ ] Evaluate comfort, accessibility, unwanted activation, recovery and user understanding.
- [ ] Complete dataset/model-license and biometric privacy review before training/distribution.

### Gate F — Physical and product qualification
- [ ] Integrate real sensor/provider drivers and calibrated timing.
- [ ] Measure world registration, event time, capture-to-feedback latency, dropouts, power and thermal behavior.
- [ ] Exercise device-side permissions and independent safety mechanisms.
- [ ] Complete reliability, threat-model, privacy and product safety reviews.

Passing a software gate does not imply a physical gate passed. Numeric thresholds remain open until supported by approved requirements and reproducible measurement.

## 6. Validation evidence for v0.24

Local authoring checks:

- The focused runtime/schema suite ran with 31 passing tests.
- Python compileall passed for the reference source, tests and example.
- JSON Schema Draft 2020-12 meta-validation and payload/authority-boundary checks are part of the focused suite.

These are local checks on the v0.24 reference files and their dependencies. They are not a clean-clone full-repository test, hosted GitHub Actions result, proof of downstream PR compatibility, native engine execution, device test, participant study or product performance benchmark. Hosted Actions were not dispatched for this increment because repository compute allowance is reported exhausted. The tests must be rerun in the repository environment after the commit lands.

## 7. Research limitations and decision log

This is a structured first research pass, not an exhaustive systematic review. Standards define APIs or design recommendations, papers describe bounded tasks/populations, upstream repositories describe interfaces, and local tests verify software invariants; these are different grades of evidence. No cited source proves ORANTHRA’s integrated experience is already superior, safe, calibrated or commercially qualified. A formal systematic review, license/FTO opinion, privacy impact assessment, real-device benchmark, user study and safety qualification remain separate work products.

**Decision:** advance stable, compute-neutral semantic contracts and the Synest projection boundary now. Integrate engines through adapters; do not force the architecture around OpenXR or any single vendor stack. Preserve the boundaries among human meaning, model hypotheses, OS policy, provider-side effects and independently observed outcomes.
