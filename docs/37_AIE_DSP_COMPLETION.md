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


## Aggregate buffering and replay metadata
The sample assembler now bounds aggregate pending packets and samples across streams, not only the per-stream reorder queue. It also caps distinct active streams and keeps only a configured recent replay window. Admission under pressure is atomic. `close_stream` releases cursor, format and stream-associated replay state after buffered packets have been drained; callers should start a new stream identifier for a new device epoch when separation is required.


## CI source acquisition
This repository uses SHA-256-format Git object identifiers, which currently causes the standard checkout action in a SHA-1-initialized runner to fail with an object-format mismatch. The workflow therefore downloads the branch ZIP from the authenticated GitHub API and runs the same compile/test commands from the extracted source. This is an environment/repository-format accommodation, not a test bypass.
