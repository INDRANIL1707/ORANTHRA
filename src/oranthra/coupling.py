"""Evidence-anchored reciprocal coupling and interaction compiler reference."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import math
import re
from typing import Sequence


class Component(str, Enum):
    BODY="body"; WORLD="world"; TASK="task"; MACHINE="machine"; UNCERTAINTY="uncertainty"; POLICY="policy"
class EvidenceKind(str, Enum):
    MEASURED="measured"; DERIVED="derived"; EXTERNAL="external"
class InferenceStage(str, Enum):
    DIRECT_DECODE="direct_decode"; CONTEXT_CONDITIONED="context_conditioned"; PREDICTED="predicted"
class HypothesisStatus(str, Enum):
    PROVISIONAL="provisional"; SUPERSEDED="superseded"


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    component: Component
    source_id: str
    modality: str
    event_time_ns: int
    timestamp_uncertainty_ns: int
    clock_domain: str
    calibration_version: str
    quality: float
    kind: EvidenceKind
    payload_ref: str
    payload_sha256: str
    privacy_scope: str="local_ephemeral"

    def __post_init__(self):
        for n in ("evidence_id","source_id","modality","clock_domain","calibration_version","payload_ref","privacy_scope"):
            if not getattr(self,n).strip(): raise ValueError(f"{n} is required")
        if self.event_time_ns < 0 or self.timestamp_uncertainty_ns < 0: raise ValueError("invalid event time")
        if not math.isfinite(self.quality) or not 0 <= self.quality <= 1: raise ValueError("quality must be in [0,1]")
        if not re.fullmatch(r"[0-9a-f]{64}",self.payload_sha256): raise ValueError("invalid SHA-256")


@dataclass(frozen=True)
class Hypothesis:
    hypothesis_id: str
    component: Component
    proposition: str
    stage: InferenceStage
    probability: float
    alternatives: tuple[tuple[str,float],...]
    evidence_ids: tuple[str,...]
    created_at_ns: int
    valid_until_ns: int
    model_version: str
    supersedes_id: str|None=None
    status: HypothesisStatus=HypothesisStatus.PROVISIONAL

    def __post_init__(self):
        for n in ("hypothesis_id","proposition","model_version"):
            if not getattr(self,n).strip(): raise ValueError(f"{n} is required")
        if not math.isfinite(self.probability) or not 0 <= self.probability <= 1: raise ValueError("invalid probability")
        if self.created_at_ns < 0 or self.valid_until_ns <= self.created_at_ns: raise ValueError("invalid validity interval")
        if not self.evidence_ids or len(set(self.evidence_ids)) != len(self.evidence_ids): raise ValueError("unique evidence IDs required")
        names=[n for n,_ in self.alternatives]
        if self.proposition in names or len(names) != len(set(names)): raise ValueError("alternative labels conflict")
        if any(not n.strip() or not math.isfinite(p) or not 0 <= p <= 1 for n,p in self.alternatives): raise ValueError("invalid alternative")


@dataclass(frozen=True)
class Snapshot:
    watermark_ns: int
    evidence: tuple[Evidence,...]
    hypotheses: tuple[Hypothesis,...]
    component_counts: tuple[tuple[str,int],...]


class CouplingLedger:
    """Append-only in-memory ledger; a persistent/distributed journal is separate."""
    def __init__(self,max_records:int=100_000):
        if max_records < 1: raise ValueError("max_records must be positive")
        self.max_records=max_records; self.evidence={}; self.hypotheses={}; self.watermark_ns=-1

    def advance(self,watermark_ns:int):
        if watermark_ns < 0 or watermark_ns < self.watermark_ns: raise ValueError("watermark must be non-negative and monotonic")
        self.watermark_ns=watermark_ns

    def append_evidence(self,item:Evidence):
        if item.evidence_id in self.evidence or item.evidence_id in self.hypotheses: raise ValueError("duplicate record ID")
        if len(self.evidence)+len(self.hypotheses) >= self.max_records: raise OverflowError("ledger full")
        if self.watermark_ns >= 0 and item.event_time_ns+item.timestamp_uncertainty_ns < self.watermark_ns:
            raise ValueError("evidence is behind committed event-time watermark")
        self.evidence[item.evidence_id]=item

    def append_hypothesis(self,item:Hypothesis):
        if item.hypothesis_id in self.evidence or item.hypothesis_id in self.hypotheses: raise ValueError("duplicate record ID")
        if len(self.evidence)+len(self.hypotheses) >= self.max_records: raise OverflowError("ledger full")
        if any(e not in self.evidence for e in item.evidence_ids): raise ValueError("hypothesis references missing evidence")
        if item.created_at_ns < max(self.evidence[e].event_time_ns-self.evidence[e].timestamp_uncertainty_ns for e in item.evidence_ids):
            raise ValueError("hypothesis predates evidence")
        if item.supersedes_id:
            old=self.hypotheses.get(item.supersedes_id)
            if old is None or old.status is not HypothesisStatus.PROVISIONAL: raise ValueError("only a provisional hypothesis can be superseded")
            self.hypotheses[old.hypothesis_id]=Hypothesis(old.hypothesis_id,old.component,old.proposition,old.stage,old.probability,old.alternatives,old.evidence_ids,old.created_at_ns,old.valid_until_ns,old.model_version,old.supersedes_id,HypothesisStatus.SUPERSEDED)
        self.hypotheses[item.hypothesis_id]=item

    def snapshot(self,watermark_ns:int|None=None):
        if self.watermark_ns < 0: raise ValueError("advance the event-time watermark first")
        w=self.watermark_ns if watermark_ns is None else watermark_ns
        if w < 0 or w > self.watermark_ns: raise ValueError("snapshot watermark is not committed")
        ev=tuple(sorted((x for x in self.evidence.values() if x.event_time_ns-x.timestamp_uncertainty_ns <= w),key=lambda x:(x.event_time_ns,x.evidence_id)))
        ids={x.evidence_id for x in ev}
        hy=tuple(sorted((x for x in self.hypotheses.values() if x.created_at_ns <= w <= x.valid_until_ns and x.status is HypothesisStatus.PROVISIONAL and set(x.evidence_ids).issubset(ids)),key=lambda x:(x.created_at_ns,x.hypothesis_id)))
        counts={x.value:0 for x in Component}
        for x in ev: counts[x.component.value]+=1
        for x in hy: counts[x.component.value]+=1
        return Snapshot(w,ev,hy,tuple(sorted(counts.items())))


class Action(str,Enum):
    PRESENT="present"; ASK_CONFIRMATION="ask_confirmation"; DEFER="defer"; NO_OP="no_op"
class Consequence(str,Enum):
    LOW_REVERSIBLE="low_reversible"; EXTERNAL_REVERSIBLE="external_reversible"; HIGH="high_consequence"


@dataclass(frozen=True)
class Channel:
    channel_id:str
    modality:str
    available:bool
    reliability:float
    information_capacity:float
    latency_ms:float
    energy_mj:float
    interruption_cost:float
    privacy_cost:float
    supports_confirmation:bool=False
    usable_when_busy:bool=False

    def __post_init__(self):
        if not self.channel_id.strip() or not self.modality.strip(): raise ValueError("channel identity required")
        for n in ("reliability","information_capacity","latency_ms","energy_mj","interruption_cost","privacy_cost"):
            x=getattr(self,n)
            if not math.isfinite(x) or x < 0: raise ValueError(f"invalid {n}")
        if self.reliability > 1: raise ValueError("reliability must be <= 1")


@dataclass(frozen=True)
class Request:
    task_id:str
    required_information:float
    deadline_ms:float
    minimum_reliability:float
    maximum_interruption:float
    maximum_privacy_cost:float
    consequence:Consequence
    attention_busy:bool=False
    allow_no_op:bool=True

    def __post_init__(self):
        if not self.task_id.strip(): raise ValueError("task_id required")
        for n in ("required_information","deadline_ms","minimum_reliability","maximum_interruption","maximum_privacy_cost"):
            x=getattr(self,n)
            if not math.isfinite(x) or x < 0: raise ValueError(f"invalid {n}")
        if self.minimum_reliability > 1: raise ValueError("minimum reliability must be <= 1")


@dataclass(frozen=True)
class Plan:
    task_id:str
    action:Action
    channel_id:str|None
    reason:str
    latency_ms:float|None
    energy_mj:float|None
    rejected:tuple[tuple[str,str],...]
    compiler_version:str="interaction-compiler-reference-v0.1"


def compile_interaction(request:Request,channels:Sequence[Channel])->Plan:
    """Feasibility-first selection. It never authorizes or executes."""
    eligible=[]; rejected=[]
    for c in channels:
        reason=None
        if not c.available: reason="unavailable"
        elif c.reliability < request.minimum_reliability: reason="reliability_below_threshold"
        elif c.information_capacity < request.required_information: reason="insufficient_information_capacity"
        elif c.latency_ms > request.deadline_ms: reason="deadline_missed"
        elif c.interruption_cost > request.maximum_interruption: reason="interruption_cost_exceeded"
        elif c.privacy_cost > request.maximum_privacy_cost: reason="privacy_cost_exceeded"
        elif request.attention_busy and not c.usable_when_busy: reason="attention_conflict"
        if reason: rejected.append((c.channel_id,reason)); continue
        score=(0.35*(1-c.reliability)+0.20*c.latency_ms/max(request.deadline_ms,1.0)
               +0.15*c.energy_mj/(c.energy_mj+10.0)+0.20*c.interruption_cost+0.10*c.privacy_cost)
        eligible.append((score,c))
    if not eligible:
        action=Action.DEFER if request.consequence is Consequence.HIGH or not request.allow_no_op else Action.NO_OP
        reason="no feasible channel; defer" if action is Action.DEFER else "no feasible channel; deliberate no-op"
        return Plan(request.task_id,action,None,reason,None,None,tuple(sorted(rejected)))
    _,chosen=min(eligible,key=lambda x:(x[0],x[1].channel_id))
    if request.consequence is Consequence.HIGH:
        confirmation=[x for x in eligible if x[1].supports_confirmation]
        if not confirmation: return Plan(request.task_id,Action.DEFER,None,"high-consequence task needs explicit confirmation channel",None,None,tuple(sorted(rejected)))
        _,chosen=min(confirmation,key=lambda x:(x[0],x[1].channel_id))
        action=Action.ASK_CONFIRMATION; reason="request explicit commitment; no action is authorized"
    elif request.consequence is Consequence.EXTERNAL_REVERSIBLE and chosen.supports_confirmation:
        action=Action.ASK_CONFIRMATION; reason="external operation requires separate user commitment"
    else:
        action=Action.PRESENT; reason="least-cost feasible presentation; presentation is not execution"
    return Plan(request.task_id,action,chosen.channel_id,reason,chosen.latency_ms,chosen.energy_mj,tuple(sorted(rejected)))


@dataclass(frozen=True)
class TaskCapsule:
    """Portable task state; excludes opaque process memory and raw sensor buffers."""
    task_id:str
    schema_version:str
    goal:str
    success_criteria:tuple[str,...]
    progress:float
    evidence_ids:tuple[str,...]
    dependencies:tuple[str,...]
    required_capabilities:tuple[str,...]
    permission_refs:tuple[str,...]
    last_verified_result_ref:str|None
    state_version:int
    updated_at_ns:int

    def __post_init__(self):
        for n in ("task_id","schema_version","goal"):
            if not getattr(self,n).strip(): raise ValueError(f"{n} required")
        if not math.isfinite(self.progress) or not 0 <= self.progress <= 1: raise ValueError("progress must be in [0,1]")
        if self.state_version < 1 or self.updated_at_ns < 0: raise ValueError("invalid version/time")
        for n in ("success_criteria","evidence_ids","dependencies","required_capabilities","permission_refs"):
            values=getattr(self,n)
            if any(not isinstance(x,str) or not x.strip() for x in values) or len(values)!=len(set(values)):
                raise ValueError(f"{n} must contain unique non-empty strings")
