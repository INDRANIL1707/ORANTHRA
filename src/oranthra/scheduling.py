"""Resource-aware fair scheduling reference for KSOI."""
from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class TaskRequest:
    task_id: str
    tenant_id: str
    required_features: frozenset[str]
    estimated_cpu_micros: int
    memory_bytes: int
    deadline_ns: int
    submitted_ns: int
    priority: int = 50

    def __post_init__(self) -> None:
        if not self.task_id.strip() or not self.tenant_id.strip():
            raise ValueError("task_id and tenant_id are required")
        if not self.required_features or any(not x.strip() for x in self.required_features):
            raise ValueError("required_features must be a non-empty set")
        if self.estimated_cpu_micros < 1 or self.memory_bytes < 1:
            raise ValueError("CPU and memory reservations must be positive")
        if self.deadline_ns < 0 or self.submitted_ns < 0 or self.deadline_ns < self.submitted_ns:
            raise ValueError("deadline must be >= submitted time and both non-negative")
        if isinstance(self.priority, bool) or not 0 <= self.priority <= 100:
            raise ValueError("priority must be an integer in [0, 100]")


@dataclass(frozen=True)
class WorkerResources:
    worker_id: str
    features: frozenset[str]
    cpu_capacity_micros: int
    memory_capacity_bytes: int
    max_concurrency: int

    def __post_init__(self) -> None:
        if not self.worker_id.strip():
            raise ValueError("worker_id is required")
        if self.cpu_capacity_micros < 1 or self.memory_capacity_bytes < 1 or self.max_concurrency < 1:
            raise ValueError("worker resource budgets must be positive")


@dataclass(frozen=True)
class Assignment:
    task: TaskRequest
    worker_id: str
    reserved_cpu_micros: int
    reserved_memory_bytes: int
    effective_priority: float
    dispatched_at_ns: int


class ResourceAwareScheduler:
    """Bounded queue, per-tenant fairness, aging/deadline priority and resource reservations.

    This is a dispatch policy simulation, not an OS scheduler. CPU values are
    reservation units supplied by the application; the scheduler does not
    preempt tasks or guarantee wall-clock deadlines.
    """
    def __init__(
        self, *, max_queued_tasks: int = 4096, aging_interval_ns: int = 1_000_000_000,
        max_aging_boost: int = 50, urgency_window_ns: int = 100_000_000,
        urgency_boost: int = 15, fairness_penalty: float = 5.0,
    ):
        if max_queued_tasks < 1 or aging_interval_ns < 1 or max_aging_boost < 0 or urgency_window_ns < 0 or urgency_boost < 0:
            raise ValueError("queue, aging and urgency parameters are invalid")
        if not math.isfinite(fairness_penalty) or fairness_penalty < 0:
            raise ValueError("fairness_penalty must be finite and non-negative")
        self.max_queued_tasks = max_queued_tasks
        self.aging_interval_ns = aging_interval_ns
        self.max_aging_boost = max_aging_boost
        self.urgency_window_ns = urgency_window_ns
        self.urgency_boost = urgency_boost
        self.fairness_penalty = fairness_penalty
        self.queue: dict[str, TaskRequest] = {}
        self.assignments: dict[str, Assignment] = {}
        self.tenant_dispatches: dict[str, int] = {}
        self.expired_count = 0
        self.backpressure_count = 0
        self.dispatched_count = 0

    def submit(self, task: TaskRequest) -> bool:
        if task.task_id in self.queue or task.task_id in self.assignments:
            raise ValueError("duplicate task_id")
        if len(self.queue) >= self.max_queued_tasks:
            self.backpressure_count += 1
            return False
        self.queue[task.task_id] = task
        return True

    def _score(self, task: TaskRequest, now_ns: int, minimum_tenant_count: int) -> float:
        age_boost = min(self.max_aging_boost, max(0, now_ns - task.submitted_ns) // self.aging_interval_ns)
        urgency = self.urgency_boost if task.deadline_ns - now_ns <= self.urgency_window_ns else 0
        served = self.tenant_dispatches.get(task.tenant_id, 0)
        fairness = max(0.0, served - minimum_tenant_count) * self.fairness_penalty
        return float(task.priority + age_boost + urgency - fairness)

    def dispatch_one(self, *, now_ns: int, workers: tuple[WorkerResources, ...] | list[WorkerResources]) -> Assignment | None:
        if now_ns < 0:
            raise ValueError("now_ns must be non-negative")
        if len({w.worker_id for w in workers}) != len(workers):
            raise ValueError("worker IDs must be unique")
        for task_id, task in list(self.queue.items()):
            if now_ns > task.deadline_ns:
                del self.queue[task_id]
                self.expired_count += 1
        feasible: list[tuple[TaskRequest, WorkerResources]] = []
        for task in self.queue.values():
            for worker in workers:
                running = [a for a in self.assignments.values() if a.worker_id == worker.worker_id]
                reserved_cpu = sum(a.reserved_cpu_micros for a in running)
                reserved_memory = sum(a.reserved_memory_bytes for a in running)
                if (task.required_features.issubset(worker.features)
                        and len(running) < worker.max_concurrency
                        and reserved_cpu + task.estimated_cpu_micros <= worker.cpu_capacity_micros
                        and reserved_memory + task.memory_bytes <= worker.memory_capacity_bytes):
                    feasible.append((task, worker))
        if not feasible:
            return None
        tenants = {task.tenant_id for task, _ in feasible}
        minimum_tenant_count = min(self.tenant_dispatches.get(tenant, 0) for tenant in tenants)
        task_scores = {
            task.task_id: self._score(task, now_ns, minimum_tenant_count)
            for task, _ in feasible
        }
        best_task_id = min(
            task_scores,
            key=lambda task_id: (
                -task_scores[task_id],
                min(t.deadline_ns for t, _ in feasible if t.task_id == task_id),
                min(t.submitted_ns for t, _ in feasible if t.task_id == task_id),
                task_id,
            ),
        )
        task = self.queue[best_task_id]
        choices = [(w, [a for a in self.assignments.values() if a.worker_id == w.worker_id]) for t, w in feasible if t.task_id == best_task_id]
        worker = min(
            (w for w, _ in choices),
            key=lambda w: (
                len([a for a in self.assignments.values() if a.worker_id == w.worker_id]) / w.max_concurrency,
                sum(a.reserved_cpu_micros for a in self.assignments.values() if a.worker_id == w.worker_id) / w.cpu_capacity_micros,
                w.worker_id,
            ),
        )
        assignment = Assignment(task, worker.worker_id, task.estimated_cpu_micros, task.memory_bytes,
                               task_scores[task.task_id], now_ns)
        del self.queue[task.task_id]
        self.assignments[task.task_id] = assignment
        self.tenant_dispatches[task.tenant_id] = self.tenant_dispatches.get(task.tenant_id, 0) + 1
        self.dispatched_count += 1
        return assignment

    def release(self, task_id: str) -> Assignment:
        if task_id not in self.assignments:
            raise KeyError(task_id)
        return self.assignments.pop(task_id)

    def snapshot(self) -> dict[str, int]:
        return {
            "queued": len(self.queue), "running": len(self.assignments),
            "queue_limit": self.max_queued_tasks, "expired": self.expired_count,
            "backpressure": self.backpressure_count, "dispatched": self.dispatched_count,
            "tenants_served": len(self.tenant_dispatches),
        }
