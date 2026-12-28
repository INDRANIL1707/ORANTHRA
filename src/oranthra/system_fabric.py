"""Policy-level cross-system connectivity fabric for ORANTHRA.

This module models admitted endpoints and measured links. It does not open
sockets, authenticate certificates, perform attestation, move payload bytes,
or provide a safety interlock. Host/platform adapters supply trusted,
time-bounded descriptors; transport adapters execute separately.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import heapq
import math
from typing import Iterable

from .os_layer import PrivacyClass


def _required_text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _non_negative_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


class ComputeTier(str, Enum):
    R0_PERSONAL = "R0_PERSONAL"
    R1_PORTABLE = "R1_PORTABLE"
    R2_STATIONARY = "R2_STATIONARY"
    REMOTE = "REMOTE"


class ConnectivityPlane(str, Enum):
    CONTROL = "control"
    DATA = "data"
    EVENT_TIME = "event_time"
    MANAGEMENT = "management"
    # This marker is intentionally not routable through the software fabric.
    POWER_RESET_SAFETY = "power_reset_safety"


class RouteStatus(str, Enum):
    ROUTED = "routed"
    ENDPOINT_UNAVAILABLE = "endpoint_unavailable"
    NO_ROUTE = "no_route"
    INVALID_REQUEST = "invalid_request"


@dataclass(frozen=True)
class NodeDescriptor:
    """A verified endpoint descriptor supplied by a host trust adapter."""

    node_id: str
    owner_domain: str
    tier: ComputeTier
    capabilities: frozenset[str]
    max_payload_bytes: int
    max_processing_privacy: PrivacyClass
    identity_verified: bool
    identity_valid_until_ns: int
    heartbeat_at_ns: int
    heartbeat_ttl_ns: int
    available: bool = True
    protocols: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        _required_text(self.node_id, "node_id")
        _required_text(self.owner_domain, "owner_domain")
        if not isinstance(self.tier, ComputeTier):
            raise ValueError("tier must be a ComputeTier")
        if not isinstance(self.max_processing_privacy, PrivacyClass):
            raise ValueError("max_processing_privacy must be a PrivacyClass")
        if not isinstance(self.identity_verified, bool) or not isinstance(self.available, bool):
            raise ValueError("identity_verified and available must be boolean")
        for field in ("max_payload_bytes", "identity_valid_until_ns", "heartbeat_at_ns"):
            _non_negative_int(getattr(self, field), field)
        if isinstance(self.heartbeat_ttl_ns, bool) or not isinstance(self.heartbeat_ttl_ns, int) or self.heartbeat_ttl_ns <= 0:
            raise ValueError("heartbeat_ttl_ns must be a positive integer")
        if self.max_payload_bytes < 1:
            raise ValueError("max_payload_bytes must be positive")
        capabilities = frozenset(self.capabilities)
        protocols = frozenset(self.protocols)
        if any(not isinstance(x, str) or not x.strip() for x in capabilities | protocols):
            raise ValueError("capabilities and protocols must contain non-empty strings")
        object.__setattr__(self, "capabilities", capabilities)
        object.__setattr__(self, "protocols", protocols)

    def is_live_at(self, now_ns: int) -> bool:
        _non_negative_int(now_ns, "now_ns")
        return (
            self.available
            and self.identity_verified
            and self.identity_valid_until_ns > now_ns
            and self.heartbeat_at_ns <= now_ns
            and now_ns - self.heartbeat_at_ns <= self.heartbeat_ttl_ns
        )


@dataclass(frozen=True)
class LinkDescriptor:
    """A directed link with fresh measured service and security properties."""

    link_id: str
    source_node_id: str
    target_node_id: str
    planes: frozenset[ConnectivityPlane]
    bandwidth_bytes_per_s: int
    latency_p95_ns: int
    energy_uj_per_mib: float
    max_payload_bytes: int
    measured_at_ns: int
    measurement_ttl_ns: int
    confidentiality_verified: bool
    integrity_verified: bool
    available: bool = True
    transport_id: str | None = None

    def __post_init__(self) -> None:
        for field in ("link_id", "source_node_id", "target_node_id"):
            _required_text(getattr(self, field), field)
        if self.source_node_id == self.target_node_id:
            raise ValueError("a link must connect two distinct nodes")
        planes = frozenset(self.planes)
        if not planes or any(not isinstance(x, ConnectivityPlane) for x in planes):
            raise ValueError("planes must be a non-empty set of ConnectivityPlane values")
        if ConnectivityPlane.POWER_RESET_SAFETY in planes:
            raise ValueError("power/reset/safety is not a routable network plane")
        object.__setattr__(self, "planes", planes)
        for field in ("bandwidth_bytes_per_s", "max_payload_bytes", "measurement_ttl_ns"):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{field} must be a positive integer")
        for field in ("latency_p95_ns", "measured_at_ns"):
            _non_negative_int(getattr(self, field), field)
        if isinstance(self.energy_uj_per_mib, bool) or not isinstance(self.energy_uj_per_mib, (int, float)):
            raise ValueError("energy_uj_per_mib must be numeric")
        if not math.isfinite(float(self.energy_uj_per_mib)) or self.energy_uj_per_mib < 0:
            raise ValueError("energy_uj_per_mib must be finite and non-negative")
        if not isinstance(self.confidentiality_verified, bool) or not isinstance(self.integrity_verified, bool):
            raise ValueError("link security properties must be boolean")
        if not isinstance(self.available, bool):
            raise ValueError("available must be boolean")
        if self.transport_id is not None:
            _required_text(self.transport_id, "transport_id")

    def is_live_at(self, now_ns: int) -> bool:
        _non_negative_int(now_ns, "now_ns")
        return (
            self.available
            and self.measured_at_ns <= now_ns
            and now_ns - self.measured_at_ns <= self.measurement_ttl_ns
            and self.confidentiality_verified
            and self.integrity_verified
        )


@dataclass(frozen=True)
class Route:
    plane: ConnectivityPlane
    source_node_id: str
    target_node_id: str
    node_path: tuple[str, ...]
    link_path: tuple[str, ...]
    payload_bytes: int
    latency_p95_ns: int
    energy_uj: float


@dataclass(frozen=True)
class RouteDecision:
    status: RouteStatus
    reason: str
    route: Route | None = None

    def __post_init__(self) -> None:
        if self.status is RouteStatus.ROUTED and self.route is None:
            raise ValueError("ROUTED requires a Route")
        if self.status is not RouteStatus.ROUTED and self.route is not None:
            raise ValueError("non-routed decisions cannot carry a Route")


class SystemFabric:
    """Deterministic route planner over explicitly registered endpoints/links.

    Routes are directed. A reverse path must be separately declared. Every
    traversed endpoint must have a live identity and heartbeat, and every link
    must have a fresh measured profile plus verified confidentiality/integrity.
    """

    def __init__(self) -> None:
        self._nodes: dict[str, NodeDescriptor] = {}
        self._links: dict[str, LinkDescriptor] = {}

    def register_node(self, node: NodeDescriptor) -> None:
        if not isinstance(node, NodeDescriptor):
            raise ValueError("node must be a NodeDescriptor")
        if node.node_id in self._nodes:
            raise ValueError("node already registered; use replace_node for an explicit update")
        self._nodes[node.node_id] = node

    def replace_node(self, node: NodeDescriptor) -> None:
        if not isinstance(node, NodeDescriptor) or node.node_id not in self._nodes:
            raise ValueError("replace_node requires an already registered node")
        self._nodes[node.node_id] = node

    def register_link(self, link: LinkDescriptor) -> None:
        if not isinstance(link, LinkDescriptor):
            raise ValueError("link must be a LinkDescriptor")
        if link.link_id in self._links:
            raise ValueError("link already registered; use replace_link for an explicit update")
        if link.source_node_id not in self._nodes or link.target_node_id not in self._nodes:
            raise ValueError("both link endpoints must be registered first")
        self._links[link.link_id] = link

    def replace_link(self, link: LinkDescriptor) -> None:
        if not isinstance(link, LinkDescriptor) or link.link_id not in self._links:
            raise ValueError("replace_link requires an already registered link")
        if link.source_node_id not in self._nodes or link.target_node_id not in self._nodes:
            raise ValueError("both link endpoints must be registered first")
        self._links[link.link_id] = link

    def remove_link(self, link_id: str) -> None:
        self._links.pop(link_id, None)

    def get_node(self, node_id: str) -> NodeDescriptor | None:
        return self._nodes.get(node_id)

    def get_link(self, link_id: str) -> LinkDescriptor | None:
        return self._links.get(link_id)

    def links(self) -> tuple[LinkDescriptor, ...]:
        return tuple(self._links[key] for key in sorted(self._links))

    def nodes(self) -> tuple[NodeDescriptor, ...]:
        return tuple(self._nodes[key] for key in sorted(self._nodes))

    def node_is_eligible(self, node_id: str, *, now_ns: int) -> bool:
        node = self._nodes.get(node_id)
        return node is not None and node.is_live_at(now_ns)

    def route(
        self,
        source_node_id: str,
        target_node_id: str,
        *,
        plane: ConnectivityPlane,
        payload_bytes: int,
        now_ns: int,
    ) -> RouteDecision:
        _required_text(source_node_id, "source_node_id")
        _required_text(target_node_id, "target_node_id")
        _non_negative_int(payload_bytes, "payload_bytes")
        _non_negative_int(now_ns, "now_ns")
        if not isinstance(plane, ConnectivityPlane):
            return RouteDecision(RouteStatus.INVALID_REQUEST, "plane must be a declared ConnectivityPlane")
        if plane is ConnectivityPlane.POWER_RESET_SAFETY:
            return RouteDecision(
                RouteStatus.INVALID_REQUEST,
                "power, reset and emergency-stop paths must remain independent of network routing",
            )
        source = self._nodes.get(source_node_id)
        target = self._nodes.get(target_node_id)
        if source is None or target is None or not source.is_live_at(now_ns) or not target.is_live_at(now_ns):
            return RouteDecision(RouteStatus.ENDPOINT_UNAVAILABLE, "source or target identity/heartbeat is absent, stale or unavailable")
        if payload_bytes > source.max_payload_bytes or payload_bytes > target.max_payload_bytes:
            return RouteDecision(RouteStatus.INVALID_REQUEST, "payload exceeds an endpoint budget")
        if source_node_id == target_node_id:
            return RouteDecision(
                RouteStatus.ROUTED,
                "same-node route; no network link is traversed",
                Route(plane, source_node_id, target_node_id, (source_node_id,), (), payload_bytes, 0, 0.0),
            )

        adjacency: dict[str, list[LinkDescriptor]] = {}
        for link in self._links.values():
            if (
                link.planes.__contains__(plane)
                and link.is_live_at(now_ns)
                and payload_bytes <= link.max_payload_bytes
                and link.source_node_id in self._nodes
                and link.target_node_id in self._nodes
                and self._nodes[link.source_node_id].is_live_at(now_ns)
                and self._nodes[link.target_node_id].is_live_at(now_ns)
                and payload_bytes <= self._nodes[link.source_node_id].max_payload_bytes
                and payload_bytes <= self._nodes[link.target_node_id].max_payload_bytes
            ):
                adjacency.setdefault(link.source_node_id, []).append(link)
        for outgoing in adjacency.values():
            outgoing.sort(key=lambda item: item.link_id)

        # Dijkstra cost is measured p95 serialization + propagation latency.
        # Deterministic path-signature tie-breaking avoids hash-order dependence.
        queue: list[tuple[int, tuple[str, ...], str, tuple[str, ...], tuple[str, ...], float]] = [
            (0, (source_node_id,), source_node_id, (), (source_node_id,), 0.0)
        ]
        best: dict[str, tuple[int, tuple[str, ...]]] = {source_node_id: (0, (source_node_id,))}
        while queue:
            total_latency, signature, current, link_path, node_path, total_energy = heapq.heappop(queue)
            if best.get(current) != (total_latency, signature):
                continue
            if current == target_node_id:
                route = Route(
                    plane=plane,
                    source_node_id=source_node_id,
                    target_node_id=target_node_id,
                    node_path=node_path,
                    link_path=link_path,
                    payload_bytes=payload_bytes,
                    latency_p95_ns=total_latency,
                    energy_uj=total_energy,
                )
                return RouteDecision(RouteStatus.ROUTED, "fresh authenticated path admitted", route)
            for link in adjacency.get(current, ()):
                serialization_ns = math.ceil(payload_bytes * 1_000_000_000 / link.bandwidth_bytes_per_s)
                hop_latency = link.latency_p95_ns + serialization_ns
                candidate_latency = total_latency + hop_latency
                candidate_signature = signature + (link.target_node_id,)
                previous = best.get(link.target_node_id)
                if previous is not None and previous <= (candidate_latency, candidate_signature):
                    continue
                best[link.target_node_id] = (candidate_latency, candidate_signature)
                hop_energy = (payload_bytes / (1024.0 * 1024.0)) * float(link.energy_uj_per_mib)
                heapq.heappush(
                    queue,
                    (
                        candidate_latency,
                        candidate_signature,
                        link.target_node_id,
                        link_path + (link.link_id,),
                        node_path + (link.target_node_id,),
                        total_energy + hop_energy,
                    ),
                )
        return RouteDecision(RouteStatus.NO_ROUTE, "no fresh, trusted path satisfies plane and payload constraints")
