# INT Programme I — Foundational Inorganic Intelligence

**Framework line:** MRTF — Meta-Representation and Theory-Formation Framework  
**Evaluator line:** UWERT-S (independent scientific-epistemic evaluation)  
**Status:** research programme; no general scientific superintelligence claim  
**Prepared:** 24 December 2026

## 1. Research question

Can an artificial system progressively extend and revise its own representational vocabulary, variables, abstractions, operators, theories and inquiry procedures, while maintaining strict evidence provenance and independent admission of claims?

The central distinction is between:
- selecting among hypotheses inside a fixed representational grammar; and
- proposing, testing and revising the grammar or representational primitives themselves.

The second is substantially harder. It must not be inferred from ordinary hyperparameter search or from a model choosing a better candidate in a finite, hand-designed search space.

## 2. Existing architecture

The current INT Programme I line includes:
- MRTF as the representation and theory-formation framework;
- MRTF-RA0 finite-hypothesis active inquiry;
- MRTF-RA1 dimensionally typed representation proposal/search;
- PTA, a partial/bounded theory-admission controller;
- UWERT-S as a protected evaluator independent of the proposing system.

The architecture separates candidate generation, representation/theory proposals, evidence acquisition, formal/empirical tests, counterexamples, admission decisions and persistent knowledge updates. A system's proposal does not authorize its own admission.

## 3. Existing finite evidence and negative result

The v0.7.6 Cycle-5 project state records a finite dimensionally typed expression grammar using exact rational dimension exponents. It enforces dimensional consistency for arithmetic and restricts trigonometric/exponential/logarithmic operations to dimensionless inputs.

Recorded synthetic results:
- For an in-grammar sine-ratio generator, the correct expression was selected in 20/20 seeds, with median held-out MSE approximately 9.613×10⁻⁷.
- For an out-of-grammar tanh generator, the grammar did not recover the true operator. The recorded MRTF-RA1 median held-out MSE was approximately 0.0025, while a degree-5 polynomial baseline achieved approximately 9.215×10⁻⁶.
- The validation-gain heuristic nevertheless passed in all 20 out-of-grammar cases.

This negative result is central. It shows that improvement against a restricted candidate set does not establish discovery of the true generating relation or successful theory formation.

PTA uses bounded semantic checking with scoped outcomes such as accept-within-finite-envelope, reject with counterexample, unknown-budget and invalid-program. It is motivated in part by the limits of universal semantic decision procedures; it does not claim that all scientific theory properties are undecidable or that useful bounded proof is impossible.

## 4. Proposed decisive evaluation

A rigorous next benchmark should contain:
1. a declared initial grammar and its allowed operators/representations;
2. hidden generator families, including operators and structures absent from the initial grammar;
3. an agent allowed to propose new representation primitives under a versioned, auditable protocol;
4. held-out interventions and predictions that distinguish candidate theories;
5. a fixed-budget baseline restricted to the original grammar;
6. a baseline with ordinary model selection/search but no grammar revision;
7. an independent evaluator that sees the generator truth and test split but not the proposing agent's private state.

Measure:
- recovery of in-grammar relations;
- ability to propose useful out-of-grammar operators;
- held-out predictive performance;
- dimensional/structural validity;
- intervention discrimination;
- counterexample discovery;
- calibration and abstention;
- complexity/resource cost;
- transfer to new generator families.

The system should not receive credit for inventing a symbol or expression unless the proposed representation improves falsifiable prediction or explanation on held-out conditions and survives independent scrutiny.

## 5. Questions for an external reviewer

1. What benchmark most clearly distinguishes fixed-grammar search from actual representation extension?
2. How should an evaluator score a proposed new operator without leaking the hidden generator or rewarding syntactic novelty?
3. What is the right relationship between dimensional analysis, causal/interventional prediction and theory admission?
4. Which existing scientific-agent benchmarks should be used as external baselines, and which capabilities do they fail to measure?
5. How should a system preserve negative results and revise a theory without turning its admission process into self-endorsement?

## 6. Intended reviewer fit

Han Liu / MAGICS Lab at Northwestern is a high-fit first contact because its published agenda includes scientific intelligence, self-improving scientific agents, scientific world models, interventions and autonomous laboratories. The request is for a benchmark and formalisation critique, not a request to supervise the entire programme.

## 7. Evidence boundaries

**Existing:** finite typed-grammar implementation, synthetic in-grammar recovery, explicit out-of-grammar failure, bounded theory-admission architecture and associated tests.

**Proposed:** a robust benchmark of grammar extension, independent theory admission and transfer across hidden generator families.

**Not established:** open-ended theory formation, autonomous scientific discovery at expert level, unbounded representation growth, general intelligence or scientific superintelligence.
