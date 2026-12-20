# ORANTHRA

## Audio Input Engine (AIE)

The `development/v0.7.6-aie` line has sample-indexed packet assembly, explicit gaps, log-mel/RMS/zero-crossing/clipping features, and a chunk-invariant streaming frontend. This completion branch adds resampling provenance, a non-trained adaptive energy-VAD baseline, portable resampler state, and CPU processing-time instrumentation. These are audio preprocessing primitives; they do not perform intent inference or issue commands.

Run the AIE checks after installing `numpy` and `pytest`:

```bash
PYTHONPATH=src python -m pytest -q
python -m compileall -q src tests
```

CPU reference only: no microphone driver, trained VAD/ASR, noise suppressor, GPU implementation, or hard-real-time claim. See `docs/37_AIE_DSP_COMPLETION.md`.

## GIE/CIE input contract work

The agentic/v0.13.0-gie-cie-adapters branch adds calibrated gesture and conventional-input observations plus bounded event-time ingress. GIE normalizes detector labels and optionally transforms device coordinates; CIE accepts normalized key codes and pointer/touch/wheel events without a raw-text field. Clock uncertainty, calibration validity, sequence gaps, replay, backpressure and late-event handling are explicit. No adapter emits executable commands.
