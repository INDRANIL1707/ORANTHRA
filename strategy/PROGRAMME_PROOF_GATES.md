# Cross-Programme Proof Gates — RDC, INT and ORANTHRA

**Status:** execution-control document  
**Snapshot:** 24 December 2026  
**Purpose:** translate existing specifications into a staged proof programme without resetting canonical research.

## 1. Common evidence vocabulary

Use these labels consistently:

- **SPECIFIED:** architecture, equations, interfaces or experiment are documented.
- **IMPLEMENTED:** source code or physical artifact exists; not necessarily tested.
- **TESTED-SOFTWARE:** executable test completed with command, environment, version, seed and log.
- **SIMULATED:** numerical or synthetic model run; model assumptions and convergence are documented.
- **SCHEMA-VALIDATED:** schema parsed and validated; this is not runtime interoperability.
- **BENCH-MEASURED:** physical component measurement with calibrated instruments and uncertainty.
- **HUMAN-RECORDED:** participant data under approved consent and ethics procedures.
- **INTEGRATED-PROTOTYPE:** multiple subsystems assembled and tested together.
- **QUALIFIED:** applicable safety, regulatory and product qualification completed.
- **UNKNOWN / BLOCKED:** evidence unavailable or dependency unresolved.

Never promote one class into another by wording. A rendered diagram is not a prototype; a notebook is not a result until executed; source code is not a passing test; a simulation is not a measurement.

## 2. RDC — first decisive proof

### Scientific proposition

For a declared family of physical or abstract operations, a task-indexed relational state representation can preserve all future-query-relevant distinctions while supporting valid state updates and compositional execution.

### First bounded model

Use the existing finite rational joint-kernel line. The RDC v0.6.0 validation record reports 179 pytest passes; the later RDC Frontier Research v0.2 report records 28 passes, an executed CPU notebook and Python/C++20 numerical agreement. These are recorded package validations, not runs performed in this access-planning session. The reports explicitly leave Lean, hardware simulators and physical measurements unverified. An operation is represented by:
\[
Q_a(s;y,s')=P(Y=y,S'=s'\mid S=s,A=a).
\]
A candidate quotient \(\phi:S\to Z\) is admissible only if states mapped to the same quotient state preserve the joint distribution over immediate output and successor quotient class for every admitted action:
\[
\sum_{s':\phi(s')=z'}Q_a(s;y,s')
=
\sum_{s':\phi(s')=z'}Q_a(\tilde s;y,s')
\]
for all \(s,\tilde s\) with \(\phi(s)=\phi(\tilde s)\), all \(a,y,z'\).

This condition is a finite-state probabilistic congruence criterion. It is not a claim that the quotient is minimal unless minimality is separately established.

### First experiment

1. Recover the canonical joint_predictive_quotient.py implementation and exact test files from the existing RDC patch/repository.
2. Reproduce the equal-marginal/different-joint-law counterexample.
3. Construct a small finite process where a quotient that preserves output and successor marginals separately fails to preserve the joint law.
4. Verify the proposed joint-kernel quotient preserves output/successor-block probabilities under all declared actions.
5. Add topology/reconfiguration and persistent-parameter examples without conflating them with the basic theorem.
6. Run property-based and exhaustive finite tests; record state-space size and runtime.
7. Check the load-bearing theorem in Lean only after the mathematical statement and finite reference agree; record actual Lake output.

### Kill criteria

Reject or narrow the claim if:
- the quotient criterion is not update-closed under admitted actions;
- the implementation silently assumes output/successor conditional independence;
- persistent device parameters are resampled independently each operation;
- the proposed physical mapping cannot expose/measure the state variables required by the model;
- matched baselines show no advantage for the chosen workload.

### External review package

Two-page question brief; definitions and theorem statement; exact counterexample; runnable minimal reference; proof-status ledger; related-work comparison against probabilistic bisimulation, strong lumpability, predictive-state representations and computational mechanics.

## 3. INT — first decisive proof

### Scientific proposition

A declared world-model/epistemic component improves a measurable closed-loop capability under controlled uncertainty or distribution shift, compared with strong baselines under matched compute and data conditions.

### First experiment candidate

Select one task from the existing INT/RT-JEPA–WSM research architecture. Historical INT×RDC v0.7.6 validation records 358 pytest passes plus 85 unittest subtests; later v0.6.2 package records include additional architecture, schema, simulation and result artifacts. Verify exact package/revision and current test report before quoting a single headline count. Recommended starting candidate: action-conditioned next-state prediction and belief revision under hidden physical parameter changes.

Keep separate:
- observation and event registration;
- canonical world-state estimate;
- learned predictor outputs;
- persistent memory and belief;
- uncertainty and OOD diagnosis;
- action selection and authority;
- UWERT independent evaluation.

### Experimental protocol

1. Freeze task family, world-generator families, dynamics regimes, action set, observations, horizon, compute budget and success criteria.
2. Compare RT-JEPA–WSM against an RSSM/state-space model, a direct policy, and an appropriate model-based control/system-identification baseline.
3. Include interventions and hidden-parameter shifts, not only passive video prediction.
4. Evaluate multi-step prediction, calibration, intervention consistency, task success, recovery, safety violations, abstention and resource cost.
5. Split by generator/dynamics family and episode seed; do not split random frames from the same trajectory across train and test.
6. Run a pilot to estimate variance; freeze the confirmatory protocol before evaluating held-out worlds.
7. Report per-seed outcomes, effect sizes, uncertainty and negative results.

### Kill criteria

Do not claim the component improves autonomy if:
- gains disappear under held-out dynamics or intervention tests;
- direct-policy or classical/model-based baselines perform equally well at lower cost;
- uncertainty is miscalibrated or does not improve action decisions;
- the model's latent prediction is mistaken for verified world state;
- evaluation leakage or tuning on confirmation worlds is found.

### External review package

A short architecture note; one hypothesis; dataset/environment protocol; baseline table; runnable experiment; result manifest; limitations; specific question for the researcher.

## 4. ORANTHRA — first decisive proof

### Product proposition

A multimodal, context-aware interaction layer can reduce the work required to translate human goals into reliable operations across existing applications and devices.

### First product boundary

IIPE software demonstrator on commodity hardware. No custom optical engine or neural decoding required. The Library contains an ORANTHRA v0.7.0 archive with a recorded 171-test software-suite pass. Audit that package and map reusable runtime/SDK/interaction components into the current HAA-0.2 repository before creating a duplicate IIPE implementation. The 171 tests are software evidence only; they do not validate real sensors, optics, neural hardware or an integrated wearable.

### Minimum end-to-end flow

1. Capture input evidence (voice plus one additional modality or context source).
2. Preserve source, capture time, clock uncertainty, quality, calibration and provenance.
3. Build a task window and candidate interpretations.
4. Ground references against the active application/context.
5. Produce a typed IntentHypothesis / InteractionProjection with explicit/inferred/unresolved fields, confidence components, expiry and provenance.
6. Apply calibrated abstention and request clarification when required.
7. Resolve a capability and check permissions.
8. Execute a reversible sandbox action or ask explicit confirmation for a consequential action.
9. Record outcome and user correction for the next cycle.

### Metrics

- task completion rate;
- end-to-end and stage-wise latency (p50/p95/p99);
- correction rate and number of clarification turns;
- false activation rate per hour/session;
- selective risk versus coverage;
- calibration (Brier score, log loss, ECE with caveats);
- stale-evidence rejection;
- source-drop/missing-modality robustness;
- permission/authorization violations (target zero in test suite);
- compute and memory footprint.

### Baselines

Voice-only command pipeline; conventional app-specific commands; simple deterministic multimodal fusion; model-based multimodal fusion. Match task set, prompts, compute, tuning and user exposure. Do not claim advantage from a hand-selected demonstration.

### Kill criteria

Re-scope or abandon the initial wedge if:
- the pipeline adds more correction burden than it removes;
- contextual inference creates unsafe false activations;
- a simpler voice/app workflow performs as well;
- latency or compute prevents real-time use;
- the capability graph cannot execute consistently across target platforms.

### Optical track

Keep HAA-0.2 OPT-01 as a separate engineering gate. Existing first-order calculator and exploration envelope are not full RCWA/FDTD, ray-tracing, tolerance analysis or measured waveguide results. The next optical gate is a traceable model-correlation plan followed by a coupon/bench measurement; measure eye-plane performance, not panel-only specifications.

## 5. Resource conversion map

| Programme | First resource request | Evidence required |
|---|---|---|
| RDC | Mathematical review and later calibrated device/coupler measurement | Exact finite counterexample, theorem statement, runnable reference |
| INT | GPU/CPU compute and research critique | Frozen protocol, executable baseline, environment and data manifest |
| ORANTHRA IIPE | Software/interaction collaborator and user-test access | Working demo, safety boundary, task protocol and measured metrics |
| ORANTHRA optics | Optical simulation or coupon/bench access | OPT-01 model, selected candidate and measurement uncertainty plan |
| Cross-programme | US faculty sponsor / research mentor | One bounded collaboration, clear roles, age/eligibility and IP arrangements |

## 6. Work ordering

Do not block all work on laboratory access.

- Run exact finite RDC and CPU INT/IIPE work locally first.
- Use cloud GPU only for workloads that require it; record actual runtime/hardware.
- Seek researcher criticism while implementation proceeds.
- Request physical lab access only when the required measurement and apparatus are precisely identified.
- Preserve separate evidence ledgers and do not use ORANTHRA product success as proof of RDC or INT scientific claims.
