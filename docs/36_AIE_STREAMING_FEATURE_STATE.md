# AIE streaming feature state

AIE is responsible for audio ingress and audio-specific preprocessing. It is not the IIPE intent classifier or a speech-to-command shortcut.

The v0.7.6 reference adds:
- Sample-indexed packet identity and stream sequence deduplication.
- Bounded packet reordering with overlap, late and backpressure outcomes.
- Explicit missing-sample intervals on flush; no gap is silently converted into silence.
- Integer/floating PCM conversion and explicit channel mixing.
- Log-mel energy, log-RMS, zero-crossing and clipping feature vectors.
- A streaming frontend with overlap buffering, pre-emphasis state across chunk boundaries, absolute sample indices and validated portable snapshots.

The streaming frontend rejects non-contiguous chunks. The owner of the audio stream must surface the gap and begin a new epoch or use a future gap-aware state transition. The frontend is CPU reference code and does not provide a real-time deadline guarantee.

No microphone driver, resampler, VAD, denoiser, beamformer, ASR, diarization, speech-intent model or real-user speech result is included. Synthetic tests establish software plumbing only.
