# v0.20.0 release scope and first vertical slice

Base: v0.19.0 joined integration validation. Feature branch: agentic/v0.20.0-reciprocal-coupling-architecture. Additive changes only; no main-branch rewrite.

Deliverables: RHWCC system architecture; neural/somatic reconstruction; optical/spatial system; federated OS/connectivity; product/business architecture; dataset/repository atlas; paper/experiment programme; five role-specific prompts; evidence and hypothesis contracts; deterministic Interaction Compiler; active-transduction baseline; tests and notebooks.

First vertical slice:
1. sensor/engine adapter emits immutable evidence;
2. NIRA/upstream engine emits provisional hypothesis linked to evidence;
3. coupling snapshot exposes six components without collapsing evidence and inference;
4. Interaction Compiler selects present/confirmation/defer/no-op;
5. CFR remains separate authority boundary;
6. provider returns verified receipt and task state updates.

v0.20 implements reference contracts for the ledger, Interaction Compiler and active-transduction policy. It does not include live sensors, a trained decoder, distributed persistence, physical display/actuator or provider execution.

Release test gate: compileall; full pytest; schema/catalog JSON validation; clean-kernel notebook execution; full Python 3.10–3.13 CI; independent red-team review of stale evidence, conflicting inputs, unauthorized high-consequence intents, no-op/defer and clock uncertainty.

Next node v0.21: resolve NEMAR nm001812 event annotations, reproduce nm001437 facial sEMG baseline, run signal-only decoder first, add receiver metadata and one optical simulation/bench requirement. No receiver hardware claim until real board/electrode measurement.
