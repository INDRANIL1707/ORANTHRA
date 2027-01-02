# RDC — External Scientific Review Brief

**Programme:** Relational-Dynamical Computing (RDC)  
**Status:** independent research programme; no physical processor claim  
**Prepared:** 24 December 2026  
**Purpose:** invite technical criticism of a bounded mathematical and physical-computing question.

## 1. Research question

Can a physical computational substrate be described and engineered as a relation-conditioned state-transition process in which the physical state, programmable interactions, observable output and successor state are treated as one coupled computational object?

The long-term RDC architecture is multi-physics and systems-level. Photonic field computation, information geometry and photonic relational dynamics are central research directions, but the design is not restricted to photonics, quantum devices or neuromorphic hardware. Candidate physical mechanisms must be compared under the same computational and physical contract.

## 2. Mathematical contract

For a declared finite state space S, action/configuration family A, output space Y and successor state s', an operation is represented by a joint kernel:

\[
Q_a(s;y,s')=P(Y=y,S'=s'\mid S=s,A=a).
\]

The reason for retaining the joint law is that the measured output and the remaining physical state may share the same disturbance. Separate output and transition marginals do not determine their dependence unless conditional independence is justified.

A candidate quotient map \(\phi:S\to Z\) should preserve the probability of each immediate output and successor quotient class for every pair of states mapped to the same quotient state and every admitted action:

\[
\sum_{s':\phi(s')=z'}Q_a(s;y,s')
=
\sum_{s':\phi(s')=z'}Q_a(\tilde{s};y,s')
\quad\text{whenever }\phi(s)=\phi(\tilde{s}).
\]

This is a finite-state predictive-congruence condition for the declared action/output family. It does not by itself prove minimality, physical realizability or superiority over existing architectures.

## 3. Why this matters physically

The architecture treats:
- local physical state as an operand and possible working memory;
- relational support and coupling configuration as part of the executable process;
- physical interactions as the state-transition mechanism;
- readout and successor state as jointly generated;
- persistent material/device parameters as unknown but persistent across operations, rather than independent noise redrawn each step;
- calibration and reconfiguration as state-changing actions with possible future consequences.

For photonic resonator networks, a useful question is whether the coupled optical field and resonator configuration can realize a controlled stateful transition, not merely a one-pass transform or a reservoir readout. Equivalent state/interaction contracts should also be evaluated for electronic, ionic, magnetic, ferroelectric and mixed-signal candidates.

## 4. Existing computational evidence

The accessible RDC Frontier Research v0.2 package was freshly tested on 24 December 2026:
- 28 Python tests passed;
- the deterministic reference experiment executed;
- the Python thermal model and an independently implemented C++20 two-node oracle agreed to maximum absolute difference 1.60×10⁻¹⁴, below a 5×10⁻¹² tolerance.

The finite package contains joint-kernel quotient tests, persistent-parameter retention, observation-conditioned belief/action choice, a finite organisation dual-control witness and an illustrative thermal model.

These are finite exact/software and illustrative numerical results. The thermal coefficients are not measured device parameters. No RPE/RCF device, photonic circuit, physical state-transition law, physical energy advantage or fabricated processor is claimed.

## 5. Proposed decisive experiment

A suitable first physical experiment should measure, for each controlled operation:
1. the pre-operation state/configuration;
2. the control action and coupling configuration;
3. the output observation;
4. the post-operation physical state;
5. calibration, temperature, noise and device-history metadata.

The experiment should estimate the joint output/successor-state law, not only its marginals. It should compare:
- a one-pass optical transform;
- a conventional photonic reservoir/neuromorphic reference;
- a stateful programmable coupled network;
- an optimized digital reference implementing the same declared workload.

The first workload should be a small stateful temporal computation with explicit input, output, update and error semantics. Report task correctness, predictive discrepancy, state retention/drift, repeatability, latency, energy by component, calibration and reset cost. The experiment should be rejected or narrowed if the measured device cannot expose or control the state variables required by the model.

## 6. Questions for an external reviewer

1. Is the joint-kernel contract the correct general semantic object for a physical operation, or are additional variables needed for hidden environment/device state?
2. Which existing theories—probabilistic bisimulation, strong lumpability, predictive-state representations, computational mechanics or open dynamical systems—already cover the proposed quotient condition?
3. What is the smallest useful physical stateful workload that distinguishes this approach from a one-pass optical transform or ordinary reservoir?
4. For nonlinear photonic resonator networks, which internal variables and readout channels can be jointly measured with sufficient temporal resolution?
5. What would be the fairest baseline and the clearest falsification criterion?

## 7. Intended reviewer fit

For a photonics-focused review, the first contact is Midya Parto / Parto Lab (UCF CREOL), whose work includes nonlinear photonics, resonator networks and photonic information processing. The request is not for endorsement of RDC as a whole; it is for critique of the proposed stateful photonic experiment and its comparison baseline.

## 8. Evidence boundaries

**Established in the current package:** finite exact rational software semantics and tests; a CPU numerical reference; a C++20 cross-implementation check for the declared thermal example.

**Proposed:** mapping the abstract process contract to a photonic or other physical device; physical measurement of joint output/successor state; multi-physics architecture comparison.

**Not established:** physical novelty, manufacturability, energy/performance advantage, device-level state retention, scalable interconnect or a complete processor.
