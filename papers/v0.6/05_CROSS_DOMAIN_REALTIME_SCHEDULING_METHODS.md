# Cross-Domain Real-Time Co-Design for ORANTHRA: Workload Contracts, Freshness and Thermal Admission

**Manuscript status:** methods proposal / pre-experimental.  
**Evidence status:** literature-supported framing and analytical proposal; no implementation or experimental result is claimed.

## Abstract

Spatial-computing systems combine optical output, high-rate sensing, inertial estimation, optional eye and biosignal acquisition, asynchronous inference, local control, rendering, radio transport and thermal/power constraints. Treating these as independent subsystems hides resource interference: a renderer or payload burst can delay sensing, shared memory can block command service, and sustained power can reduce accelerator throughput through thermal throttling. Average utilization and isolated kernel latency therefore do not establish end-to-end temporal correctness.

We propose a cross-domain workload contract for ORANTHRA that represents sensor, inference, rendering and control work as a precedence-coupled task graph with explicit releases, deadlines, source-time uncertainty, data freshness, resource-domain demand, operating corners, criticality and evidence lineage. The method combines resource-specific admission, bounded queues, Age of Information (AoI), cross-clock uncertainty gates, thermally conditioned execution estimates and explicit degraded modes. It preserves an independent local hardware safety path rather than assigning physical authority to an application scheduler.

The contribution is a testable engineering method, not a new scheduling theorem. Classical uniprocessor schedulability results are retained only within their assumptions; heterogeneous accelerator, memory, DMA, network and display paths require domain-specific service models and end-to-end measurements. We define hypotheses, falsifiers and a P0 bench protocol to compare the method against priority-only and receive-time-only baselines.

**Keywords:** spatial computing; real-time systems; heterogeneous SoC; workload admission; Age of Information; clock uncertainty; thermal-aware scheduling; fault containment; motion-to-photon.

## 1. Problem statement

A wearable spatial system is not one periodic renderer plus a collection of peripheral devices. It is a multi-rate cyber-physical workload with shared physical resources and feedback dependencies. The camera and IMU acquire world state; optional eye and neural/somatic sensors generate other observations; calibration binds those streams to frame and optical geometry; inference proposes interaction state; deterministic guards validate commands; rendering and scanout create photons. Host offload, radio, DMA and memory traffic may enter or leave at multiple points.

Three timing questions must be distinguished:

1. **Execution latency:** how long a stage consumes its assigned compute/service resource.
2. **End-to-end latency:** elapsed time from a declared physical or capture event to its observable result.
3. **Information freshness:** how old the source state is when a consumer acts on it.

A system may have short average stage execution but long queue residence, old data and poor tail response. It may also have a short capture-to-render time while joining streams whose capture clocks are not sufficiently aligned. Those are different failure modes and require separate metrics.

The v0.6.0 product profiles already expose power, mass and provisional timing conflicts as scenario arithmetic. The v0.6.1 metrology supplement adds transform covariance, clock-to-space coupling and thermal geometry invalidation. This methods increment connects those constraints to run-time workload admission and overload behavior.

## 2. Related work and limits of transfer

Liu and Layland established foundational periodic-task scheduling results for a single processor under explicit assumptions about task independence and execution behavior. Those results are indispensable baselines, but they do not by themselves prove deadlines for a heterogeneous CPU/GPU/NPU pipeline with shared memory, DMA, radio and thermal throttling.

Age of Information formalizes freshness of the most recently received source update. It complements packet delay and end-to-end latency, especially for state-estimation and control consumers. In ORANTHRA, freshness must also carry timestamp uncertainty and reset epoch; receive-time-only accounting is inadequate when sources have independent clocks.

Thermal-aware real-time scheduling on heterogeneous multiprocessors is an established research area. Prior work considers precedence, DVFS, energy and peak-temperature constraints. A December 2026 mixed-criticality study further treats thermal and energy-aware scheduling on heterogeneous multiprocessors. These works motivate explicit thermal operating corners, but their platform and task assumptions must be checked before any result is transferred to the ORANTHRA topology.

Motion-to-photon research demonstrates that the physical path can be instrumented and that extremely low latency depends on the specific display, sensing and FPGA architecture. A separate photosensor-based HMD study reports strong workload sensitivity. Neither result supplies an ORANTHRA requirement; both argue for measuring photons rather than trusting software timestamps alone.

## 3. System model

Represent the work for one task instance by a dependency graph \(G=(V,E)\). Each node \(i\) has release \(r_i\), relative deadline \(D_i\), jitter \(J_i\), service demand \(C_i\), criticality \(\kappa_i\), resource vector \(\Gamma_i\), preemption behavior \(\pi_i\), freshness constraints \(F_i\) and evidence lineage \(\mathcal E_i\).

Resource domains are typed rather than collapsed into a single “utilization” value:

\[
\Gamma_i =
(C_i^{CPU},C_i^{GPU},C_i^{NPU},C_i^{DSP},
B_i^{DMA},B_i^{mem},B_i^{link},P_i,\Theta_i).
\]

The dimensions and measurement boundaries differ. A memory-bandwidth budget, for example, must account for repeated render reads, copies, DMA traffic and cache effects, not merely sensor input bytes.

A dependency edge can require predecessor completion, a particular input revision, a synchronized temporal join or an action receipt. Concurrent branches may overlap; the join point is determined by the latest required predecessor plus synchronization and queueing cost. This is why adding all nominal stage allocations is neither a reliable proof nor a correct estimator unless the dependency/overlap graph is known.

## 4. Freshness-aware event-time joins

An observation retains its source capture time \(\hat t_i\), conservative uncertainty \(u_i\), clock epoch \(e_i\), sequence/counter, calibration identifiers, quality state and content/configuration hash.

At a decision time \(t_d\), a conservative upper bound on age is

\[
A_i^+=t_d-\hat t_i+u_i+u_d.
\]

A consumer with freshness limit \(A_{max}\) rejects the observation if \(A_i^+>A_{max}\). Two stream observations may be fused only when

\[
|\hat t_i-\hat t_j|+u_i+u_j\le\Delta_{max},
\]

provided \(u_i,u_j\) are conservative absolute bounds. If they are standard deviations, a confidence-level and covariance model must replace the bound. A reset changes the epoch and invalidates cross-epoch joins until a new clock mapping is qualified.

AoI is not a replacement for latency. We measure both AoI at the consumer and the physical end-to-end interval. The first captures source freshness; the second captures the system response.

## 5. Resource-specific admission

For a constrained-deadline sporadic task set on one preemptive processor, the classical demand-bound function can be written

\[
dbf_i(t)=
\max\left(0,\left\lfloor\frac{t-D_i}{T_i}\right\rfloor+1\right)C_i.
\]

This test is used only when its assumptions match the modeled CPU task set. It cannot establish schedulability for a full heterogeneous product system.

For each resource \(r\), a candidate engineering admission inequality is

\[
D_r(I)+B_r(I)+X_r(I)\le S_r(I)-H_r(I),
\]

where demand, blocking, interference, available service and reserved headroom are evaluated over intervals \(I\) appropriate to that domain. The inequality is a bookkeeping abstraction; each resource requires an appropriate analytic or measured service model. GPU non-preemptive kernels, memory arbitration, DMA ownership, link burst service and display scanout must be included explicitly.

The admission decision is conjunctive. A workload is accepted only when all required resource domains remain feasible, its temporal constraints are satisfiable, the critical reserve remains available and the thermal/power envelope remains qualified. Averages cannot hide one overloaded domain.

When admission fails, the scheduler chooses from explicitly allowed responses: defer, reject, reduce noncritical rate/resolution, shorten the model or context, offload noncritical work, or transition to a declared degraded mode. It does not weaken local safety or command authority.

## 6. Thermal coupling and mixed criticality

A reduced multi-node thermal model is

\[
C_\theta\dot{\vartheta}=P(t)-K_\theta\vartheta,
\]

where \(\vartheta=T-T_{amb}\). The model must be identified from measured temperature and power traces and evaluated on held-out cycles. It is not a substitute for component limits, enclosure boundary conditions or qualified safety protection.

Service demand depends on operating state:

\[
C_i=C_i(f,T,\chi,\mathcal C),
\]

with effective service \(f\), temperature \(T\), contention \(\chi\) and configuration \(\mathcal C\). Execution time must be characterized at thermal steady state and under throttled conditions. A cold-start peak benchmark is not a conservative bound for a sustained wearable load.

The local safety path is outside the application scheduler. Control-critical and capture workloads receive reserved service. Inference, optional eye sensing, model updates and bulk payload are shed first. A predictor may select among qualified modes but cannot override an independent thermal or optical interlock.

## 7. Proposed ORANTHRA service model

| Service class | Typical workload | Admission / failure policy |
|---|---|---|
| Independent safety hardware | Source disable, watchdog, brownout latch | Dedicated path; application scheduler absent |
| Control-critical | Cancel, validate command, command receipt | Reserved capacity; expiry and reconciliation |
| Time/event | Clock transfer, epochs, trigger and calibration health | Reject invalid joins |
| Capture/stabilization | Camera/IMU acquisition and essential tracking | Bounded queues; explicit loss and age |
| Interaction/render | Task inference and display composition | Deadline/freshness gates; safe degradation |
| Optional inference | Neural/somatic model, context enrichment | Abstain, defer, offload or reduce rate |
| Best effort | Bulk sync, logs, training and large payload | Rate limited; shed under overload |

Priority is necessary but not sufficient. The design must bound non-preemptive sections, DMA and memory interference, interrupt masking and shared-power throttling. Physical partitioning and QoS are preferred where the selected SoC supports them and evidence justifies them.

## 8. P0 experimental protocol

P0 uses an external workstation and power source, rigid fixtures, a common hardware trigger, a photodetector and calibrated thermal/electrical measurement. This configuration isolates the timing and contract problem before the mass and power constraints of a wearable.

The primary path starts with conventional control plus IMU. Optional modalities are added one at a time. Every trial records capture event, source clock and epoch, timestamp uncertainty, acquisition and DMA boundaries, task start/end, queue residence, accelerator/fence events, radio/host behavior, render and scanout, measured photons, per-rail power, thermal state, command validation and receipt.

Compare:
- baseline A: priority-only scheduling with the same hardware resources;
- baseline B: receive-time-only synchronization/fusion;
- candidate C: resource-specific admission, bounded queues, freshness gates and thermal-corner service estimates.

The comparison must be matched for hardware, workload, thermal state, logging and task success. Do not compare a reduced candidate workload against a heavier baseline and call the result an improvement.

Required outcomes include p50/p95/p99 and observed maximum physical latency, AoI at each critical consumer, temporal join rejection, missed/late frames, sample loss, command/cancel delay, queue occupancy, resource interference, energy per accepted task, temperature, mode transitions and task completion. Report confidence intervals and uncertainty, not only mean values.

Faults include burst payload, GPU/memory saturation, radio congestion, host loss, thermal ramp, clock reset, DMA overwrite, AFE saturation, camera obstruction, queue overflow, brownout and lost acknowledgement after side effect.

## 9. Hypotheses and falsification

- **H1:** resource-specific admission plus bounded queues reduces tail latency and stale-output incidence versus priority-only service under matched mixed load.
- **H2:** AoI and clock-uncertainty joins reduce temporally incoherent fusion versus receive-time-only joins.
- **H3:** thermal-corner execution characterization predicts overload transitions better than cold-start profiling.
- **H4:** reserved control service and independent safety hardware preserve cancellation and source-disable behavior during payload saturation.

Falsification includes no material improvement over simpler priority/configuration controls, unacceptable starvation or mode oscillation, failure on held-out thermal cycles, or instrumentation overhead larger than the measured benefit.

## 10. Evidence and limitations

This manuscript defines a proposed method and experiment, not a result. The schema and experiment cases are intended to make each workload declaration auditable. The model is not yet mapped to a selected SoC, memory controller, GPU scheduler, DMA implementation or qualified thermal envelope.

No real-time guarantee, optical performance, neural benefit, battery runtime, thermal safety, hardware superiority or user outcome is asserted. An observed maximum from finite trials is not WCET. A synthetic trace is not a physical bench trace. A local software test is not a calibrated hardware result.

## References

1. C. L. Liu and J. W. Layland, “Scheduling Algorithms for Multiprogramming in a Hard-Real-Time Environment,” *Journal of the ACM* 20(1), 46–61 (1973). https://doi.org/10.1145/321738.321743
2. R. D. Yates et al., “Age of Information: An Introduction and Survey,” *IEEE Journal on Selected Areas in Communications* 39(5), 1183–1210 (2021). https://doi.org/10.1109/JSAC.2021.3065072
3. J. Zhou et al., “Thermal-aware correlated two-level scheduling of real-time tasks with reduced processor energy on heterogeneous MPSoCs,” *Journal of Systems Architecture* 82, 1–11 (2018). https://doi.org/10.1016/j.sysarc.2017.09.007
4. Y.-W. Zhang, J.-P. Ma and Z. Gu, “Thermal-aware and energy-efficient scheduling for semi-clairvoyant mixed-criticality systems on heterogeneous multiprocessors,” *Sustainable Computing: Informatics and Systems* 52 (December 2026), Article 101437. https://doi.org/10.1016/j.suscom.2026.101437
5. P. Lincoln et al., “From Motion to Photons in 80 Microseconds: Towards Minimal Latency for Virtual and Augmented Reality,” *IEEE Transactions on Visualization and Computer Graphics* 22(4), 1367–1376 (2016). https://doi.org/10.1109/TVCG.2016.2518038
6. “Photosensor-Based Latency Measurement System for Head-Mounted Displays,” *Sensors* (2017). https://pmc.ncbi.nlm.nih.gov/articles/PMC5470788/
