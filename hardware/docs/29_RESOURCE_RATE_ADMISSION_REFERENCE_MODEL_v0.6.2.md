# ORANTHRA Resource-Rate Admission Reference Model v0.6.2

**Status:** CPU reference implementation for sustained-rate screening; submitted for review. Not a scheduler, deadline proof, WCET estimator or heterogeneous-system schedulability certificate.

## Purpose

The architecture contract in section 7 of document 27 defines per-domain workload demand, reserved service, blocking and interference. The first implementation deliberately covers the narrowest part that can be made deterministic without a selected SoC: sustained native-unit demand against a declared rate envelope.

For task \(i\), resource \(r\), native resource quantity per release \(q_{i,r}\), and declared minimum inter-arrival interval \(T_i\):

\[
\lambda_{i,r}=\frac{q_{i,r}}{T_i}.
\]

For a resource envelope with service capacity \(C_r\), reserved fraction \(\rho_r\), fixed overhead \(O_r\) and interference allowance \(X_r\):

\[
S_r^{available}=\max(0,C_r(1-\rho_r)-O_r-X_r).
\]

The sustained-rate screen compares:

\[
\sum_i\lambda_{i,r}\le S_r^{available}
\]

independently for every declared resource. Units are native additive units per second: for example CPU service nanoseconds per second, bytes per second or frames per second. A resource domain cannot be combined with another domain by summing unlike units.

## API

Module: hardware/models/realtime_admission.py

- ResourceDemand: resource ID, native amount consumed per release, unit and evidence class.
- WorkloadTask: task ID, minimum inter-arrival interval, resource demands, criticality and optionality.
- ResourceEnvelope: resource ID, native service capacity per second, reserved fraction, fixed overhead, interference allowance, evidence class and operating corner.
- evaluate_rate_envelope(tasks, envelopes): produces per-resource demand, available service, headroom, contributing tasks and one of the explicit outcomes below.

## Outcomes

| Status | Meaning |
|---|---|
| RATE_FEASIBLE_UNDER_DECLARED_EVIDENCE | Every modeled sustained-rate domain fits and demand/capacity entries are marked MEASURED or ANALYTICAL_BOUND. |
| CONDITIONAL_RATE_FEASIBLE_ASSUMPTIONS | The sustained-rate screen fits, but one or more inputs are simulated, assumed or source claims. |
| OVERLOADED_RATE_ENVELOPE | At least one modeled resource's offered rate exceeds its available service. |
| NOT_MODELED_RESOURCE | A workload demands a resource for which no service envelope was provided. |

A unit mismatch, duplicate ID, non-finite number, negative demand, invalid reserve or incomplete task declaration raises ValueError. The model does not silently coerce a missing resource into spare capacity.

## Scope and limitations

The implementation checks an average/sustained rate envelope only. It does not evaluate:
- release jitter, bursts or arbitrary arrival curves;
- precedence DAGs, synchronization, blocking or queue residence;
- per-task deadlines, response-time analysis, EDF/RM or mixed-criticality scheduling;
- accelerator preemption, shared-cache/memory interference, DMA arbitration or link service curves;
- thermal state, power transients, throttling or optical/mechanical constraints;
- command authority, local safety functions or hardware interlocks.

Optionality and criticality are retained in the report; the model does not automatically shed tasks or schedule safety tasks. The hardware safety path remains outside application admission. MEASURED demand is not WCET unless the measurement method actually establishes a worst-case bound. The result is therefore a necessary planning screen under a declared rate model, not a sufficient condition for system correctness.

## Synthetic regression fixtures

The unit tests use deliberately synthetic capacities and task demands to exercise arithmetic, headroom, multi-resource isolation, missing-resource rejection, unit mismatches and evidence downgrading. These numbers are test fixtures only; they are not ORANTHRA product requirements or measured platform capacities.

The authoring environment ran the focused module suite with Python 3.13.5: 22 tests passed. The files also parse against Python 3.10 grammar. This is local module-level evidence only; the repository-wide suite and GitHub Actions checks remain deferred until the account's included compute allowance resets.

## Contract adapter and unit discipline

Module: hardware/models/realtime_contract_adapter.py

The adapter consumes a v0.6.2 workload contract after separate JSON Schema validation. It maps each supported domain into a native additive unit and reports unsupported resources explicitly.

| Contract capacity unit | Internal native quantity | Conversion |
|---|---|---|
| ns_per_window | ns | quantity × 1e9 / window_ns |
| bytes_per_window | bytes | quantity × 1e9 / window_ns |
| bytes_per_second | bytes | direct |
| jobs_per_second | jobs | direct |
| frames_per_second | frames | direct |
| milliwatts | mW·s/release | paired with average mW demand over the declared task interval |

Demand expressed as ns_per_release or bytes_per_release remains per-release; average bytes/s, frames/s, jobs/s and mW are integrated over the task's declared minimum inter-arrival. The resulting rate units are reported explicitly. Resource and demand units are constrained by domain allowlists.

A thermal zone is not an additive resource: degrees Celsius is a state/limit and remains outside this rate screen. A contract with unsupported resources returns PARTIAL_RATE_SCREEN. If every declared resource is non-additive, the screen returns NOT_MODELED_RESOURCE with an empty additive result rather than fabricating a feasible result. Missing resource IDs remain explicit.

The schema requires per-resource reserved headroom, fixed overhead, interference allowance, evidence references for measured/analytical values, explicit task optionality, and event-source minimum inter-arrival. These conditions keep unknown assumptions visible; they do not establish a theorem.

Focused local verification after adapter implementation: 37 tests passed on Python 3.13.5; Python 3.10 grammar parsing passed. This is authoring-environment evidence only; repository-wide CI and GitHub Actions remain deferred. The unit fixtures are synthetic, not ORANTHRA platform requirements.

The adapter does not validate deadlines, precedence, bursts, queues, blocking, accelerator interference, clock/AoI joins, thermal dynamics, power transients or safety. Those remain separate work packages.
