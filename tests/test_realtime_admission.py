import pytest

from hardware.models.realtime_admission import (
    ResourceDemand,
    ResourceEnvelope,
    WorkloadTask,
    evaluate_rate_envelope,
)


def task(task_id, amount, interval, *, evidence="MEASURED", resource="cpu0", unit="ns", optional=True):
    return WorkloadTask(
        task_id=task_id,
        min_interarrival_s=interval,
        demands=(ResourceDemand(resource, amount, unit, evidence),),
        optional=optional,
    )


def envelope(*, capacity=1_000_000_000, reserve=0.1, overhead=0, interference=0, evidence="ANALYTICAL_BOUND"):
    return ResourceEnvelope(
        resource_id="cpu0",
        unit="ns",
        capacity_per_second=capacity,
        reserved_fraction=reserve,
        fixed_overhead_per_second=overhead,
        interference_allowance_per_second=interference,
        evidence_class=evidence,
        operating_corner="declared-reference-corner",
    )


def test_sums_concurrent_task_rates_and_keeps_headroom():
    report = evaluate_rate_envelope(
        [task("camera", 2_000_000, 0.01), task("fusion", 3_000_000, 0.02)],
        [envelope(capacity=500_000_000, reserve=0.2, overhead=10_000_000, interference=10_000_000)],
    )
    assert report.status == "RATE_FEASIBLE_UNDER_DECLARED_EVIDENCE"
    row = report.resource_results[0]
    assert row["offered_demand_per_second"] == pytest.approx(350_000_000)
    assert row["available_service_per_second"] == pytest.approx(380_000_000)
    assert row["margin_per_second"] == pytest.approx(30_000_000)


def test_overload_is_detected_instead_of_averaged_away():
    report = evaluate_rate_envelope([task("render", 10_000_000, 0.01)], [envelope()])
    assert report.status == "OVERLOADED_RATE_ENVELOPE"
    assert report.resource_results[0]["overloaded"] is True


def test_assumed_input_cannot_produce_qualified_status():
    report = evaluate_rate_envelope(
        [task("optional-model", 1_000_000, 0.01, evidence="ASSUMED")],
        [envelope()],
    )
    assert report.status == "CONDITIONAL_RATE_FEASIBLE_ASSUMPTIONS"
    assert report.evidence_complete is False


def test_missing_resource_envelope_is_explicitly_not_modeled():
    work = WorkloadTask(
        "radio-send", 0.02,
        (ResourceDemand("radio0", 1_000, "bytes", "MEASURED"),),
    )
    report = evaluate_rate_envelope([work], [envelope()])
    assert report.status == "NOT_MODELED_RESOURCE"
    assert report.unmodeled_resources == ("radio0",)


def test_unit_mismatch_fails_closed():
    work = WorkloadTask(
        "bad-unit", 0.01,
        (ResourceDemand("cpu0", 1_000, "bytes", "MEASURED"),),
    )
    with pytest.raises(ValueError, match="does not match"):
        evaluate_rate_envelope([work], [envelope()])


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), float("-inf"), -1.0])
def test_nonfinite_or_negative_task_demand_is_rejected(invalid):
    with pytest.raises(ValueError):
        ResourceDemand("cpu0", invalid, "ns", "MEASURED")


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), 0.0, -0.1])
def test_invalid_arrival_interval_is_rejected(invalid):
    with pytest.raises(ValueError):
        WorkloadTask("bad-interval", invalid, ())


def test_reserved_fraction_cannot_consume_or_exceed_all_service():
    with pytest.raises(ValueError):
        envelope(reserve=1.0)
    with pytest.raises(ValueError):
        envelope(reserve=float("nan"))


def test_duplicate_ids_are_rejected_deterministically():
    work = task("same", 1_000, 0.01)
    with pytest.raises(ValueError, match="unique"):
        evaluate_rate_envelope([work, work], [envelope()])


def test_report_explicitly_disclaims_deadline_and_wcet_proofs():
    report = evaluate_rate_envelope([task("control", 100_000, 0.01)], [envelope()])
    joined = " ".join(report.claims)
    assert "deadline guarantee" in joined
    assert "WCET" in joined
    assert report.to_dict()["status"] == report.status


def test_fixed_overhead_and_interference_reduce_service_capacity():
    report = evaluate_rate_envelope(
        [task("tracking", 1_000_000, 0.01)],
        [envelope(capacity=200_000_000, reserve=0.1, overhead=50_000_000, interference=30_000_000)],
    )
    row = report.resource_results[0]
    assert row["available_service_per_second"] == pytest.approx(100_000_000)
    assert row["offered_demand_per_second"] == pytest.approx(100_000_000)
    assert row["overloaded"] is False


def test_multiple_resource_domains_are_evaluated_independently():
    work = WorkloadTask(
        "camera-pipeline", 0.02,
        (
            ResourceDemand("cpu0", 2_000_000, "ns", "MEASURED"),
            ResourceDemand("memory0", 100_000, "bytes", "MEASURED"),
        ),
        criticality="CAPTURE_DEADLINE", optional=False,
    )
    memory = ResourceEnvelope(
        "memory0", "bytes", 10_000_000, 0.1, 0, 0,
        "ANALYTICAL_BOUND", "sustained-reference-corner",
    )
    report = evaluate_rate_envelope([work], [envelope(), memory])
    assert report.status == "RATE_FEASIBLE_UNDER_DECLARED_EVIDENCE"
    assert [r["resource_id"] for r in report.resource_results] == ["cpu0", "memory0"]
    assert report.resource_results[0]["contributors"][0]["criticality"] == "CAPTURE_DEADLINE"


def test_empty_task_list_is_an_explicit_idle_rate_screen():
    report = evaluate_rate_envelope([], [envelope()])
    assert report.status == "RATE_FEASIBLE_UNDER_DECLARED_EVIDENCE"
    assert report.resource_results[0]["offered_demand_per_second"] == 0


def test_task_without_resource_demand_is_rejected():
    with pytest.raises(ValueError, match="at least one resource demand"):
        WorkloadTask("unmodeled", 0.01, ())


def test_boolean_values_are_not_accepted_as_numeric_resource_quantities():
    with pytest.raises(ValueError, match="not bool"):
        ResourceDemand("cpu0", True, "ns", "MEASURED")
    with pytest.raises(ValueError, match="not bool"):
        envelope(reserve=True)


def test_optional_flag_must_be_boolean():
    with pytest.raises(ValueError, match="optional must be a boolean"):
        WorkloadTask(
            "bad-optional", 0.01,
            (ResourceDemand("cpu0", 1_000, "ns", "MEASURED"),),
            optional="yes",
        )
