# ORANTHRA Cross-Domain Real-Time Scheduling and Resource Admission v0.6.2

**Status:** candidate system contract and verification method. Not a schedulability proof for a selected SoC, not a timing guarantee, not an approved product requirement and not a safety certification. All numerical limits remain owner-selected or measurement-derived.

## 1. Why this layer is needed

The v0.6 product architecture already separates optical output, world/eye sensing, neural/somatic acquisition, deterministic local control, application compute, external compute, connectivity, calibration and evidence. The v0.6.1 metrology spine couples geometry, clocks, calibration and thermal deformation.

The remaining integration problem is resource contention across those subsystems. They share finite compute engines, memory bandwidth, DMA queues, buses, radio airtime, power rails and thermal headroom. A camera burst, neural inference job, renderer, model update or bulk upload can therefore change the timing and freshness of a seemingly unrelated interaction path.

The proposed next layer is a **cross-domain real-time contract**. It treats each workload as a time-constrained, resource-consuming dependency graph and makes admission, rejection, degradation and recovery explicit. The point is not to maximize nominal utilization. It is to preserve correct, fresh, safe interaction under bounded load and defined faults.

## 2. Boundary and invariants

The contract spans:

1. optical source / display driver / scanout;
2. outward cameras, IMU, optional eye sensing and neural/somatic acquisition;
3. capture timestamping, clock transfer, calibration and fusion;
4. tracking, scene state, interaction inference and rendering;
5. local command validation and source-control interfaces;
6. external host, radio and network transport;
7. memory, DMA, power and thermal support.

It does not move physical authority into an inference scheduler. The local safety functions remain independently implemented and reviewable.

**Invariant RT-01 — local safe authority.** Source disable, watchdog, brownout response and fault latch must remain available when the application OS, inference model, host and radio are absent. They are not best-effort software tasks competing in the application queue.

**Invariant RT-02 — bounded critical service.** Payload, logging, model training and bulk transfer may not consume the reserved capacity needed for cancellation, source disable, clock/epoch health, fault receipts or other owner-approved control-critical work.

**Invariant RT-03 — freshness over backlog.** A late sensor packet is not automatically useful because it is intact. A stream must declare whether it is FIFO, latest-valid, windowed or loss-intolerant. For replaceable state streams, stale queued samples are discarded according to a declared policy rather than replayed as if current.

**Invariant RT-04 — no false synchrony.** A join across device clocks requires valid epoch and clock-transfer records. A reset creates a new epoch. Host receive time cannot silently replace capture time.

**Invariant RT-05 — evidence-qualified admission.** An unmeasured execution estimate may support exploration, but it cannot be called a worst-case execution-time bound or used to certify a hard deadline.

**Invariant RT-06 — fail closed on unknown side effects.** If an external command may have taken effect but its receipt was lost, its state is UNKNOWN until reconciliation. Retrying it blindly is forbidden.

## 3. Unified workload model

Represent the application as a directed acyclic dependency graph for each task instance:

\[
G=(V,E).
\]

Each node \(i\in V\) has a release model, deadline, jitter, execution demand, criticality, resource-domain demand, preemption model, input freshness limit and evidence lineage:

\[
W_i=(r_i,D_i,J_i,C_i,\kappa_i,\Gamma_i,\pi_i,F_i,\mathcal E_i).
\]

- \(r_i\): periodic, sporadic or event-triggered release.
- \(D_i\): relative deadline measured from the declared release event.
- \(J_i\): release jitter bound or distribution, explicitly labelled.
- \(C_i\): execution/service demand; it is not automatically a WCET.
- \(\kappa_i\): criticality class.
- \(\Gamma_i\): vector of resource demands (CPU/GPU/NPU/DSP, DMA, memory, link, display, power and thermal zone).
- \(\pi_i\): preemption and blocking properties.
- \(F_i\): maximum acceptable source age and cross-stream skew.
- \(\mathcal E_i\): evidence class, operating corner and artifact references supporting every bound.

An edge \(i\rightarrow j\) records a dependency, not merely a preferred ordering. Edge metadata defines whether the successor needs completion, a particular data version, a time-coherent join, a command receipt or a bounded-lag update.

For each resource domain \(r\), retain its own unit and capacity model. Do not add CPU milliseconds to DMA bytes, memory bandwidth to radio bandwidth, or thermal joules to compute time. A task set is admissible only if every required domain has a justified service model and sufficient reserved headroom.

## 4. Event time, freshness and temporal coherence

Each acquired observation retains:

\[
z_i=(id_i,\hat t_i,u_i,e_i,s_i,c_i,q_i,h_i),
\]

where \(\hat t_i\) is source-clock capture time after a calibrated mapping, \(u_i\) is a declared conservative time-uncertainty bound, \(e_i\) is the clock epoch, \(s_i\) is sequence/counter, \(c_i\) is calibration lineage, \(q_i\) is quality state and \(h_i\) is the immutable payload/configuration digest.

At decision time \(t_d\), a conservative upper bound on sample age is

\[
A_i^{+}=t_d-\hat t_i+u_i+u_d,
\]

where \(u_d\) is uncertainty in the decision-time reference. A consumer requiring maximum age \(A_{max}\) accepts the observation only if \(A_i^{+}\le A_{max}\), the epoch is valid and the calibration domain is current.

For two streams with conservative absolute uncertainty bounds, a temporal join is permitted only when

\[
|\hat t_i-\hat t_j|+u_i+u_j\le \Delta_{max}.
\]

If uncertainty values are statistical standard deviations rather than conservative bounds, this inequality must be replaced with a declared confidence-level calculation and covariance model. The two interpretations must never be mixed.

Age of Information (AoI) complements end-to-end latency. For a source whose newest accepted update was generated at \(u(t)\), \(\Delta(t)=t-u(t)\). Low average transport delay does not guarantee fresh state under queueing or source starvation. Conversely, a high-rate stream can have excellent sample throughput while the newest accepted observation is already stale. Report both age and latency.

## 5. End-to-end timing is a dependency problem

For a validated display-feedback path, define the externally observable interval from a physical/capture trigger to measured change in eye-plane photons. Internal timestamps are retained at exposure midpoint, sensor readout completion, clock conversion, fusion, pose prediction, render submission, queue entry, scanout and photodetector threshold crossing.

For a precedence graph, the nominal path time is the sum of service and waiting terms along that path; concurrent branches combine at joins by the maximum completion time plus join/synchronization cost. Therefore the sum of every stage's budget is not generally the end-to-end latency, and summing overlapping stages can create a false overrun. Equally, ignoring queueing, fences, memory copies, non-preemptive sections or scanout can create a false pass.

Report:
- p50, p95, p99 and observed maximum for each declared operating condition;
- measurement uncertainty and trial count;
- missed/late frame and stale-pose rates;
- source age at fusion and at display submission;
- queue residence and blocking time by resource;
- the physical capture-to-photon trace.

An observed maximum from finite trials is not a mathematical worst-case bound. A hard guarantee requires an analytical bound whose assumptions match the implementation, or a qualified platform/vendor guarantee plus validation.

## 6. Criticality and service isolation

The following is a proposed service hierarchy, subject to the selected hardware and safety analysis.

| Plane / workload | Service rule | Failure behavior |
|---|---|---|
| Independent hardware safety | Dedicated hardware path, independent watchdog/interlock and bounded electrical response | Disable/latch safe state without application scheduler |
| Local command/control | Reserved queue, bounded messages, cancellation and receipt capacity | Reject expired/invalid work; reconcile UNKNOWN side effects |
| Time/event and calibration health | Reserved timestamp/epoch path; no unqualified clock joins | Reject stale epoch and invalidate dependent joins |
| Capture and stabilization | Bounded acquisition path and explicit sample-loss accounting | Drop or degrade according to modality contract; do not hide gaps |
| Interaction / rendering | Deadline- and freshness-aware admission with bounded queues | Use declared degraded presentation or blank unsafe overlay |
| Inference / optional modalities | Budgeted, preemptible or offloadable where possible | Abstain, reduce rate, offload or defer |
| Payload, training, logging and sync | Best effort, rate-limited and cancellable | Shed first under overload |

This hierarchy does not assume that priority alone provides isolation. A high-priority task can still be blocked by a long non-preemptive GPU kernel, DMA descriptor exhaustion, memory-controller contention, interrupt masking, shared power limits or a radio coexistence event. These blocking mechanisms must be measured, bounded or removed through partitioning and hardware QoS.

Where possible, keep safety/control on a separate microcontroller or hardware state machine; reserve descriptors and memory for control; partition DMA channels or queues; bound critical sections; cap GPU kernel duration; and ensure the source-disable path does not depend on a congestible payload fabric.

## 7. Resource admission and schedulability

For a single preemptive CPU under the constrained-deadline sporadic-task assumptions, the demand-bound function is

\[
dbf_i(t)=\max\left(0,\left\lfloor\frac{t-D_i}{T_i}\right\rfloor+1\right)C_i,
\]

for \(D_i\le T_i\). The classical processor-demand test compares aggregate demand with available processor time over relevant intervals. It is useful only when its assumptions hold: known release/deadline model, bounded execution, one defined processor, preemption/blocking assumptions and no omitted self-suspension or shared-resource interference.

It is **not** a proof for a heterogeneous CPU/GPU/NPU pipeline, shared memory, radio, DMA, display scanout or thermal throttling. Do not apply a uniprocessor utilization formula to a whole system.

For each resource domain \(r\), use a domain-appropriate demand and service model. A general engineering gate is

\[
D_r(I)+B_r(I)+X_r(I)\le S_r(I)-H_r(I)
\]

over every required analysis interval \(I\), where:
- \(D_r\): admitted workload demand;
- \(B_r\): bounded non-preemptive blocking;
- \(X_r\): interference, protocol, arbitration and conversion overhead;
- \(S_r\): justified service available in the declared operating corner;
- \(H_r\): reserved headroom for fault response, variation and owner-selected margin.

This is a bookkeeping form, not a schedulability theorem. The exact test must be selected for each CPU, accelerator, DMA, memory, link and scanout domain. For precedence-coupled heterogeneous stages, validate the end-to-end DAG with the platform's actual execution, synchronization and queue semantics.

Admit a new optional task only if:
1. its release, deadline, freshness and late-data behavior are fully declared;
2. its execution/service estimates identify whether they are measured, analytical, simulated or assumed;
3. every resource demand fits the selected mode's envelope after blocking and interference;
4. reserved critical capacity and recovery headroom remain intact;
5. its power/thermal contribution does not push the system outside its qualified operating envelope;
6. its failure/degradation policy is explicit.

If any domain fails, do not average the failure away. Reject, defer, reduce rate/resolution, choose a less costly model, move noncritical work to the host, or enter a declared degraded mode.

## 8. Thermal state changes the service envelope

Use the spatial thermal state already established in v0.6.1. For local linear analysis around an operating point:

\[
C_\theta\dot{\vartheta}=P(t)-K_\theta\vartheta,
\]

where \(\vartheta=T-T_{amb}\), \(C_\theta\) represents thermal capacitance and \(K_\theta\) represents conductive/convective coupling and boundary losses. This is a reduced model, not a substitute for measured sensor placement, contact resistance, airflow, radiation or temperature-dependent material characterization.

The execution bound is operating-corner dependent:

\[
C_i=C_i(f,T,\chi,\mathcal C),
\]

where \(f\) is effective clock/accelerator service, \(T\) is thermal state, \(\chi\) is contention and \(\mathcal C\) is configuration. Use a conservative bound over the declared qualified envelope, including thermal steady state and throttled operation—not a cold-start peak benchmark.

Thermal-aware admission may choose among already qualified modes. It must not autonomously violate display, optical, skin-proxy, battery or component limits. A predictor or model-predictive controller may recommend workload placement or rate reduction; an independent hardware protection layer retains final thermal shutdown authority.

## 9. Bounded queues and overload policy

Every queue declares capacity, owner, producer/consumer, memory footprint, maximum residence/age, overflow behavior, cancellation semantics and reset epoch.

Suggested policies by data class:
- IMU / pose state: bounded latest-valid or carefully defined sample window; preserve sequence-gap evidence.
- Camera frames: discard stale frames under a declared latest-frame policy; never silently reuse an old frame as current.
- Biosignal: preserve ordered sample blocks and gap markers; invalidate windows crossing an unapproved discontinuity.
- Command/control: reserved capacity, explicit expiry and idempotency; no silent drop of cancellation or source-disable.
- Model requests: bounded concurrency and deadline-aware cancellation; late outputs are discarded.
- Logging / upload / training: best-effort, rate-limited and first to shed.

Never use an unbounded queue to hide overload. Queue depth is part of the latency and memory budget.

## 10. Runtime operating modes

| Mode | Entry condition | Allowed behavior | Exit condition |
|---|---|---|---|
| QUALIFIED_FULL | All required clocks, calibrations, resource and thermal guards valid | Full approved workload set | Any guard loss or overload |
| DEGRADED | Optional service cannot be admitted or quality/freshness is reduced | Shed optional inference/eye sensing, lower noncritical update rate, offload or present non-world-locked feedback | Revalidated resources/calibration and hysteresis condition |
| SAFE_LOCAL | Critical sensing, clock, control or hardware health is invalid | Stop world-registered output as required; retain independent shutdown and conventional/manual control path where safe | Explicit fault clearance and required recalibration |

Transitions require reason codes and event receipts. Hysteresis prevents rapid mode oscillation. A degraded mode cannot silently weaken command authority or erase data-quality warnings.

## 11. P0 validation and instrumentation plan

P0 is the correct proving environment because it permits a workstation, bench supply, rigid fixture, common hardware trigger, photodetector and external measurement instruments without imposing wearable mass/thermal constraints.

Instrument at least:
- physical motion/trigger and sensor exposure midpoint;
- source clock, mapped reference time, epoch, uncertainty and reset reason;
- acquisition completion, DMA start/end, buffer ownership and queue residence;
- CPU/GPU/NPU/DSP start/end, preemption, synchronization/fence and memory transfer;
- network/radio transmit, receive, retry, loss and host-link state;
- renderer submit, compositor queue, display scanout and measured photon transition;
- per-rail voltage/current/power and spatial temperatures;
- command proposal, deterministic validation, output receipt, cancellation and reconciliation.

Use one immutable trace ID across records, but preserve each device's native clock and clock-transfer calibration. A single host timestamp written onto every event is not a valid synchronization method.

The first trace should exercise a conventional-control + IMU path, then add one optional modality at a time. A synthetic simulator can preflight event/queue logic, but it does not replace physical end-to-end timing or calibrated thermal measurement.

## 12. Required overload and fault experiments

| ID | Injection | Required invariant / observation |
|---|---|---|
| RT-F01 | Burst camera/display payload while issuing cancellation | Control/cancel and source-disable latency remain inside owner-approved bounds |
| RT-F02 | Long inference/GPU work and memory-bandwidth saturation | Critical capture/control service is isolated or enters declared degradation |
| RT-F03 | Radio congestion and host loss | Local control remains valid; payload is shed; unknown side effects are reconciled |
| RT-F04 | Thermal ramp to a qualified throttle corner | Execution bounds remain valid or mode transitions before deadline/thermal violation |
| RT-F05 | Clock reset during multi-sensor fusion | New epoch is created; cross-epoch joins are rejected |
| RT-F06 | DMA overwrite / descriptor starvation | Corrupt or lost payload is marked invalid; reserved control path survives |
| RT-F07 | AFE saturation / electrode contact degradation | Neural decoder abstains; conventional path remains available |
| RT-F08 | Camera obstruction / stale frame | World-registered overlay is attenuated, frozen only if safe, or disabled |
| RT-F09 | Queue overflow and deadline burst | No unbounded growth; stale jobs are dropped/deferred by policy |
| RT-F10 | Brownout / asymmetric peripheral reset | Safe output state; epoch and affected calibration dependencies are invalidated |
| RT-F11 | Sustained mixed workload across hot/cold corners | p50/p95/p99, observed max, energy per accepted task, temperatures and dropped/late outcomes are reported together |
| RT-F12 | Loss of acknowledgement after command side effect | UNKNOWN state is reconciled; no blind command replay |

Each experiment requires a pre-registered workload, operating corner, baseline, calibrated instruments, firmware/software hashes, queue and power telemetry, sample count, metric definitions, exclusion rules, raw-data hashes and independent reviewer. No scenario in this document has been run on physical hardware.

## 13. Research hypotheses and falsifiers

**H-RT-01:** explicit cross-domain admission plus bounded queues reduces tail latency and stale-output incidence under mixed workload compared with an otherwise identical priority-only baseline.

**H-RT-02:** preserving source-time uncertainty and AoI gates reduces temporally incoherent sensor joins compared with receive-time-only fusion.

**H-RT-03:** thermal-corner execution characterization predicts overload and degradation transitions more reliably than cold-start profiling alone.

**H-RT-04:** separate safety/control capacity prevents bulk payload saturation from delaying cancellation and source disable.

Reject or narrow these hypotheses if matched tests show no benefit over simpler configuration/version checks and priority scheduling, if the instrumentation overhead exceeds the benefit, if the thermal model fails held-out cycles, or if the admission policy produces unacceptable task starvation or mode oscillation.

## 14. Open decisions before numerical lock

- The first P0 proof task and the exact definition of its physical release and successful photon/interaction outcome.
- Which sensor/display streams are required versus optional for that task.
- The actual host, SoC, GPU/NPU/DSP, memory topology, DMA engine, display controller and radio endpoints.
- Owner-approved deadlines, maximum age/skew, fault-response limits and reserve margins.
- Permitted queue sizes, dropped-frame/sample policy and degraded user experience.
- Calibrated thermal nodes, limits, operating corners and qualified throttling states.
- Whether any deadline is genuinely hard, firm or soft, and the failure consequence behind that classification.

No P1/P2 numeric budget is frozen by this document. No processor, radio, optical engine, battery or neural modality is selected.

## 15. References and design context

1. C. L. Liu and J. W. Layland, “Scheduling Algorithms for Multiprogramming in a Hard-Real-Time Environment,” *Journal of the ACM*, 20(1), 46–61 (1973), DOI: [10.1145/321738.321743](https://doi.org/10.1145/321738.321743). Its classical results rely on a much simpler single-processor task model; they are not directly a heterogeneous product-system proof.
2. R. D. Yates et al., “Age of Information: An Introduction and Survey,” *IEEE Journal on Selected Areas in Communications*, 39(5), 1183–1210 (2021), DOI: [10.1109/JSAC.2021.3065072](https://doi.org/10.1109/JSAC.2021.3065072).
3. J. Zhou et al., “Thermal-aware correlated two-level scheduling of real-time tasks with reduced processor energy on heterogeneous MPSoCs,” *Journal of Systems Architecture*, 82, 1–11 (2018), DOI: [10.1016/j.sysarc.2017.09.007](https://doi.org/10.1016/j.sysarc.2017.09.007).
4. Y.-W. Zhang, J.-P. Ma and Z. Gu, “Thermal-aware and energy-efficient scheduling for semi-clairvoyant mixed-criticality systems on heterogeneous multiprocessors,” *Sustainable Computing: Informatics and Systems*, 52 (December 2026), Article 101437, DOI: [10.1016/j.suscom.2026.101437](https://doi.org/10.1016/j.suscom.2026.101437). This is a current related-work anchor, not evidence for this design.
5. P. Lincoln et al., “From Motion to Photons in 80 Microseconds: Towards Minimal Latency for Virtual and Augmented Reality,” *IEEE Transactions on Visualization and Computer Graphics*, 22(4), 1367–1376 (2016), DOI: [10.1109/TVCG.2016.2518038](https://doi.org/10.1109/TVCG.2016.2518038). The reported result belongs to that specific FPGA/DMD rig and is not a target claim for ORANTHRA.
6. “Photosensor-Based Latency Measurement System for Head-Mounted Displays,” *Sensors* (2017), [PMC5470788](https://pmc.ncbi.nlm.nih.gov/articles/PMC5470788/). It illustrates why workload-dependent physical latency measurement is necessary.

## 16. Evidence declaration

This increment is a literature-grounded architecture/method proposal. Equations and proposed contracts are analytical design material. Scenario definitions are test plans only. No scheduler implementation, formal proof, RTL, FPGA run, SoC benchmark, Blender/Isaac/Unreal simulation, physical instrument trace, power/thermal characterization or human study is claimed.

## 17. CPU reference implementation — sustained-rate screen only

A deterministic reference module and focused tests now exist:

- hardware/models/realtime_admission.py
- tests/test_realtime_admission.py
- hardware/docs/29_RESOURCE_RATE_ADMISSION_REFERENCE_MODEL_v0.6.2.md

The model computes per-task native demand rate as quantity per release divided by the declared minimum inter-arrival time, then compares the sum to a per-resource service envelope after reserve, fixed overhead and interference allowances. Resource domains are assessed independently and unit mismatches or missing envelopes fail closed.

Statuses distinguish measured/analytical-bound rate feasibility, assumption-conditioned feasibility, overload and resources that have not been modeled. Criticality and optionality remain in the report, but the model does not automatically shed, prioritize or schedule work.

The focused local test suite contains 22 cases and passed in the authoring environment on Python 3.13.5; the files parse using Python 3.10 grammar. This is not repository-wide CI and does not establish SoC feasibility. In particular, the implementation does not model queueing, burst arrivals, precedence, per-task deadlines, WCET, heterogeneous accelerator interference, thermal dynamics or safety. No product resource capacity is selected by the synthetic test values.

## 18. Contract adapter and resource-domain boundaries

The v0.6.2 contract is now mapped to the sustained-rate reference screen by hardware/models/realtime_contract_adapter.py, with focused coverage in tests/test_realtime_contract_adapter.py.

The adapter maps periodic releases by period_ns and sporadic/event-triggered releases by min_interarrival_ns. Event-triggered sources additionally require an event_source identity. Per-second demand declarations are integrated over the minimum inter-arrival interval into native per-release quantities; windowed capacity is converted to native service per second. For average power, milliwatts are integrated as milliwatt-seconds per release, so division by release interval returns an average milliwatt rate.

Thermal zones are explicitly excluded from the additive-rate screen. Temperature is a dynamic state constraint coupled to heat capacity, thermal conductance, ambient conditions, placement and time; it is never treated as a temperature-per-second capacity or as an average-power substitute. The adapter returns PARTIAL_RATE_SCREEN when thermal or any other unsupported domain exists. Unknown resource IDs and incompatible domain/unit pairs are not silently treated as spare service.

The schema now requires resource reserve, fixed overhead, interference allowance and evidence references for measured/analytical resource and demand values; it requires task optionality and a minimum inter-arrival bound for event-triggered releases. Windowed capacities require their analysis window. These are input-contract constraints, not a proof of schedulability.

The adapter result explicitly lists non-rate analyses not performed: deadline/response time, precedence, burst arrivals, queues, blocking/interference, AoI/time joins, thermal dynamics, power transients and safety interlocks. No scheduler or automatic workload shedding is implemented.
