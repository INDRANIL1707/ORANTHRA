# ORANTHRA Product Interfaces, Budget Closure and Calibration — Review v0.6.0

Status: engineering method proposal. Scenario calculations are derived from analyst-selected assumptions, not device measurements.

## Product interface closure

A product claim must join sensor capture, calibration, time alignment, compute/inference, command authorization, optical output, power, temperature and final receipt in one correlated trace. Each interface is assigned a stable identifier and carries units, layout, timing semantics, source/destination, configuration revision, calibration lineage, failure behavior and verification method.

Four planes remain distinct even if the same connector carries more than one:
1. Payload: camera/eye frames, biosignal blocks, IMU samples, image/tensor buffers and rendered content.
2. Command/control: bounded commands, configuration, cancellation, capability, health and receipts. Reserve capacity; bulk video must not starve cancellation or safe disable.
3. Time/event: original device capture tick, clock ID/epoch, mapping revision, uncertainty, sequence counter and event/trigger relationships.
4. Power/reset/safety: brownout/reset, watchdog, independent optical source-enable, fault latch, interlock and safe state. Network connectivity is not a physical safety function.

Model output is an intent proposal with input/model hash, task revision, calibration/quality context, uncertainty, abstention and expiry. A local target-side deterministic gate validates freshness, range, authorization, capability, expected revision, reset epoch and resource leases. After a side effect with lost acknowledgement, mark the result UNKNOWN and reconcile from a receipt journal or target state before retry.

## Rate and buffering formulas

For active uncompressed video, raw rate is W × H × fps × bits_per_pixel. For biosignals, raw rate is channel count × sample rate × bits per sample. A scenario capacity estimate is raw rate × (1 + assumed overhead) / target utilization. It excludes any blanking, coding, CRC/FEC, compression, retries, packetization, burst/transaction effects or queueing unless explicitly modelled. Separate physical links must not be misreported as one aggregate bus.

For a buffer with B bytes and payload rate R bits/s, the ideal no-consumption stall is 8B/R. Real usable capacity is lower after descriptors, alignment, reserved headroom and backpressure policy. The data contract needs producer/consumer ownership, lease expiry, cache-coherence model, reset epoch, overrun flags and recovery action. Internal image operations can read/write large frames repeatedly, so count memory copies, pyramid construction, tracking, inference and render output separately.

The P2 scenario's two 1920×1080 RGB24 streams at 90 Hz contain 8.957952 Gb/s combined active-pixel payload. With the assumed 20% overhead and 70% utilization, the crude capacity ledger is 15.35649 Gb/s before unmodelled protocol and mode effects. This is a reason to inspect actual display endpoint modes and topology—not a selected PHY requirement. Biosignal rate is orders of magnitude smaller but remains sensitive to lost samples, noise and timestamp uncertainty.

## Power, mass and latency

A first-order model estimates input power as sum of rail loads divided by DC/DC efficiency; nominal runtime as battery Wh × usable fraction × conversion efficiency / rail load. Required nominal energy for runtime t is t × rail load / (usable fraction × efficiency). These equations omit battery aging/cold/peak-current derating, BMS/enclosure mass, duty-cycle variation and transient load, so the product must replace them with measured module/pack characterization.

Scenario results deliberately reject premature lock-in: P1 assumes 6.1 W rails and 4 Wh and estimates about 27.7 minutes, with a two-hour target requiring about 17.33 Wh. Its provisional latency allocation totals 21 ms against 20 ms. P2 assumes 10.35 W rails and 8 Wh, estimates about 32.6 minutes, and requires about 29.4 Wh for two hours. At the scenario's pack energy-density assumption, estimated total mass exceeds the illustrative target. These are red flags from arithmetic—not product performance predictions.

Latency budget must state which metric is being measured: input-to-display, camera-to-photon, photon-to-photon, or motion-to-photon. Use one physical stimulus and instrumented optical output (photodiode/high-speed camera) and report p50/p95/p99/max, clock uncertainty, queue state, refresh phase and operating condition. A 90 Hz refresh interval is 11.11 ms; it does not guarantee 11.11 ms motion-to-photon.

## Calibration and datasets

Use CAL-C0 reference instrument/traceability; CAL-C1 physical channel transfer; CAL-C2 clock/geometry registration; CAL-C3 model probability/uncertainty; CAL-C4 user/task adaptation; CAL-C5 environment-driven invalidation/revalidation. CMD-C0 through CMD-C3 are a separate command-authority namespace.

Raw data is immutable and content-addressed. Filtered/normalized data points to source hashes and exact transform versions. Dataset splits follow the claim: participant, session/day, device serial, donning/placement, task/scene/asset family, or separated time blocks. Random windows from one continuous recording do not independently validate cross-session or cross-user claims. Keep synthetic/simulated/public/measured-bench/measured-user/derived evidence distinct.

## Bench closure order

1. Calibrated electrical injection source and AFE/ADC noise/gain/alias/crosstalk/saturation recovery.
2. Hardware capture counters, time transforms, uncertainty, reset epochs and overrun tests.
3. Source/driver power/thermal and eye-plane optical measurement across field/pupil/spectrum/temperature.
4. Sensor-to-eye and camera-to-display transforms with covariance, reassembly and frame-flex checks.
5. Integrated trace from input event to measured photons and command receipt, including fault injection for stale data, model timeout, clock reset, host loss, buffer overrun and source-disable.
6. Locked dataset/training split audit, matched conventional baselines, uncertainty and independent reproduction.

A paper claiming calibration or performance must include instrument identity, method, measurement plane, calibration state, uncertainty/covariance, firmware/config/model hashes and exact raw-artifact hashes. No such physical dataset is claimed by this release.