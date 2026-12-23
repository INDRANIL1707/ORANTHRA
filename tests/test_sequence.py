import pytest

from oranthra.sequence import CTCGreedyDecoder, decode_ctc_chunks, token_error_rate


def test_ctc_greedy_collapses_repeats_and_removes_blanks():
    decoder = CTCGreedyDecoder()
    tokens = decoder.decode_chunk(["<blank>", "a", "a", "<blank>", "a", "b", "b", "<blank>"])
    assert [x.token for x in tokens] == ["a", "a", "b"]
    assert [x.frame_index for x in tokens] == [1, 4, 5]


def test_ctc_chunk_boundaries_preserve_repeat_and_blank_semantics():
    whole, _ = decode_ctc_chunks([["a", "a", "<blank>", "a", "b", "b"]])
    split, _ = decode_ctc_chunks([["a"], ["a", "<blank>"], ["a", "b"], ["b"]])
    assert [(x.token, x.frame_index) for x in whole] == [(x.token, x.frame_index) for x in split]
    assert [x.token for x in split] == ["a", "a", "b"]


def test_ctc_decoder_snapshot_restore_preserves_cross_chunk_state():
    decoder = CTCGreedyDecoder()
    head = decoder.decode_chunk(["a", "a"])
    restored = CTCGreedyDecoder.restore(decoder.snapshot())
    tail_a = decoder.decode_chunk(["a", "<blank>", "a"])
    tail_b = restored.decode_chunk(["a", "<blank>", "a"])
    assert [x.token for x in tail_a] == [x.token for x in tail_b]
    assert [x.frame_index for x in tail_a] == [x.frame_index for x in tail_b]
    assert len(head) == 1
    assert restored.frames_seen == 5


@pytest.mark.parametrize("state", [
    {"version": "2.0", "blank_token": "<blank>", "frames_seen": 0, "tokens_emitted": 0},
    {"version": "1.0", "blank_token": "<blank>", "frames_seen": -1, "tokens_emitted": 0},
    {"version": "1.0", "blank_token": "<blank>", "frames_seen": 2, "tokens_emitted": 3},
])
def test_ctc_decoder_rejects_invalid_snapshot(state):
    with pytest.raises(ValueError):
        CTCGreedyDecoder.restore(state)


def test_token_error_rate_handles_insertions_deletions_substitutions_and_empty():
    assert token_error_rate(["a", "b", "c"], ["a", "x", "c"]) == pytest.approx(1/3)
    assert token_error_rate(["a"], []) == pytest.approx(1.0)
    assert token_error_rate([], []) == pytest.approx(0.0)
    assert token_error_rate([], ["a"]) == pytest.approx(1.0)
