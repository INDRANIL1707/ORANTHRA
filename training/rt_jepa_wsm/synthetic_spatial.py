"""Synthetic spatial-interaction trajectory generator for RT-JEPA–WSM plumbing.

All outputs are explicitly synthetic model-only data. The modality called
'gesture' is a controlled action proxy; 'optical' is a toy spatial measurement
proxy. This generator creates no EEG, neural or human-participant data and
must never be described as BCI training or physical sensor validation.

Agent-visible inputs/labels are separated from evaluator-only hidden dynamics.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping
import torch


@dataclass
class SyntheticSpatialBatch:
    modalities: dict[str, torch.Tensor]
    valid_masks: dict[str, torch.Tensor]
    quality_features: dict[str, torch.Tensor]
    time_features: dict[str, torch.Tensor]
    past_actions: torch.Tensor
    executed_actions: torch.Tensor
    observation_class_labels: torch.Tensor
    successor_state_class_labels: torch.Tensor
    evaluator_truth: torch.Tensor
    episode_ids: tuple[str, ...]
    world_config_ids: tuple[str, ...]
    metadata: dict[str, object]

    def agent_inputs(self) -> dict[str, object]:
        """Return only agent-visible tensors; evaluator_truth is excluded."""
        return {
            "modalities": self.modalities,
            "valid_masks": self.valid_masks,
            "quality_features": self.quality_features,
            "time_features": self.time_features,
            "past_actions": self.past_actions,
            "executed_actions": self.executed_actions,
            "observation_class_labels": self.observation_class_labels,
            "successor_state_class_labels": self.successor_state_class_labels,
        }

    def to(self, device: torch.device | str) -> "SyntheticSpatialBatch":
        return SyntheticSpatialBatch(
            modalities={k:v.to(device) for k,v in self.modalities.items()},
            valid_masks={k:v.to(device) for k,v in self.valid_masks.items()},
            quality_features={k:v.to(device) for k,v in self.quality_features.items()},
            time_features={k:v.to(device) for k,v in self.time_features.items()},
            past_actions=self.past_actions.to(device),
            executed_actions=self.executed_actions.to(device),
            observation_class_labels=self.observation_class_labels.to(device),
            successor_state_class_labels=self.successor_state_class_labels.to(device),
            evaluator_truth=self.evaluator_truth.to(device),
            episode_ids=self.episode_ids,
            world_config_ids=self.world_config_ids,
            metadata=dict(self.metadata),
        )


def _randn(shape, generator: torch.Generator) -> torch.Tensor:
    return torch.randn(shape, generator=generator, dtype=torch.float32)


def _quantize(values: torch.Tensor, low: float, high: float, classes: int) -> torch.Tensor:
    normalized = ((values - low) / (high - low)).clamp(0.0, 0.999999)
    return torch.floor(normalized * classes).long()


def make_synthetic_spatial_batch(
    *,
    episodes: int,
    horizon: int,
    seed: int,
    max_horizons: int = 4,
    mass_range: tuple[float, float] = (0.6, 1.8),
    damping_range: tuple[float, float] = (0.72, 0.97),
    sensor_noise: float = 0.02,
    dropout_probability: float = 0.08,
    regime_change: bool = False,
) -> SyntheticSpatialBatch:
    if episodes < 1 or horizon < max_horizons or max_horizons < 1:
        raise ValueError("episodes >= 1 and horizon >= max_horizons >= 1 are required")
    if not (0.0 < mass_range[0] < mass_range[1]) or not (0.0 < damping_range[0] < damping_range[1] <= 1.0):
        raise ValueError("invalid physical parameter ranges")
    if sensor_noise < 0 or not 0 <= dropout_probability < 1:
        raise ValueError("invalid sensor noise/dropout")
    gen = torch.Generator(device="cpu").manual_seed(seed)
    batch = episodes
    dt = 0.04
    mass = mass_range[0] + (mass_range[1]-mass_range[0]) * torch.rand((batch,1),generator=gen)
    damping = damping_range[0] + (damping_range[1]-damping_range[0]) * torch.rand((batch,1),generator=gen)
    action_scale = 0.4 + 1.2 * torch.rand((batch,1),generator=gen)
    state = torch.zeros((batch,4),dtype=torch.float32)
    state[:,:2] = torch.rand((batch,2),generator=gen) * 1.2 - 0.6
    state[:,2:] = _randn((batch,2),gen) * 0.12
    states=[state.clone()]
    actions=[]
    change_step=max(1,horizon//2)
    change_factor=0.72 + 0.12*torch.rand((batch,1),generator=gen)
    for t in range(horizon):
        action=(torch.rand((batch,2),generator=gen)*2.0-1.0)*action_scale
        current_damping=damping * (change_factor if regime_change and t>=change_step else 1.0)
        accel=action/mass
        velocity=current_damping*state[:,2:] + dt*accel
        position=state[:,:2]+dt*velocity
        boundary=position.abs()>1.0
        position=torch.where(boundary,position.sign()*(2.0-position.abs()),position)
        velocity=torch.where(boundary,-0.55*velocity,velocity)
        disturbance=_randn((batch,2),gen)*0.003
        state=torch.cat((position,velocity+disturbance),dim=-1)
        actions.append(action)
        states.append(state.clone())
    truth=torch.stack(states,dim=1)
    action_tensor=torch.stack(actions,dim=1)

    # Adapter-level measurements. These are synthetic feature channels, not raw camera,
    # EEG, EOG, sEMG or optical hardware outputs.
    vision=truth + _randn(truth.shape,gen)*sensor_noise
    gaze=truth[:,:,:2] + _randn((batch,horizon+1,2),gen)*sensor_noise*1.2
    imu=truth[:,:,2:] + _randn((batch,horizon+1,2),gen)*sensor_noise*0.8
    previous_action=torch.zeros((batch,horizon+1,2),dtype=torch.float32)
    previous_action[:,1:]=action_tensor
    gesture=previous_action + _randn(previous_action.shape,gen)*sensor_noise*0.5
    optical=truth[:,:,:2] + _randn((batch,horizon+1,2),gen)*sensor_noise*0.6

    modalities={
        "vision":vision,
        "gaze":gaze,
        "imu":imu,
        "gesture":gesture,
        "optical":optical,
    }
    valid_masks={}
    quality_features={}
    time_features={}
    for index,name in enumerate(sorted(modalities)):
        x=modalities[name]
        valid=(torch.rand((batch,horizon+1),generator=gen)>=dropout_probability)
        valid_masks[name]=valid
        # Structured quality vector: nominal SNR proxy, drop flag, clock offset,
        # uncertainty. No semantic intent confidence is stored here.
        noise_level=sensor_noise*(1.0 + 0.15*index)
        offset=(index-2)*0.0005
        uncertainty=0.0001*(index+1)
        q=torch.zeros((batch,horizon+1,4),dtype=torch.float32)
        q[:,:,0]=1.0/(1.0+noise_level)
        q[:,:,1]=valid.float()
        q[:,:,2]=abs(offset)
        q[:,:,3]=uncertainty
        quality_features[name]=q
        tm=torch.zeros((batch,horizon+1,2),dtype=torch.float32)
        tm[:,:,0]=offset
        tm[:,:,1]=uncertainty
        time_features[name]=tm

    past_actions=torch.zeros((batch,horizon+1,2),dtype=torch.float32)
    past_actions[:,1:]=action_tensor

    # Labels are quantized from agent-visible noisy measurements, not hidden
    # evaluator truth. They supervise a discrete proxy joint law only.
    obs_x=vision[:,:,0]
    speed=torch.linalg.vector_norm(imu,dim=-1)
    observation_labels=torch.zeros((batch,horizon,max_horizons),dtype=torch.long)
    successor_labels=torch.zeros_like(observation_labels)
    for start in range(horizon):
        for h in range(1,max_horizons+1):
            if start+h <= horizon:
                observation_labels[:,start,h-1]=_quantize(obs_x[:,start+h],-1.25,1.25,4)
                successor_labels[:,start,h-1]=_quantize(speed[:,start+h],0.0,1.5,4)

    split_prefix="regime" if regime_change else "stationary"
    episode_ids=tuple(f"{split_prefix}-{seed}-{i:05d}" for i in range(episodes))
    # Config IDs are per episode to make group-split audits explicit.
    world_config_ids=tuple(
        f"mass-{float(mass[i,0]):.4f}_damping-{float(damping[i,0]):.4f}_scale-{float(action_scale[i,0]):.4f}"
        for i in range(episodes)
    )
    metadata={
        "generator":"synthetic_spatial_point_mass_v1",
        "seed":seed,
        "episodes":episodes,
        "horizon":horizon,
        "dt_s":dt,
        "sensor_noise":sensor_noise,
        "dropout_probability":dropout_probability,
        "regime_change":regime_change,
        "change_step":change_step if regime_change else None,
        "evidence_class":"SYNTHETIC_MODEL_ONLY",
        "label_source":"agent_visible_noisy_vision_and_imu_proxies",
        "excluded_modalities":["raw_eeg","raw_eog","raw_semg","real_gaze_camera","physical_ode"],
        "hidden_truth_access":"evaluator_only",
    }
    return SyntheticSpatialBatch(
        modalities,valid_masks,quality_features,time_features,past_actions,
        action_tensor,observation_labels,successor_labels,truth,
        episode_ids,world_config_ids,metadata,
    )


@dataclass(frozen=True)
class EpisodeSplit:
    split_name: str
    episode_ids: tuple[str,...]
    world_config_ids: tuple[str,...]


def audit_disjoint_splits(splits: tuple[EpisodeSplit,...]) -> None:
    names=[x.split_name for x in splits]
    if len(names)!=len(set(names)):
        raise ValueError("split names must be unique")
    for field in ("episode_ids","world_config_ids"):
        seen={}
        for split in splits:
            values=getattr(split,field)
            if len(values)!=len(set(values)):
                raise ValueError(f"{field} contains duplicates in {split.split_name}")
            for value in values:
                if value in seen:
                    raise ValueError(f"{field} leakage: {value} appears in {seen[value]} and {split.split_name}")
                seen[value]=split.split_name


__all__=["SyntheticSpatialBatch","EpisodeSplit","make_synthetic_spatial_batch","audit_disjoint_splits"]
