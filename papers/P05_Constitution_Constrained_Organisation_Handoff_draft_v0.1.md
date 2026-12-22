# Constitution-Constrained Organisation Handoffs for Reciprocal Human–World–Compute Systems

**Status:** technical methods draft; no system advantage or new physical computation result claimed.  
**Version:** 0.1 · 22 December 2026

## Abstract

Adaptive computing architectures increasingly expose software to heterogeneous devices, sensors, models and resource schedulers, while physically organized computational substrates introduce persistent process state, active couplings, thermal history and configuration dynamics. A naive interface that treats a physical substrate as a stateless accelerator hides precisely the state needed for safe and reproducible operation. We propose a typed, reference-only bridge between a Reciprocal Human–World–Compute (RHWC) state model and a richer Relational-Dynamical Computing (RDC) machine-state model. The bridge preserves constitution, current organisation, persistent physical parameters, epistemic beliefs, causal history, calibration, resource/thermal state and authority as distinct references. Model-originated organisation proposals are checked for epoch freshness, constitution compatibility, calibration validity, rollback availability and resource limits, then admitted only for independent supervisor review. We specify a schema, executable pre-check reference and falsifiable conformance programme. The contribution is an explicit interface method; novelty and practical benefit remain to be established against ordinary orchestration and scheduler APIs.

## 1. Problem

Conventional provider APIs typically describe an operation, a target device and resource hints. They are insufficient when the backend's current process organisation, topology, thermal memory and calibration state affect the result. Conversely, an adaptive substrate must not let a predictive model rewrite its own constitution or grant itself authority. The interface must transfer enough state to make the proposal auditable without exporting large physical arrays over the control plane.

## 2. State models

RHWCC uses S_H=(B,W,T,M,U,P). The RDC whole-machine state distinguishes operational process state X; relational topology K; physical embedding L_phys; active coupling configuration Γ; mediator state Z; persistent device parameters Θ; belief β; task-conditioned predictive state H_pred; calibration U_cal; canonical and event memory; resources/faults R,F; authority A; current organisation Ω; and constitution C.

The adapter is a partial relation φ between typed references, not a bijection. It preserves non-equivalent roles: actual device parameters Θ are not belief β; semantic topology K is not physical adjacency L_phys; constitution C is not user permission; predictive state H_pred is not task definition; and current organisation Ω is not a model instruction.

## 3. Proposal semantics

A proposal identifies source model receipt, base organisation epoch, constitution digest, target scope, configuration, expected benefit/uncertainty, predicted joint-trace reference, estimated energy/peak temperature/memory/latency, calibration epoch, rollback reference and expiry. A deterministic pre-check may reject stale or non-admissible proposals. Passing is not authorization; the external supervisor and physical interlock remain separate.

## 4. Resource and thermal accounting

The first guard checks declared scalar envelopes. It does not certify a trajectory. For a passive n-node thermal reference, C θdot=p−(D_h+L_g)θ and stored-energy change is E_input−Q_boundary. Two placements with equal total energy can have different local peak temperatures. A later proposal revision should include a time-indexed thermal trajectory and parameter-belief reference whenever the planning horizon is long enough for thermal coupling to affect feasibility.

## 5. Evaluation

Compare three implementations: (i) stateless provider scheduling; (ii) RHWCC-only resource policy; (iii) constitution-aware organisation proposal with thermal/history references. Use an exhaustive finite-horizon oracle for the bounded deterministic case and a separate belief-space planner for hidden parameters and disturbances. Report accepted-task utility, resource expenditure, peak local temperature, deadline misses, unsafe/stale proposal rejection, rollback completion and recovery latency. Include mirrored geometry/heat cases, configuration churn, clock reset, calibration invalidation and fault injection. All systems share identical workload, resource boundary and initialization.

## 6. Falsifiers and limitations

The bridge is not justified if the extra state/validation overhead does not improve feasibility, recovery or task quality over a simpler scheduler; if resource envelopes are insufficient for delayed thermal dynamics; or if the adapter cannot preserve causal joint outcomes. This draft contains no Lean proof, production trust service, deployed supervisor, trained model, physical device or measured advantage.
