"""Leakage audit for ORANTHRA interaction/NIRA sequence split manifests.

Input rows represent complete sequences, not overlapping windows. Run this audit
before window extraction. The tool intentionally contains no dataset-specific
download or permission assumptions.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Iterable, Mapping, Sequence

SPLITS = ("train", "validation", "test")
REQUIRED = ("sequence_id", "split", "participant_id", "session_id", "task_id")


def _text(value: object, field: str, row_number: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"row {row_number}: {field} must be non-empty")
    return value.strip()


def audit_sequence_records(
    records: Sequence[Mapping[str, object]],
    *,
    mode: str = "participant_disjoint",
    stimulus_disjoint: bool = False,
) -> dict[str, object]:
    """Validate participant-disjoint or forward-session splits.

    participant_disjoint:
        A participant, all of their sessions, and all sequences must belong to
        exactly one split.

    session_forward:
        Participants may occur in multiple splits, but session IDs are unique
        to one split and session_order must be strictly forward:
        train < validation < test for each participant represented in them.

    stimulus_disjoint optionally prevents a repeated stimulus/scenario ID from
    crossing partitions. Sequence IDs are always globally unique.
    """
    if mode not in {"participant_disjoint", "session_forward"}:
        raise ValueError("mode must be participant_disjoint or session_forward")
    if not records:
        raise ValueError("split manifest is empty")

    seen_sequences: set[str] = set()
    field_owners: dict[str, dict[str, str]] = {
        "session_id": {},
        "participant_id": {},
    }
    if stimulus_disjoint:
        field_owners["stimulus_id"] = {}

    split_counts = {name: 0 for name in SPLITS}
    participant_splits: dict[str, set[str]] = defaultdict(set)
    participant_orders: dict[str, dict[str, list[int]]] = defaultdict(
        lambda: defaultdict(list)
    )
    session_splits: dict[str, set[str]] = defaultdict(set)

    for index, record in enumerate(records, start=2):
        if not isinstance(record, Mapping):
            raise ValueError(f"row {index}: record must be a mapping")
        missing = [name for name in REQUIRED if name not in record]
        if missing:
            raise ValueError(f"row {index}: missing fields {', '.join(missing)}")

        sequence_id = _text(record["sequence_id"], "sequence_id", index)
        split = _text(record["split"], "split", index).lower()
        participant = _text(record["participant_id"], "participant_id", index)
        session = _text(record["session_id"], "session_id", index)
        _text(record["task_id"], "task_id", index)

        if split not in SPLITS:
            raise ValueError(f"row {index}: unsupported split {split!r}")
        if sequence_id in seen_sequences:
            raise ValueError(f"duplicate sequence_id: {sequence_id}")
        seen_sequences.add(sequence_id)
        split_counts[split] += 1
        participant_splits[participant].add(split)
        session_splits[session].add(split)

        # Session IDs must never be reused across participants.
        owner = field_owners["session_id"].get(session)
        if owner is not None and owner != participant:
            raise ValueError(
                f"session_id {session!r} is associated with multiple participants"
            )
        field_owners["session_id"][session] = participant

        if mode == "participant_disjoint":
            participant_owner = field_owners["participant_id"].get(participant)
            if participant_owner is not None and participant_owner != split:
                raise ValueError(
                    f"participant leakage: {participant!r} appears in "
                    f"{participant_owner!r} and {split!r}"
                )
            field_owners["participant_id"][participant] = split

        if mode == "session_forward":
            if "session_order" not in record:
                raise ValueError(
                    f"row {index}: session_order is required for session_forward"
                )
            try:
                order = int(record["session_order"])
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"row {index}: session_order must be an integer"
                ) from exc
            participant_orders[participant][split].append(order)

        if stimulus_disjoint:
            stimulus = record.get("stimulus_id")
            if stimulus is not None and str(stimulus).strip():
                stimulus_id = str(stimulus).strip()
                stimulus_owner = field_owners["stimulus_id"].get(stimulus_id)
                if stimulus_owner is not None and stimulus_owner != split:
                    raise ValueError(
                        f"stimulus leakage: {stimulus_id!r} appears in "
                        f"{stimulus_owner!r} and {split!r}"
                    )
                field_owners["stimulus_id"][stimulus_id] = split

    for session, owners in session_splits.items():
        if len(owners) != 1:
            raise ValueError(
                f"session leakage: {session!r} appears in {sorted(owners)}"
            )

    if mode == "session_forward":
        order_index = {name: i for i, name in enumerate(SPLITS)}
        for participant, split_orders in participant_orders.items():
            present = sorted(split_orders, key=order_index.__getitem__)
            for earlier, later in zip(present, present[1:]):
                if max(split_orders[earlier]) >= min(split_orders[later]):
                    raise ValueError(
                        f"non-forward session order for participant {participant!r}: "
                        f"{earlier} must precede {later}"
                    )

    return {
        "status": "PASS",
        "mode": mode,
        "stimulus_disjoint": stimulus_disjoint,
        "sequence_count": len(seen_sequences),
        "participant_count": len(participant_splits),
        "session_count": len(session_splits),
        "split_counts": split_counts,
        "participant_split_counts": {
            split: sum(split in values for values in participant_splits.values())
            for split in SPLITS
        },
    }


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if not reader.fieldnames:
            raise ValueError("split manifest has no header")
        return list(reader)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="TSV with one row per sequence")
    parser.add_argument(
        "--mode",
        choices=("participant_disjoint", "session_forward"),
        default="participant_disjoint",
    )
    parser.add_argument("--stimulus-disjoint", action="store_true")
    args = parser.parse_args()

    report = audit_sequence_records(
        read_tsv(args.manifest),
        mode=args.mode,
        stimulus_disjoint=args.stimulus_disjoint,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
