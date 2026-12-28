"""Finite KEI kernel-graph validation and invocation lifecycle semantics."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable

from .contracts import CommitMode, EffectClass, KernelContract, PrivacyClass


class EdgeKind(str, Enum):
    DATA = "DATA"
    CONTROL = "CONTROL"
    TEMPORAL = "TEMPORAL"
    STATE_DEPENDENCY = "STATE_DEPENDENCY"
    OUTCOME_FEEDBACK = "OUTCOME_FEEDBACK"


@dataclass(frozen=True)
class KernelNode:
    invocation_id: str
    contract: KernelContract
    depends_on: tuple[str, ...] = ()
    state_base_version: int = 1
    optional: bool = False
    input_refs: tuple[str, ...] = ()
    placement_hint: str = "AUTO"

    def __post_init__(self) -> None:
        if not self.invocation_id.strip():
            raise ValueError("invocation_id is required")
        if len(self.depends_on) != len(set(self.depends_on)):
            raise ValueError("depends_on IDs must be unique")
        if isinstance(self.state_base_version, bool) or not isinstance(self.state_base_version, int) or self.state_base_version < 1:
            raise ValueError("state_base_version must be a positive integer")
        if not isinstance(self.optional, bool):
            raise ValueError("optional must be boolean")
        if len(self.input_refs) != len(set(self.input_refs)) or any(not ref.strip() for ref in self.input_refs):
            raise ValueError("input_refs must be unique non-empty references")
        if self.placement_hint not in {"AUTO", "DEVICE_LOCAL", "PHONE", "RESERVOIR", "WORKSTATION", "REMOTE_ALLOWED", "LOCAL_ONLY"}:
            raise ValueError("unsupported placement_hint")


@dataclass(frozen=True)
class KernelEdge:
    from_invocation: str
    to_invocation: str
    kind: EdgeKind
    source_port: str | None = None
    target_port: str | None = None

    def __post_init__(self) -> None:
        if not self.from_invocation.strip() or not self.to_invocation.strip():
            raise ValueError("edge endpoints are required")
        if self.from_invocation == self.to_invocation:
            raise ValueError("self edges are not allowed")
        if not isinstance(self.kind, EdgeKind):
            raise ValueError("kind must be EdgeKind")
        if (self.source_port is None) != (self.target_port is None):
            raise ValueError("source_port and target_port must be supplied together")
        if self.kind is not EdgeKind.DATA and self.source_port is not None:
            raise ValueError("only DATA edges may declare ports")


@dataclass(frozen=True)
class GraphValidation:
    valid: bool
    topological_order: tuple[str, ...]
    errors: tuple[str, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class KernelGraph:
    graph_id: str
    intent_id: str
    task_id: str
    state_snapshot_id: str
    created_at_ns: int
    expires_at_ns: int
    nodes: tuple[KernelNode, ...]
    edges: tuple[KernelEdge, ...]
    effect_ceiling: EffectClass
    privacy_ceiling: PrivacyClass
    graph_version: int = 1
    required_capabilities: tuple[str, ...] = ()
    cancellation_token_ref: str | None = None
    provenance_ref: str = "local://graph-reference"

    def __post_init__(self) -> None:
        for field in ("graph_id", "intent_id", "task_id", "state_snapshot_id"):
            if not getattr(self, field).strip():
                raise ValueError(f"{field} is required")
        if self.created_at_ns < 0 or self.expires_at_ns <= self.created_at_ns:
            raise ValueError("graph validity interval is invalid")
        if isinstance(self.graph_version, bool) or not isinstance(self.graph_version, int) or self.graph_version < 1:
            raise ValueError("graph_version must be a positive integer")
        if len(self.required_capabilities) != len(set(self.required_capabilities)) or any(not item.strip() for item in self.required_capabilities):
            raise ValueError("required_capabilities must be unique non-empty values")
        if self.cancellation_token_ref is not None and not self.cancellation_token_ref.strip():
            raise ValueError("cancellation_token_ref must be non-empty or None")
        if not self.provenance_ref.strip():
            raise ValueError("provenance_ref is required")
        if not isinstance(self.effect_ceiling, EffectClass) or not isinstance(self.privacy_ceiling, PrivacyClass):
            raise ValueError("graph ceilings must use declared enums")

    def validate(self) -> GraphValidation:
        errors: list[str] = []
        warnings: list[str] = []
        node_map = {node.invocation_id: node for node in self.nodes}
        if not self.nodes:
            errors.append("graph must contain at least one node")
        if len(node_map) != len(self.nodes):
            errors.append("invocation_id values must be unique")
        if len({(e.from_invocation, e.to_invocation, e.kind) for e in self.edges}) != len(self.edges):
            errors.append("duplicate graph edges")
        if errors:
            return GraphValidation(False, (), tuple(errors), ())

        adjacency: dict[str, set[str]] = {key: set() for key in node_map}
        indegree = {key: 0 for key in node_map}
        for node in self.nodes:
            for dependency in node.depends_on:
                if dependency not in node_map:
                    errors.append(f"{node.invocation_id}: missing dependency {dependency}")
                else:
                    adjacency[dependency].add(node.invocation_id)
            contract = node.contract
            if contract.effect_class > self.effect_ceiling:
                errors.append(f"{node.invocation_id}: effect class exceeds graph ceiling")
            if contract.maximum_port_privacy > self.privacy_ceiling:
                errors.append(f"{node.invocation_id}: privacy class exceeds graph ceiling")
        for edge in self.edges:
            if edge.from_invocation not in node_map or edge.to_invocation not in node_map:
                errors.append(f"edge references unknown invocation: {edge.from_invocation}->{edge.to_invocation}")
                continue
            adjacency[edge.from_invocation].add(edge.to_invocation)
            if edge.kind is EdgeKind.DATA:
                if edge.source_port is None:
                    errors.append("DATA edge requires source_port and target_port")
                else:
                    src = node_map[edge.from_invocation].contract
                    dst = node_map[edge.to_invocation].contract
                    src_ports = {p.name: p for p in src.output_ports}
                    dst_ports = {p.name: p for p in dst.input_ports}
                    if edge.source_port not in src_ports:
                        errors.append(f"{edge.from_invocation}: unknown output port {edge.source_port}")
                    elif edge.target_port not in dst_ports:
                        errors.append(f"{edge.to_invocation}: unknown input port {edge.target_port}")
                    elif not dst_ports[edge.target_port].accepts(src_ports[edge.source_port]):
                        errors.append(f"{edge.from_invocation}->{edge.to_invocation}: incompatible ports; insert a separately typed adapter kernel node")

        # Build indegrees from unique graph relationships, not duplicate edge encodings.
        for src, targets in adjacency.items():
            for dst in targets:
                indegree[dst] += 1
        order: list[str] = []
        ready = sorted(key for key, degree in indegree.items() if degree == 0)
        while ready:
            current = ready.pop(0)
            order.append(current)
            for target in sorted(adjacency[current]):
                indegree[target] -= 1
                if indegree[target] == 0:
                    ready.append(target)
                    ready.sort()
        if len(order) != len(node_map):
            errors.append("kernel graph contains a dependency cycle")

        # Detect unordered writes to shared mutable state. Append-only writes can commute.
        reachability = self._reachability(adjacency)
        writers: dict[str, list[KernelNode]] = {}
        for node in self.nodes:
            for key in node.contract.write_set:
                writers.setdefault(key, []).append(node)
        for state_key, nodes in writers.items():
            for i, left in enumerate(nodes):
                for right in nodes[i + 1:]:
                    both_append = left.contract.commit_mode is CommitMode.APPEND_ONLY and right.contract.commit_mode is CommitMode.APPEND_ONLY
                    ordered = (right.invocation_id in reachability[left.invocation_id]
                               or left.invocation_id in reachability[right.invocation_id])
                    if not both_append and not ordered:
                        errors.append(f"unordered concurrent writers to state key {state_key}: {left.invocation_id}, {right.invocation_id}")
        return GraphValidation(not errors, tuple(order) if not errors else (), tuple(errors), tuple(warnings))

    @staticmethod
    def _reachability(adjacency: dict[str, set[str]]) -> dict[str, set[str]]:
        reach: dict[str, set[str]] = {}
        for source in adjacency:
            seen: set[str] = set()
            stack = list(adjacency[source])
            while stack:
                node = stack.pop()
                if node in seen:
                    continue
                seen.add(node)
                stack.extend(adjacency[node] - seen)
            reach[source] = seen
        return reach


class InvocationStatus(str, Enum):
    DECLARED = "DECLARED"
    VALIDATED = "VALIDATED"
    READY = "READY"
    RESERVED = "RESERVED"
    RUNNING = "RUNNING"
    OUTPUT_VALIDATED = "OUTPUT_VALIDATED"
    COMMIT_PROPOSED = "COMMIT_PROPOSED"
    COMMITTED = "COMMITTED"
    SUCCEEDED = "SUCCEEDED"
    ABSTAINED = "ABSTAINED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"
    CONFLICT = "CONFLICT"
    RECONCILIATION_REQUIRED = "RECONCILIATION_REQUIRED"


_ALLOWED = {
    InvocationStatus.DECLARED: {InvocationStatus.VALIDATED, InvocationStatus.FAILED, InvocationStatus.CANCELLED, InvocationStatus.EXPIRED},
    InvocationStatus.VALIDATED: {InvocationStatus.READY, InvocationStatus.FAILED, InvocationStatus.CANCELLED, InvocationStatus.EXPIRED},
    InvocationStatus.READY: {InvocationStatus.RESERVED, InvocationStatus.ABSTAINED, InvocationStatus.CANCELLED, InvocationStatus.EXPIRED, InvocationStatus.FAILED},
    InvocationStatus.RESERVED: {InvocationStatus.RUNNING, InvocationStatus.CANCELLED, InvocationStatus.EXPIRED, InvocationStatus.FAILED},
    InvocationStatus.RUNNING: {InvocationStatus.OUTPUT_VALIDATED, InvocationStatus.ABSTAINED, InvocationStatus.FAILED, InvocationStatus.CANCELLED, InvocationStatus.RECONCILIATION_REQUIRED},
    InvocationStatus.OUTPUT_VALIDATED: {InvocationStatus.COMMIT_PROPOSED, InvocationStatus.SUCCEEDED, InvocationStatus.CONFLICT, InvocationStatus.FAILED},
    InvocationStatus.COMMIT_PROPOSED: {InvocationStatus.COMMITTED, InvocationStatus.CONFLICT, InvocationStatus.FAILED},
    InvocationStatus.COMMITTED: {InvocationStatus.SUCCEEDED, InvocationStatus.FAILED},
    InvocationStatus.RECONCILIATION_REQUIRED: {InvocationStatus.SUCCEEDED, InvocationStatus.FAILED, InvocationStatus.CONFLICT},
}


def transition_invocation(current: InvocationStatus, target: InvocationStatus) -> InvocationStatus:
    if not isinstance(current, InvocationStatus) or not isinstance(target, InvocationStatus):
        raise ValueError("invocation states must use InvocationStatus")
    if target not in _ALLOWED.get(current, set()):
        raise ValueError(f"invalid invocation transition: {current.value} -> {target.value}")
    return target
