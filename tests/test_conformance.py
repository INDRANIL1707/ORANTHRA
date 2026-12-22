import hashlib
import json
import pytest

from oranthra.conformance import (
    ConformanceStatus, ExperimentLedger, ExperimentManifest, ExperimentRun,
    InterfaceContract, InterfaceMessage, VirtualBusSimulator, VirtualBusSpec,
    VirtualEvent, VirtualEventStatus, latency_percentiles, validate_interface_message,
)


def contract():
    return InterfaceContract("hci.event", "1.0", 1, 2, frozenset({"observe"}),
                             frozenset({"host-monotonic"}), 32, 1000)


def message(**overrides):
    values = dict(case_id="accepted", contract_id="hci.event", schema_version="1.0",
                  abi_major=1, abi_minor=3, source_id="gesture", target_id="iipe",
                  message_id="msg-1", sequence=1, timestamp_ns=100, timestamp_uncertainty_ns=10,
                  clock_domain="host-monotonic", capabilities=frozenset({"observe"}),
                  payload=b'{"candidate":"tap"}')
    values.update(overrides)
    if "payload_sha256" not in values:
        values["payload_sha256"] = hashlib.sha256(values["payload"]).hexdigest()
    return InterfaceMessage(**values)


def experiment():
    return ExperimentManifest(
        "exp-01", "Does late fusion improve calibration?", "late-fusion-v1", "a"*64,
        "b"*64, "approved-dataset-review-17", "research-evaluation", (1, 2),
        ("brier", "coverage"), (("python", "3.11"), ("platform", "linux")),
        "preregistration:exp-01:v1", 100,
    )


def make_run(manifest, run_id="run-1", seed=1):
    return ExperimentRun(run_id, manifest.sha256, manifest.code_revision,
                         manifest.dataset_manifest_sha256, seed,
                         (("brier", 0.12), ("coverage", 0.9)), "c"*64, 200, 300)


def test_interface_contract_hash_is_stable_and_accepts_compatible_message():
    c = contract()
    assert len(c.sha256) == 64 and c.sha256 == contract().sha256
    result = validate_interface_message(c, message())
    assert result.status is ConformanceStatus.ACCEPTED
    assert result.contract_sha256 == c.sha256
    assert result.payload_sha256 == hashlib.sha256(b'{"candidate":"tap"}').hexdigest()


@pytest.mark.parametrize(("overrides", "expected"), [
    ({"contract_id": "different"}, ConformanceStatus.CONTRACT_MISMATCH),
    ({"abi_major": 2}, ConformanceStatus.ABI_MISMATCH),
    ({"abi_minor": 1}, ConformanceStatus.ABI_MISMATCH),
    ({"capabilities": frozenset()}, ConformanceStatus.CAPABILITY_MISSING),
    ({"clock_domain": "device-ticks"}, ConformanceStatus.CLOCK_DOMAIN_MISMATCH),
    ({"timestamp_uncertainty_ns": 1001}, ConformanceStatus.CLOCK_UNCERTAIN),
    ({"payload": b"x"*33, "payload_sha256": hashlib.sha256(b"x"*33).hexdigest()}, ConformanceStatus.PAYLOAD_TOO_LARGE),
    ({"payload_sha256": "0"*64}, ConformanceStatus.PAYLOAD_HASH_MISMATCH),
])
def test_interface_rejects_contract_drift_or_over_budget_messages(overrides, expected):
    assert validate_interface_message(contract(), message(**overrides)).status is expected


def test_experiment_manifest_pins_revision_permission_dataset_and_seed_plan():
    manifest = experiment()
    exported = json.loads(manifest.export_json())
    assert exported["manifest_sha256"] == manifest.sha256
    assert len(manifest.sha256) == 64
    with pytest.raises(ValueError):
        ExperimentManifest("x", "h", "m", "not-a-commit", "b"*64, "permit", "research",
                          (1,), ("score",), (("python", "3.11"),), "prereg", 0)


def test_experiment_ledger_rejects_unpinned_runs_and_exports_deterministically():
    manifest = experiment()
    ledger = ExperimentLedger(manifest)
    ledger.record(make_run(manifest))
    assert len(ledger.sha256) == 64
    assert json.loads(ledger.export_json())["runs"][0]["run_id"] == "run-1"
    with pytest.raises(ValueError, match="duplicate run_id"):
        ledger.record(make_run(manifest))
    with pytest.raises(ValueError, match="already been used"):
        ledger.record(make_run(manifest, run_id="run-2", seed=1))
    wrong = ExperimentRun("run-3", "d"*64, manifest.code_revision, manifest.dataset_manifest_sha256,
                          2, (("brier",0.1),("coverage",0.9)), "c"*64, 200, 300)
    with pytest.raises(ValueError, match="manifest hash"):
        ledger.record(wrong)


def test_virtual_bus_simulation_is_seeded_bounded_and_explicit_about_drops():
    buses = [VirtualBusSpec("audio", "host-monotonic", 0, 1000, 10, 2, 32, 0)]
    events = [
        VirtualEvent("e1", "audio", 0, 0, 0, "host-monotonic", 4),
        VirtualEvent("e2", "audio", 1, 1, 0, "host-monotonic", 4),
        VirtualEvent("e3", "audio", 2, 2, 0, "host-monotonic", 4),
        VirtualEvent("oversize", "audio", 3, 3, 0, "host-monotonic", 64),
        VirtualEvent("bad-clock", "audio", 4, 4, 0, "device-ticks", 4),
        VirtualEvent("unknown", "missing", 5, 4, 0, "host-monotonic", 4),
    ]
    a = VirtualBusSimulator(buses, seed=12).run(events)
    b = VirtualBusSimulator(buses, seed=12).run(events)
    assert a == b
    statuses = {r.event_id: r.status for r in a}
    assert statuses["e1"] is VirtualEventStatus.ACCEPTED
    assert statuses["e3"] is VirtualEventStatus.BACKPRESSURE
    assert statuses["oversize"] is VirtualEventStatus.PAYLOAD_TOO_LARGE
    assert statuses["bad-clock"] is VirtualEventStatus.CLOCK_DOMAIN_MISMATCH
    assert statuses["unknown"] is VirtualEventStatus.INVALID_BUS
    assert latency_percentiles(a)["p99_ns"] is not None


def test_virtual_bus_reports_clock_uncertainty_and_invalid_mapped_time():
    buses = [VirtualBusSpec("bus", "dev", -100, 5, 1, 1, 16)]
    results = VirtualBusSimulator(buses, seed=1).run([
        VirtualEvent("uncertain", "bus", 0, 200, 6, "dev", 1),
        VirtualEvent("negative", "bus", 1, 10, 0, "dev", 1),
    ])
    statuses = {r.event_id: r.status for r in results}
    assert statuses["uncertain"] is VirtualEventStatus.CLOCK_UNCERTAIN
    assert statuses["negative"] is VirtualEventStatus.INVALID_TIME
