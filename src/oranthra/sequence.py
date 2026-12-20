"""Causal CTC greedy decoding and sequence evaluation reference."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable, Sequence


@dataclass(frozen=True)
class DecodedToken:
    token: str
    frame_index: int


class CTCGreedyDecoder:
    """Collapse repeated argmax labels across chunk boundaries, then remove blanks."""
    def __init__(self, blank_token: str = "<blank>") -> None:
        if not isinstance(blank_token, str) or not blank_token:
            raise ValueError("blank_token is required")
        self.blank_token = blank_token
        self.previous_raw_token: str | None = None
        self.frames_seen = 0
        self.tokens_emitted = 0

    def decode_chunk(self, frame_labels: Iterable[str]) -> list[DecodedToken]:
        output = []
        for token in frame_labels:
            if not isinstance(token, str) or not token:
                raise ValueError("frame labels must be non-empty strings")
            frame_index = self.frames_seen
            if token != self.previous_raw_token and token != self.blank_token:
                output.append(DecodedToken(token, frame_index))
                self.tokens_emitted += 1
            self.previous_raw_token = token
            self.frames_seen += 1
        return output

    def snapshot(self) -> dict[str, object]:
        return {
            "version": "1.0",
            "blank_token": self.blank_token,
            "previous_raw_token": self.previous_raw_token,
            "frames_seen": self.frames_seen,
            "tokens_emitted": self.tokens_emitted,
        }

    @classmethod
    def restore(cls, state: dict[str, object]) -> "CTCGreedyDecoder":
        if state.get("version") != "1.0":
            raise ValueError("unsupported CTC decoder snapshot")
        decoder = cls(str(state["blank_token"]))
        previous = state.get("previous_raw_token")
        if previous is not None and (not isinstance(previous, str) or not previous):
            raise ValueError("invalid previous raw token")
        frames_seen = state.get("frames_seen")
        tokens_emitted = state.get("tokens_emitted")
        if isinstance(frames_seen, bool) or not isinstance(frames_seen, int) or frames_seen < 0:
            raise ValueError("invalid frames_seen")
        if isinstance(tokens_emitted, bool) or not isinstance(tokens_emitted, int) or tokens_emitted < 0 or tokens_emitted > frames_seen:
            raise ValueError("invalid tokens_emitted")
        decoder.previous_raw_token = previous
        decoder.frames_seen = frames_seen
        decoder.tokens_emitted = tokens_emitted
        return decoder


def token_error_rate(reference: Sequence[str], hypothesis: Sequence[str]) -> float:
    """Normalized Levenshtein token error rate. Both-empty sequences have zero error."""
    ref, hyp = tuple(reference), tuple(hypothesis)
    if not ref:
        return 0.0 if not hyp else 1.0
    prev = list(range(len(hyp) + 1))
    for i, r_token in enumerate(ref, 1):
        current = [i]
        for j, h_token in enumerate(hyp, 1):
            current.append(min(
                current[-1] + 1,      # insertion
                prev[j] + 1,           # deletion
                prev[j - 1] + (r_token != h_token),  # substitution
            ))
        prev = current
    return prev[-1] / len(ref)


def decode_ctc_chunks(chunks: Sequence[Iterable[str]], *, blank_token: str = "<blank>") -> tuple[list[DecodedToken], dict[str, object]]:
    """Decode chunks in causal arrival order and return emitted tokens plus final state."""
    decoder = CTCGreedyDecoder(blank_token)
    emitted = []
    for chunk in chunks:
        emitted.extend(decoder.decode_chunk(chunk))
    return emitted, decoder.snapshot()
