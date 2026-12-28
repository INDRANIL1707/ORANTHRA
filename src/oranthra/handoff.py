"""Session continuity and fenced cross-device handoff for ORANTHRA.

Reference state machine only. A host/session authority must verify the commit
proof and provide durable, atomic lease/fencing semantics in deployment.
Raw camera/biometric streams and opaque process memory are never transferred.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import threading
from typing import Callable, Sequence

from .coupling import TaskCapsule


def _text(x: str,name: str) -> None:
    if not isinstance(x,str) or not x.strip():
        raise ValueError(f"{name} must be non-empty")


def _uint(x: int,name: str,*,positive: bool=False) -> None:
    if isinstance(x,bool) or not isinstance(x,int) or x<(1 if positive else 0):
        raise ValueError(f"{name} must be a valid non-negative integer")


class HandoffPhase(str,Enum):
    PREPARED="prepared"
    DESTINATION_READY="destination_ready"
    COMMIT_PENDING="commit_pending"
    RECONCILING="reconciling"
    COMPLETED="completed"
    ABORTED="aborted"


class SurfaceStrategy(str,Enum):
    WORLD_LOCKED_REBIND="world_locked_rebind"
    RELOCALIZED_SPATIAL="relocalized_spatial"
    FLAT_REFLOW="flat_reflow"
    HIDE_UNTIL_TRACKED="hide_until_tracked"


@dataclass(frozen=True)
class SurfaceContinuity:
    """Portable surface descriptor and references, not a framebuffer."""
    surface_id: str
    task_id: str
    layout_ref: str
    content_checkpoint_ref: str
    world_anchor_ref: str|None
    source_world_frame_ref: str|None
    presentation_mode: str
    z_order: int
    focused: bool
    visible: bool
    restore_policy: str="restore_if_capability_available"

    def __post_init__(self):
        for name in ("surface_id","task_id","layout_ref","content_checkpoint_ref","presentation_mode","restore_policy"):
            _text(getattr(self,name),name)
        for name in ("world_anchor_ref","source_world_frame_ref"):
            if getattr(self,name) is not None:
                _text(getattr(self,name),name)
        _uint(self.z_order,"z_order")
        if not isinstance(self.focused,bool) or not isinstance(self.visible,bool):
            raise ValueError("focused and visible must be boolean")
        if self.world_anchor_ref is not None and self.source_world_frame_ref is None:
            raise ValueError("world-anchored surfaces require a source world frame")


@dataclass(frozen=True)
class SessionContinuitySnapshot:
    """Portable tasks, surfaces and references; no raw signals or process memory."""
    session_id: str
    source_node_id: str
    source_epoch: int
    created_at_ns: int
    expires_at_ns: int
    task_capsules: tuple[TaskCapsule,...]
    surfaces: tuple[SurfaceContinuity,...]
    scene_checkpoint_ref: str|None
    interaction_context_refs: tuple[str,...]
    attention_target_ref: str|None
    attention_target_expires_at_ns: int|None
    permission_refs: tuple[str,...]
    checkpoint_refs: tuple[str,...]
    schema_version: str="oranthra.session-continuity.v1"

    def __post_init__(self):
        for name in ("session_id","source_node_id","schema_version"):
            _text(getattr(self,name),name)
        _uint(self.source_epoch,"source_epoch",positive=True)
        _uint(self.created_at_ns,"created_at_ns")
        _uint(self.expires_at_ns,"expires_at_ns",positive=True)
        if self.expires_at_ns<=self.created_at_ns:
            raise ValueError("snapshot expiry must follow creation")
        tasks=tuple(self.task_capsules)
        if not tasks or any(not isinstance(x,TaskCapsule) for x in tasks):
            raise ValueError("snapshot requires TaskCapsule records")
        if len({x.task_id for x in tasks})!=len(tasks):
            raise ValueError("task capsule IDs must be unique")
        surfaces=tuple(self.surfaces)
        if any(not isinstance(x,SurfaceContinuity) for x in surfaces):
            raise ValueError("surfaces must contain SurfaceContinuity")
        if len({x.surface_id for x in surfaces})!=len(surfaces):
            raise ValueError("surface IDs must be unique")
        if any(x.task_id not in {t.task_id for t in tasks} for x in surfaces):
            raise ValueError("surface must refer to a task in this handoff")
        if self.scene_checkpoint_ref is not None:
            _text(self.scene_checkpoint_ref,"scene_checkpoint_ref")
        if self.attention_target_ref is not None:
            _text(self.attention_target_ref,"attention_target_ref")
            _uint(self.attention_target_expires_at_ns if self.attention_target_expires_at_ns is not None else -1,
                  "attention_target_expires_at_ns")
            if self.attention_target_expires_at_ns<=self.created_at_ns:
                raise ValueError("attention target lease must outlive snapshot creation")
        elif self.attention_target_expires_at_ns is not None:
            raise ValueError("attention target expiry without a target reference")
        for name in ("interaction_context_refs","permission_refs","checkpoint_refs"):
            refs=tuple(getattr(self,name))
            if len(refs)!=len(set(refs)) or any(not isinstance(x,str) or not x.strip() for x in refs):
                raise ValueError(f"{name} must contain unique non-empty references")
            object.__setattr__(self,name,refs)
        if not self.permission_refs or not self.checkpoint_refs:
            raise ValueError("handoff requires permission lineage and checkpoint references")
        object.__setattr__(self,"task_capsules",tasks)
        object.__setattr__(self,"surfaces",surfaces)

    @property
    def snapshot_digest(self) -> str:
        doc={
            "session_id":self.session_id,"source_node_id":self.source_node_id,
            "source_epoch":self.source_epoch,"created_at_ns":self.created_at_ns,
            "expires_at_ns":self.expires_at_ns,
            "tasks":[{"task_id":x.task_id,"schema_version":x.schema_version,
                      "goal":x.goal,"success_criteria":list(x.success_criteria),
                      "state_version":x.state_version,"updated_at_ns":x.updated_at_ns,
                      "progress":x.progress,
                      "evidence_ids":list(x.evidence_ids),"dependencies":list(x.dependencies),
                      "required_capabilities":list(x.required_capabilities),
                      "permission_refs":list(x.permission_refs),
                      "last_verified_result_ref":x.last_verified_result_ref}
                     for x in self.task_capsules],
            "surfaces":[{"surface_id":x.surface_id,"task_id":x.task_id,
                         "layout_ref":x.layout_ref,"content_checkpoint_ref":x.content_checkpoint_ref,
                         "world_anchor_ref":x.world_anchor_ref,"source_world_frame_ref":x.source_world_frame_ref,
                         "presentation_mode":x.presentation_mode,"z_order":x.z_order,
                         "focused":x.focused,"visible":x.visible,"restore_policy":x.restore_policy}
                        for x in self.surfaces],
            "scene_checkpoint_ref":self.scene_checkpoint_ref,
            "interaction_context_refs":list(self.interaction_context_refs),
            "attention_target_ref":self.attention_target_ref,
            "attention_target_expires_at_ns":self.attention_target_expires_at_ns,
            "permission_refs":list(self.permission_refs),"checkpoint_refs":list(self.checkpoint_refs),
            "schema_version":self.schema_version,
        }
        return hashlib.sha256(json.dumps(doc,sort_keys=True,separators=(",",":")).encode()).hexdigest()


@dataclass(frozen=True)
class SessionLease:
    session_id: str
    owner_node_id: str
    epoch: int
    lease_ref: str
    valid_until_ns: int

    def __post_init__(self):
        for name in ("session_id","owner_node_id","lease_ref"):
            _text(getattr(self,name),name)
        _uint(self.epoch,"epoch",positive=True)
        _uint(self.valid_until_ns,"valid_until_ns",positive=True)


@dataclass(frozen=True)
class HandoffReadiness:
    handoff_id: str
    destination_node_id: str
    snapshot_digest: str
    accepted_task_schema_versions: frozenset[str]
    supported_presentation_modes: frozenset[str]
    destination_world_frame_ref: str|None
    anchor_relocalized: bool
    supports_2d_reflow: bool
    checkpoint_refs_available: frozenset[str]
    resource_lease_ref: str
    ready_until_ns: int

    def __post_init__(self):
        for name in ("handoff_id","destination_node_id","snapshot_digest","resource_lease_ref"):
            _text(getattr(self,name),name)
        if len(self.snapshot_digest)!=64 or any(c not in "0123456789abcdef" for c in self.snapshot_digest):
            raise ValueError("snapshot_digest must be SHA-256")
        for name in ("accepted_task_schema_versions","supported_presentation_modes","checkpoint_refs_available"):
            values=frozenset(getattr(self,name))
            if any(not isinstance(x,str) or not x.strip() for x in values):
                raise ValueError(f"{name} must contain non-empty strings")
            object.__setattr__(self,name,values)
        if self.destination_world_frame_ref is not None:
            _text(self.destination_world_frame_ref,"destination_world_frame_ref")
        if not isinstance(self.anchor_relocalized,bool) or not isinstance(self.supports_2d_reflow,bool):
            raise ValueError("relocalization/reflow flags must be boolean")
        _uint(self.ready_until_ns,"ready_until_ns",positive=True)


@dataclass(frozen=True)
class SurfaceTransition:
    surface_id: str
    strategy: SurfaceStrategy
    preserve_focus: bool
    destination_frame_ref: str|None
    reason: str


@dataclass(frozen=True)
class TransitionPlan:
    handoff_id: str
    surfaces: tuple[SurfaceTransition,...]
    input_epoch_before: int
    input_epoch_after: int
    crossfade_duration_ms: int
    source_retained_as_fallback: bool

    def __post_init__(self):
        _text(self.handoff_id,"handoff_id")
        if self.input_epoch_after!=self.input_epoch_before+1:
            raise ValueError("input ownership epoch must increment exactly once")
        _uint(self.crossfade_duration_ms,"crossfade_duration_ms")
        if not isinstance(self.source_retained_as_fallback,bool):
            raise ValueError("source_retained_as_fallback must be boolean")


@dataclass(frozen=True)
class HandoffTransaction:
    handoff_id: str
    snapshot: SessionContinuitySnapshot
    destination_node_id: str
    phase: HandoffPhase
    prepared_at_ns: int
    readiness: HandoffReadiness|None=None
    transition_plan: TransitionPlan|None=None
    commit_proof_ref: str|None=None
    reason: str=""


@dataclass(frozen=True)
class SessionCommitProof:
    """Verified receipt pair from the host's trusted session authority adapter."""
    session_id: str
    source_node_id: str
    destination_node_id: str
    previous_epoch: int
    new_epoch: int
    handoff_id: str
    authority_ref: str
    source_release_receipt_ref: str
    destination_acquire_receipt_ref: str
    committed_at_ns: int
    new_lease_ref: str
    new_lease_valid_until_ns: int

    def __post_init__(self):
        for name in ("session_id","source_node_id","destination_node_id","handoff_id",
                     "authority_ref","source_release_receipt_ref",
                     "destination_acquire_receipt_ref","new_lease_ref"):
            _text(getattr(self,name),name)
        _uint(self.previous_epoch,"previous_epoch",positive=True)
        _uint(self.new_epoch,"new_epoch",positive=True)
        if self.new_epoch!=self.previous_epoch+1:
            raise ValueError("new lease epoch must increment by one")
        _uint(self.committed_at_ns,"committed_at_ns")
        _uint(self.new_lease_valid_until_ns,"new_lease_valid_until_ns",positive=True)
        if self.new_lease_valid_until_ns<=self.committed_at_ns:
            raise ValueError("new lease must outlive commit time")


class HandoffCoordinator:
    """Two-phase handoff planner with epoch fencing; not a consensus service."""
    def __init__(self,*,proof_verifier: Callable[[SessionCommitProof],bool],
                 crossfade_duration_ms: int=180) -> None:
        if not callable(proof_verifier):
            raise ValueError("trusted proof_verifier is required")
        _uint(crossfade_duration_ms,"crossfade_duration_ms")
        self.proof_verifier=proof_verifier
        self.crossfade_duration_ms=crossfade_duration_ms
        self._leases: dict[str,SessionLease]={}
        self._transactions: dict[str,HandoffTransaction]={}
        self._lock=threading.RLock()

    def register_session(self,lease: SessionLease) -> None:
        if not isinstance(lease,SessionLease):
            raise ValueError("lease must be SessionLease")
        with self._lock:
            if lease.session_id in self._leases:
                raise ValueError("session lease already exists")
            self._leases[lease.session_id]=lease

    def lease(self,session_id: str) -> SessionLease:
        with self._lock:
            return self._leases[session_id]

    def prepare(self,handoff_id: str,snapshot: SessionContinuitySnapshot,
                destination_node_id: str,*,expected_epoch: int,now_ns: int) -> HandoffTransaction:
        _text(handoff_id,"handoff_id")
        _text(destination_node_id,"destination_node_id")
        _uint(expected_epoch,"expected_epoch",positive=True)
        _uint(now_ns,"now_ns")
        if not isinstance(snapshot,SessionContinuitySnapshot):
            raise ValueError("snapshot must be SessionContinuitySnapshot")
        with self._lock:
            if handoff_id in self._transactions:
                prior=self._transactions[handoff_id]
                if prior.snapshot.snapshot_digest!=snapshot.snapshot_digest or prior.destination_node_id!=destination_node_id:
                    raise ValueError("handoff_id reused with different transfer content")
                return prior
            lease=self._leases[snapshot.session_id]
            if lease.owner_node_id!=snapshot.source_node_id or lease.epoch!=expected_epoch or snapshot.source_epoch!=expected_epoch:
                raise RuntimeError("source is not the current fenced session owner")
            if now_ns>=lease.valid_until_ns or now_ns<snapshot.created_at_ns or now_ns>=snapshot.expires_at_ns:
                raise RuntimeError("source lease or snapshot is outside validity interval")
            if destination_node_id==lease.owner_node_id:
                raise ValueError("destination is already the current owner")
            txn=HandoffTransaction(handoff_id,snapshot,destination_node_id,HandoffPhase.PREPARED,
                                   now_ns,reason="portable snapshot frozen; source remains owner")
            self._transactions[handoff_id]=txn
            return txn

    def mark_destination_ready(self,handoff_id: str,readiness: HandoffReadiness,
                               *,now_ns: int,allow_2d_reflow: bool=True) -> HandoffTransaction:
        _uint(now_ns,"now_ns")
        if not isinstance(readiness,HandoffReadiness):
            raise ValueError("readiness must be HandoffReadiness")
        with self._lock:
            txn=self._transactions[handoff_id]
            if txn.phase not in {HandoffPhase.PREPARED,HandoffPhase.DESTINATION_READY}:
                raise RuntimeError("readiness cannot change after commit begins")
            snap=txn.snapshot
            if readiness.handoff_id!=handoff_id or readiness.destination_node_id!=txn.destination_node_id:
                raise ValueError("destination readiness identity mismatch")
            if readiness.snapshot_digest!=snap.snapshot_digest:
                raise ValueError("destination prepared different snapshot content")
            if now_ns>=readiness.ready_until_ns or now_ns>=snap.expires_at_ns:
                raise RuntimeError("destination resource readiness expired")
            if not {x.schema_version for x in snap.task_capsules}.issubset(readiness.accepted_task_schema_versions):
                raise RuntimeError("destination cannot restore all task schema versions")
            if not set(snap.checkpoint_refs).issubset(readiness.checkpoint_refs_available):
                raise RuntimeError("destination lacks required model/content checkpoints")
            transitions=[]
            for surface in snap.surfaces:
                if surface.presentation_mode in readiness.supported_presentation_modes:
                    if surface.world_anchor_ref is None or surface.source_world_frame_ref==readiness.destination_world_frame_ref:
                        strategy=SurfaceStrategy.WORLD_LOCKED_REBIND
                        reason="surface descriptor can be rebound without frame migration"
                    elif readiness.anchor_relocalized and readiness.destination_world_frame_ref is not None:
                        strategy=SurfaceStrategy.RELOCALIZED_SPATIAL
                        reason="destination reports anchor relocalization in its world frame"
                    elif allow_2d_reflow and readiness.supports_2d_reflow and "2d" in readiness.supported_presentation_modes:
                        strategy=SurfaceStrategy.FLAT_REFLOW
                        reason="world anchor is not yet reconciled; reflow to 2D"
                    else:
                        strategy=SurfaceStrategy.HIDE_UNTIL_TRACKED
                        reason="hide until destination tracking can establish a safe frame"
                elif readiness.supports_2d_reflow and "2d" in readiness.supported_presentation_modes:
                    strategy=SurfaceStrategy.FLAT_REFLOW
                    reason="original presentation mode unavailable; use 2D reflow"
                else:
                    strategy=SurfaceStrategy.HIDE_UNTIL_TRACKED
                    reason="destination cannot safely present this surface"
                transitions.append(SurfaceTransition(
                    surface.surface_id,strategy,surface.focused,
                    readiness.destination_world_frame_ref,reason,
                ))
            plan=TransitionPlan(handoff_id,tuple(transitions),snap.source_epoch,
                                snap.source_epoch+1,self.crossfade_duration_ms,True)
            updated=HandoffTransaction(
                txn.handoff_id,txn.snapshot,txn.destination_node_id,HandoffPhase.DESTINATION_READY,
                txn.prepared_at_ns,readiness,plan,reason="destination warmed and transition plan computed",
            )
            self._transactions[handoff_id]=updated
            return updated

    def mark_commit_pending(self,handoff_id: str,*,now_ns: int) -> HandoffTransaction:
        _uint(now_ns,"now_ns")
        with self._lock:
            txn=self._transactions[handoff_id]
            if txn.phase is not HandoffPhase.DESTINATION_READY:
                raise RuntimeError("destination must be ready before ownership commit")
            if now_ns>=txn.snapshot.expires_at_ns or txn.readiness is None or now_ns>=txn.readiness.ready_until_ns:
                raise RuntimeError("handoff readiness expired before commit")
            updated=HandoffTransaction(
                txn.handoff_id,txn.snapshot,txn.destination_node_id,HandoffPhase.COMMIT_PENDING,
                txn.prepared_at_ns,txn.readiness,txn.transition_plan,
                reason="waiting for trusted atomic lease commit proof",
            )
            self._transactions[handoff_id]=updated
            return updated

    def commit(self,handoff_id: str,proof: SessionCommitProof) -> SessionLease:
        if not isinstance(proof,SessionCommitProof):
            raise ValueError("proof must be SessionCommitProof")
        with self._lock:
            txn=self._transactions[handoff_id]
            if txn.phase is not HandoffPhase.COMMIT_PENDING:
                raise RuntimeError("handoff must be COMMIT_PENDING")
            current=self._leases[txn.snapshot.session_id]
            if (proof.handoff_id!=handoff_id or proof.session_id!=txn.snapshot.session_id
                or proof.source_node_id!=current.owner_node_id
                or proof.destination_node_id!=txn.destination_node_id
                or proof.previous_epoch!=current.epoch or proof.new_epoch!=current.epoch+1
                or proof.committed_at_ns<txn.prepared_at_ns
                or proof.committed_at_ns>=txn.snapshot.expires_at_ns
                or proof.committed_at_ns>=current.valid_until_ns):
                raise ValueError("commit proof does not match pending handoff/current lease")
            if txn.readiness is None or proof.committed_at_ns>=txn.readiness.ready_until_ns:
                raise ValueError("destination readiness expired before commit")
            if not self.proof_verifier(proof):
                raise PermissionError("trusted session authority rejected commit proof")
            lease=SessionLease(current.session_id,txn.destination_node_id,proof.new_epoch,
                               proof.new_lease_ref,proof.new_lease_valid_until_ns)
            self._leases[current.session_id]=lease
            self._transactions[handoff_id]=HandoffTransaction(
                txn.handoff_id,txn.snapshot,txn.destination_node_id,HandoffPhase.RECONCILING,
                txn.prepared_at_ns,txn.readiness,txn.transition_plan,proof.authority_ref,
                "new owner holds the incremented fencing epoch; operations require reconciliation",
            )
            return lease

    def reconcile(self,handoff_id: str,*,verified_outcome_refs: Sequence[str],
                  unresolved_operation_refs: Sequence[str],now_ns: int) -> HandoffTransaction:
        _uint(now_ns,"now_ns")
        outcomes=tuple(verified_outcome_refs)
        unresolved=tuple(unresolved_operation_refs)
        if any(not isinstance(x,str) or not x.strip() for x in outcomes+unresolved):
            raise ValueError("reconciliation references must be non-empty")
        if len(set(outcomes))!=len(outcomes) or len(set(unresolved))!=len(unresolved):
            raise ValueError("reconciliation references must be unique")
        with self._lock:
            txn=self._transactions[handoff_id]
            if txn.phase is not HandoffPhase.RECONCILING:
                raise RuntimeError("only committed handoff can reconcile")
            phase=HandoffPhase.RECONCILING if unresolved else HandoffPhase.COMPLETED
            reason=("operations remain UNKNOWN pending receiver reconciliation" if unresolved
                    else "ownership committed and pending operations reconciled")
            updated=HandoffTransaction(
                txn.handoff_id,txn.snapshot,txn.destination_node_id,phase,
                txn.prepared_at_ns,txn.readiness,txn.transition_plan,txn.commit_proof_ref,reason,
            )
            self._transactions[handoff_id]=updated
            return updated

    def abort(self,handoff_id: str,*,reason: str) -> HandoffTransaction:
        _text(reason,"reason")
        with self._lock:
            txn=self._transactions[handoff_id]
            if txn.phase in {HandoffPhase.COMMIT_PENDING,HandoffPhase.RECONCILING,HandoffPhase.COMPLETED}:
                raise RuntimeError("cannot abort once ownership commit is pending/complete")
            if txn.phase is HandoffPhase.ABORTED:
                return txn
            updated=HandoffTransaction(
                txn.handoff_id,txn.snapshot,txn.destination_node_id,HandoffPhase.ABORTED,
                txn.prepared_at_ns,txn.readiness,txn.transition_plan,reason=reason,
            )
            self._transactions[handoff_id]=updated
            return updated

    def transaction(self,handoff_id: str) -> HandoffTransaction:
        with self._lock:
            return self._transactions[handoff_id]


__all__=["HandoffPhase","SurfaceStrategy","SurfaceContinuity","SessionContinuitySnapshot",
         "SessionLease","HandoffReadiness","SurfaceTransition","TransitionPlan",
         "HandoffTransaction","SessionCommitProof","HandoffCoordinator"]
