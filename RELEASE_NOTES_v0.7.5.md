# ORANTHRA v0.7.5 — AIE log-mel frontend

This patch adds a deterministic audio feature frontend to the AIE research path.

- Decodes no media itself; accepts already-decoded mono or multichannel PCM.
- Normalizes signed/unsigned integer PCM and validates floating PCM in [-1,1].
- Applies explicit channel mixing, pre-emphasis, Hann framing, real FFT and a triangular mel filterbank.
- Emits log-mel energy, log-RMS, zero-crossing rate and clipping fraction.
- Preserves first-sample index and frame-time metadata, with optional final partial-frame padding.
- Adds a JSON Schema for the frontend configuration and a synthetic-feature regression suite.

## Limits

This is not a microphone driver, resampler, VAD, denoiser, beamformer, ASR, diarization or speech-intent model. The frontend must receive contiguous sample intervals only; packet gaps remain upstream stream metadata rather than being filled with fabricated zeros.

The full local v0.7.5 source distribution, test suite and wheel are provided separately in the release artefacts. This Git branch currently contains the release note, not the complete local source tree.
