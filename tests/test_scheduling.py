import pytest

from oranthra.scheduling import ResourceAwareScheduler, TaskRequest, WorkerResources


def task(task_id, tenant, *, features=("cpu",), cpu=10, mem=10, deadline=1000, submitted=0, priority=50):
    return TaskRequest(task_id, tenant, frozenset(features), cpu, mem, deadline, submitted, priority)


def worker(worker_id="w1", *, features=("cpu",), cpu=100, mem=100, concurrency=2):
    return WorkerResources(worker_id, frozenset(features), cpu, mem, concurrency)


def test_scheduler_respects_features_memory_cpu_and_concurrency():
    scheduler = ResourceAwareScheduler()
    assert scheduler.submit(task("a", "tenant-a", features=("cpu",), cpu=70, mem=60))
    assert scheduler.submit(task("b", "tenant-b", features=("gpu",), cpu=20, mem=20))
    first = scheduler.dispatch_one(now_ns=10, workers=[worker(cpu=100, mem=100, concurrency=1)])
    assert first.task.task_id == "a"
    assert scheduler.dispatch_one(now_ns=11, workers=[worker(cpu=100, mem=100, concurrency=1)]) is None
    scheduler.release("a")
    assert scheduler.dispatch_one(now_ns=12, workers=[worker(features=("cpu", "gpu"), cpu=100, mem=100)]) is not None


def test_scheduler_backpressure_duplicate_ids_and_expired_deadlines():
    scheduler = ResourceAwareScheduler(max_queued_tasks=1)
    assert scheduler.submit(task("a", "x", deadline=10))
    assert scheduler.submit(task("b", "x")) is False
    with pytest.raises(ValueError):
        scheduler.submit(task("a", "x", deadline=10))
    assert scheduler.dispatch_one(now_ns=11, workers=[worker()]) is None
    assert scheduler.expired_count == 1 and scheduler.backpressure_count == 1


def test_scheduler_ages_old_tasks_and_fairly_services_tenants():
    scheduler = ResourceAwareScheduler(aging_interval_ns=10, max_aging_boost=50,
                                       urgency_window_ns=5, urgency_boost=5, fairness_penalty=10)
    scheduler.submit(task("a1", "tenant-a", submitted=0, deadline=100, priority=50))
    scheduler.submit(task("a2", "tenant-a", submitted=0, deadline=100, priority=50))
    scheduler.submit(task("b1", "tenant-b", submitted=0, deadline=100, priority=50))
    selected = scheduler.dispatch_one(now_ns=1, workers=[worker()])
    scheduler.release(selected.task.task_id)
    selected2 = scheduler.dispatch_one(now_ns=2, workers=[worker()])
    assert selected2.task.tenant_id != selected.task.tenant_id


def test_scheduler_rejects_invalid_resource_budget():
    with pytest.raises(ValueError):
        TaskRequest("x", "t", frozenset({"cpu"}), 0, 1, 5, 0)
    with pytest.raises(ValueError):
        WorkerResources("w", frozenset({"cpu"}), 0, 1, 1)
