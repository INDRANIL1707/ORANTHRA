# ORANTHRA — IIPE External Software Research Brief

**Component:** Interaction Interpretation and Prediction Engine (IIPE)  
**Platform:** ORANTHRA  
**Status:** tested software reference; model training and real-world multimodal validation remain open  
**Prepared:** 24 December 2026

## 1. Research question

Can a causal, quality-aware interaction engine reconstruct a user's intended operation from asynchronous and incomplete multimodal evidence while preserving uncertainty, alternatives, provenance and a strict separation between inferred intent and user-authorised action?

The immediate research problem is not arbitrary thought decoding. It is practical reconstruction and bounded overconstruction from evidence such as voice, gaze/pointer, gesture, application state, spatial context and device capabilities.

## 2. Functional boundary

IIPE is not the entire operating system, SDK, BCI, policy engine or one language model. It converts evidence and context into structured interpretations, predictions and interaction projections.

The intended stages are:
1. evidence intake and source authentication;
2. time mapping, quality, missing-data and calibration checks;
3. temporal association and task-window construction;
4. modality-specific encoding;
5. semantic reconstruction with competing hypotheses;
6. context grounding;
7. prediction with horizon and uncertainty;
8. bounded projection/overconstruction, preserving explicit versus inferred fields;
9. calibration, abstention and rejection;
10. typed hypothesis/projection output with provenance, expiry and feedback handles.

Runtime resolves capabilities. A separate policy/consent/OS boundary authorizes actions. Model confidence is never authorization.

## 3. Existing software evidence

ORANTHRA v0.7.0 was freshly verified on 24 December 2026:
- 171 Python tests passed;
- 17 JSON Schemas passed meta-validation;
- notebook code, source AST and package structure validation passed;
- the reference vertical-slice demo executed;
- a wheel was built and imported from a clean target directory.

The package contains a quality-aware IIPE reference model and causal time-aware evidence fusion. The IIPE model modules are untrained reference architectures. The demo uses deterministic injected inference over two synthetic observations and reaches a dry-run policy decision; it does not call an external provider or execute a real side effect.

The package also contains metrics for balanced accuracy, macro-F1, negative log-likelihood, Brier score, calibration error, risk–coverage, null false activations and active-to-null misses. Those metrics are tested on synthetic probabilities; they do not validate actual user-intent inference.

## 4. Proposed decisive experiment

Build a controlled, replayable task corpus with:
- explicit instruction labels;
- separate content/reference labels;
- true no-command intervals;
- event timestamps and clock uncertainty;
- modality quality, missingness and conflict;
- task/application context;
- user corrections and final intended operation;
- consequence and authorization class.

Compare:
1. explicit voice-only command baseline;
2. deterministic rule-based multimodal fusion;
3. quality-aware fusion;
4. time-aware causal fusion;
5. a trained multimodal model under matched data/compute budget.

Freeze participant/session or generator-family splits before model selection. Do not split adjacent frames/events from the same episode across train and test. Use a held-out confirmation set.

Report balanced accuracy, macro-F1, NLL, Brier, calibration, risk–coverage, null false-activation rate, active-to-null miss rate, clarification burden, correction rate, task completion, p50/p95/p99 latency and resource use.

Run a separate policy-free hypothesis test, then test the policy boundary with dry-run and fault injection. Consequential operations must require explicit authorization even at high model confidence.

## 5. Questions for an external reviewer

1. What corpus design best preserves event-time causality and avoids leakage between content, instruction and future-state targets?
2. Which fusion baselines should be compared under matched capacity and tuning budgets?
3. How should null/no-command, abstention and ambiguity be represented and scored?
4. Which calibration and selective-risk metrics are appropriate when false activation is much more costly than a missed weak command?
5. What minimum user-task study would establish that IIPE reduces interaction friction rather than merely improving a synthetic classification score?

## 6. Intended reviewer fit

The immediate engineering entry point is IIPE software on commodity devices. Researchers in multimodal interaction, HCI, temporal modelling, uncertainty calibration and trustworthy AI are appropriate reviewers. The first ask should be for critique of the task corpus and benchmark, not a request to build custom glasses or neural hardware.

## 7. Evidence boundaries

**Existing:** typed contracts, quality-aware and causal time-aware reference modules, dry-run runtime bridge, schema/test suite, evaluation metrics and first-order system architecture.

**Proposed:** trained model evaluation on real or carefully controlled multimodal data, user-task study, live host adapters and cross-device interaction.

**Not established:** trained intent model quality, real camera/microphone/gaze/BCI acquisition, reliable universal intent inference, production OS integration, optical hardware or product-market fit.
