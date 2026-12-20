import json
from pathlib import Path

import pytest

from oranthra.runtime import DurableJournal, DurableOutbox, OutboxStatus


def test_journal_appends_fsync_hash_chain_and_reloads(tmp_path):
    path = tmp_path / "journal.jsonl"
    journal = DurableJournal(path)
    a = journal.append("test.event", {"b": 2, "a": 1}, timestamp_ns=10)
    b = journal.append("test.next", {"ok": True}, timestamp_ns=11)
    assert (a.sequence, b.sequence) == (1, 2)
    assert journal.verify()
    reopened = DurableJournal(path)
    assert reopened.verify() and reopened.sequence == 2
    assert reopened.last_hash == journal.last_hash


def test_journal_recovers_only_an_incomplete_final_fragment(tmp_path):
    path = tmp_path / "journal.jsonl"
    journal = DurableJournal(path)
    journal.append("complete", {"v": 1}, timestamp_ns=1)
    with path.open("ab") as handle:
        handle.write(b'{"sequence":')
    reopened = DurableJournal(path)
    assert reopened.sequence == 1 and reopened.verify()
    assert path.read_bytes().endswith(b"\n")


def test_journal_rejects_complete_record_tampering_and_invalid_json_values(tmp_path):
    path = tmp_path / "journal.jsonl"
    journal = DurableJournal(path)
    journal.append("event", {"value": 1}, timestamp_ns=1)
    text = path.read_text(encoding="utf-8").replace('"value":1', '"value":2')
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="hash mismatch"):
        DurableJournal(path)
    with pytest.raises(ValueError):
        journal.append("bad", {"not_finite": float("nan")}, timestamp_ns=2)


def test_outbox_idempotency_replay_and_success(tmp_path):
    path = tmp_path / "outbox.jsonl"
    journal = DurableJournal(path)
    outbox = DurableOutbox(journal)
    first = outbox.enqueue(idempotency_key="key-1", provider_id="p1", operation="write",
                           payload={"value": 4}, now_ns=10)
    duplicate = outbox.enqueue(idempotency_key="key-1", provider_id="p1", operation="write",
                               payload={"value": 4}, now_ns=20)
    assert first.item_id == duplicate.item_id and journal.sequence == 1
    with pytest.raises(ValueError, match="different"):
        outbox.enqueue(idempotency_key="key-1", provider_id="p1", operation="write",
                       payload={"value": 5}, now_ns=21)
    claimed = outbox.claim(owner="worker-a", now_ns=30, lease_duration_ns=100)
    assert claimed.status is OutboxStatus.LEASED and claimed.attempts == 1
    outbox.resolve(item_id=claimed.item_id, owner="worker-a", outcome=OutboxStatus.SUCCEEDED, now_ns=50)
    replay = DurableOutbox(DurableJournal(path))
    assert replay.get("key-1").status is OutboxStatus.SUCCEEDED
    assert replay.journal.verify()


def test_outbox_rejects_wrong_owner_reclaims_expired_lease_and_retries(tmp_path):
    outbox = DurableOutbox(DurableJournal(tmp_path / "outbox.jsonl"))
    item = outbox.enqueue(idempotency_key="k", provider_id="p", operation="op", payload={}, now_ns=0)
    claim1 = outbox.claim(owner="worker-a", now_ns=1, lease_duration_ns=5)
    with pytest.raises(ValueError, match="does not own"):
        outbox.resolve(item_id=item.item_id, owner="worker-b", outcome=OutboxStatus.SUCCEEDED, now_ns=2)
    claim2 = outbox.claim(owner="worker-b", now_ns=6, lease_duration_ns=10)
    assert claim2.attempts == 2 and claim2.lease_owner == "worker-b"
    retry = outbox.resolve(item_id=item.item_id, owner="worker-b", outcome=OutboxStatus.RETRYABLE,
                            now_ns=7, error="provider busy", next_attempt_ns=20)
    assert retry.status is OutboxStatus.RETRYABLE
    assert outbox.claim(owner="worker-c", now_ns=19, lease_duration_ns=10) is None
    assert outbox.claim(owner="worker-c", now_ns=20, lease_duration_ns=10).attempts == 3


def test_outbox_rejects_expired_worker_resolution_and_invalid_transitions(tmp_path):
    outbox = DurableOutbox(DurableJournal(tmp_path / "outbox.jsonl"))
    item = outbox.enqueue(idempotency_key="k", provider_id="p", operation="op", payload={}, now_ns=0)
    outbox.claim(owner="a", now_ns=1, lease_duration_ns=2)
    with pytest.raises(ValueError, match="expired"):
        outbox.resolve(item_id=item.item_id, owner="a", outcome=OutboxStatus.SUCCEEDED, now_ns=4)
    with pytest.raises(ValueError):
        outbox.resolve(item_id=item.item_id, owner="a", outcome=OutboxStatus.PENDING, now_ns=2)



def test_outbox_lease_expires_at_exact_deadline(tmp_path):
    outbox = DurableOutbox(DurableJournal(tmp_path / "lease.jsonl"))
    item = outbox.enqueue(idempotency_key="exact", provider_id="p", operation="op", payload={}, now_ns=0)
    outbox.claim(owner="old-worker", now_ns=1, lease_duration_ns=5)
    with pytest.raises(ValueError, match="expired"):
        outbox.resolve(item_id=item.item_id, owner="old-worker", outcome=OutboxStatus.SUCCEEDED, now_ns=6)
