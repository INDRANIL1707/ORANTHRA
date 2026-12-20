# AIE DSP completion: resampling, VAD and timing

This increment complements the existing sample-indexed packet assembler and chunk-invariant log-mel frontend; it does not replace either subsystem.

## Additions
- `StreamingLinearResampler`: mono, stateful, phase-preserving linear interpolation, explicit one-sample lookahead, portable snapshot/restore and input/output sample/rate provenance.
- `AdaptiveEnergyVAD`: untrained energy baseline with adaptive noise-floor estimate and entry/exit hysteresis.
- `measure_aie_frontend`: local CPU processing duration plus optional capture-to-start timing, only if the caller labels the capture timestamp as host-monotonic.
- The streaming-prefix test now checks that fewer-than-one-frame input produces an empty feature batch; non-contiguous chunks must still raise.

## Semantics and limits
A resampler emits interpolated samples only when required lookahead exists. Flush emits the final endpoint only if the output grid lands there. Linear interpolation is a correctness baseline, not an anti-aliased production resampler. The energy VAD is not trained and does not suppress noise. Timings measure a Python frontend component, not sensor-to-command latency.

## Acceptance
The AIE tests cover existing packet assembly, explicit gaps, log-mel features, streaming snapshots, resampler chunk invariance and resume, invalid samples, VAD hysteresis, and the timing clock-domain guard. GitHub Actions runs the tests on Python 3.10–3.13.


## Queue and metadata bounds
The assembler now has separate per-stream and aggregate pending-packet limits, a total pending-sample budget, a maximum stream registry, and a bounded recent packet/sequence replay window. Atomic admission failures leave both queue and sample accounting unchanged. `close_stream` releases cursor/format and stream-associated replay state, and may be called only after pending packets have been drained. A reconnect should use a new stream identifier when the caller needs to distinguish an old epoch.
