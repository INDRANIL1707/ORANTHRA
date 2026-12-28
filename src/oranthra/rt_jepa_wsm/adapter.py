"""Torch-model adapter that emits typed RT-JEPA–WSM prediction records.

This boundary converts model tensors into immutable predictive records against
an existing canonical snapshot. It never updates canonical world state.
"""
from __future__ import annotations

from typing import Mapping, Sequence
import math

import torch

from .contracts import (
    CanonicalWorldSnapshot, HorizonForecast, JointCategoricalLaw,
    PredictionKind, PredictionRecord,
)


class RTJEPAWSMModelAdapter:
    def __init__(
        self,
        model,
        *,
        model_id: str,
        model_version: str,
        checkpoint_sha256: str,
    ) -> None:
        if not model_id.strip() or not model_version.strip():
            raise ValueError("model_id and model_version are required")
        if len(checkpoint_sha256) != 64 or any(c not in "0123456789abcdef" for c in checkpoint_sha256):
            raise ValueError("checkpoint_sha256 must be lowercase SHA-256")
        if not isinstance(model, torch.nn.Module):
            raise ValueError("model must be a torch.nn.Module")
        self.model=model
        self.model_id=model_id
        self.model_version=model_version
        self.checkpoint_sha256=checkpoint_sha256

    @torch.inference_mode()
    def predict_from_snapshot(
        self,
        snapshot: CanonicalWorldSnapshot,
        *,
        episode_id: str,
        generated_at_ns: int,
        valid_until_ns: int,
        modalities: Mapping[str, torch.Tensor],
        valid_masks: Mapping[str, torch.Tensor],
        quality_features: Mapping[str, torch.Tensor],
        time_features: Mapping[str, torch.Tensor],
        past_actions: torch.Tensor,
        candidate_action_sequences: torch.Tensor,
        horizon_ns: Sequence[int],
        context_evidence_refs: Sequence[str],
        context_event_times_ns: Mapping[str, Sequence[int]],
        context_event_uncertainty_ns: Mapping[str, Sequence[int]],
        action_condition_refs: Sequence[str] = (),
    ) -> PredictionRecord:
        if not isinstance(snapshot, CanonicalWorldSnapshot):
            raise ValueError("snapshot must be a CanonicalWorldSnapshot")
        if not episode_id.strip():
            raise ValueError("episode_id is required")
        if isinstance(generated_at_ns, bool) or not isinstance(generated_at_ns,int) or generated_at_ns < snapshot.last_event_time_ns:
            raise ValueError("prediction time must not precede canonical event time")
        if isinstance(valid_until_ns,bool) or not isinstance(valid_until_ns,int) or valid_until_ns <= generated_at_ns:
            raise ValueError("valid_until_ns must follow generated_at_ns")
        horizons=tuple(horizon_ns)
        if not horizons or any(isinstance(x,bool) or not isinstance(x,int) or x<=0 for x in horizons):
            raise ValueError("horizon_ns must contain positive integer durations")
        if horizons!=tuple(sorted(set(horizons))):
            raise ValueError("horizon_ns must be strictly increasing")
        evidence=tuple(context_evidence_refs)
        actions=tuple(action_condition_refs)
        if not evidence or len(set(evidence))!=len(evidence) or any(not x.strip() for x in evidence):
            raise ValueError("context_evidence_refs must be unique and non-empty")
        if len(set(actions))!=len(actions) or any(not x.strip() for x in actions):
            raise ValueError("action_condition_refs must be unique non-empty references")
        if set(context_event_times_ns) != set(self.model.modalities) or set(context_event_uncertainty_ns) != set(self.model.modalities):
            raise ValueError("event-time metadata must be supplied for every configured modality")
        context_lengths=set()
        for modality in self.model.modalities:
            times=tuple(context_event_times_ns[modality])
            uncertainty=tuple(context_event_uncertainty_ns[modality])
            if modality not in modalities or modalities[modality].ndim != 3 or modalities[modality].shape[0] != 1:
                raise ValueError("each modality tensor must have batch size one")
            if modalities[modality].shape[1] != len(times):
                raise ValueError("event-time metadata length must match the modality context window")
            if not times or len(times)!=len(uncertainty):
                raise ValueError("each modality requires matching non-empty event-time and uncertainty arrays")
            if any(isinstance(x,bool) or not isinstance(x,int) or x<0 for x in times+uncertainty):
                raise ValueError("event times and uncertainties must be non-negative integers")
            if tuple(times)!=tuple(sorted(times)):
                raise ValueError("context event times must be monotonic per modality")
            if any(t+u>generated_at_ns for t,u in zip(times,uncertainty)):
                raise ValueError("future or clock-ambiguous observation would leak into causal prediction")
            context_lengths.add(len(times))
        if len(context_lengths)!=1:
            raise ValueError("modality context windows must share a common time index")
        if candidate_action_sequences.ndim!=3 or candidate_action_sequences.shape[0]!=1:
            raise ValueError("prediction adapter currently accepts one subject/world snapshot per call")
        if candidate_action_sequences.shape[1]<len(horizons):
            raise ValueError("candidate action sequence is shorter than requested horizon list")
        if candidate_action_sequences.shape[1]>self.model.config.max_horizons:
            raise ValueError("candidate action sequence exceeds model horizon capacity")

        was_training=self.model.training
        self.model.eval()
        try:
            forecasts=self.model.predict(
                modalities,valid_masks,quality_features,time_features,past_actions,
                candidate_action_sequences[:,:len(horizons)],
            )
        finally:
            if was_training:
                self.model.train()
        if len(forecasts)!=len(horizons):
            raise RuntimeError("model forecast count does not match requested horizons")

        converted=[]
        for horizon,forecast in zip(horizons,forecasts):
            latent=forecast.predicted_latent[0].detach().cpu().reshape(-1).tolist()
            scale=forecast.latent_scale[0].detach().cpu().reshape(-1).tolist()
            probabilities=torch.softmax(
                forecast.joint_logits[0].detach().cpu().reshape(-1),dim=-1
            ).tolist()
            if any(not math.isfinite(float(x)) for x in latent+scale+probabilities):
                raise ValueError("model output contains non-finite values")
            law=JointCategoricalLaw(
                observation_classes=tuple(f"observation:{i}" for i in range(self.model.config.observation_classes)),
                successor_state_classes=tuple(f"state:{i}" for i in range(self.model.config.successor_state_classes)),
                probabilities=tuple(float(x) for x in probabilities),
            )
            converted.append(HorizonForecast(
                horizon_ns=horizon,
                predicted_latent=tuple(float(x) for x in latent),
                latent_scale=tuple(float(x) for x in scale),
                joint_outcome=law,
            ))
        action_bytes=candidate_action_sequences.detach().to("cpu").contiguous().numpy().tobytes()
        action_digest=hashlib.sha256(action_bytes + "|".join(actions).encode("utf-8")).hexdigest()[:16]
        return PredictionRecord(
            prediction_id=f"prediction:{self.model_id}:{episode_id}:{generated_at_ns}:{action_digest}",
            model_id=self.model_id,
            model_version=self.model_version,
            checkpoint_sha256=self.checkpoint_sha256,
            episode_id=episode_id,
            subject_id=snapshot.subject_id,
            canonical_state_version=snapshot.version,
            topology_epoch=snapshot.topology_epoch,
            generated_at_ns=generated_at_ns,
            valid_until_ns=valid_until_ns,
            context_evidence_refs=evidence,
            action_condition_refs=actions,
            horizons=tuple(converted),
            prediction_kind=PredictionKind.JOINT_OUTCOME,
        )


__all__=["RTJEPAWSMModelAdapter"]
