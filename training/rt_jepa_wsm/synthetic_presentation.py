"""Synthetic presentation-interaction benchmark for RT-JEPA–WSM v0.3.

The simulation includes semantic presentation candidates, deterministic simulated
admission/output states, and a user/gaze/task proxy whose transition depends on
the realized presentation effect. It is synthetic model-only data: not real
OIS, not human behaviour data, not an optical simulation, and not a physical
ODE measurement.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import torch

from oranthra.rt_jepa_wsm.presentation_actions import (
    CandidatePresentationAction,
    ExecutedPresentationEffect,
    encode_candidate_action,
    encode_executed_effect,
)


_MODALITY = ("VISUAL", "AUDIO", "HAPTIC", "CONVENTIONAL", "NONE")
_ANCHOR = ("WORLD_LOCKED", "HEAD_LOCKED", "EYE_RELATIVE", "SCREEN_FIXED", "NOT_APPLICABLE")
_REGION = ("FOVEAL", "PERIPHERAL", "FULL_FIELD", "SYSTEM_OVERLAY", "NOT_APPLICABLE")


@dataclass
class SyntheticPresentationBatch:
    modalities: dict[str, torch.Tensor]
    valid_masks: dict[str, torch.Tensor]
    quality_features: dict[str, torch.Tensor]
    time_features: dict[str, torch.Tensor]
    past_actions: torch.Tensor
    executed_actions: torch.Tensor
    observation_class_labels: torch.Tensor
    successor_state_class_labels: torch.Tensor
    candidate_rollouts: dict[str, torch.Tensor]
    evaluator_truth: torch.Tensor
    episode_ids: tuple[str, ...]
    optical_config_ids: tuple[str, ...]
    metadata: dict[str, object]

    def agent_inputs(self) -> dict[str, object]:
        """Return trainable model inputs only; hidden simulator truth is excluded."""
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

    def to(self, device: torch.device | str) -> "SyntheticPresentationBatch":
        return SyntheticPresentationBatch(
            modalities={k: v.to(device) for k, v in self.modalities.items()},
            valid_masks={k: v.to(device) for k, v in self.valid_masks.items()},
            quality_features={k: v.to(device) for k, v in self.quality_features.items()},
            time_features={k: v.to(device) for k, v in self.time_features.items()},
            past_actions=self.past_actions.to(device),
            executed_actions=self.executed_actions.to(device),
            observation_class_labels=self.observation_class_labels.to(device),
            successor_state_class_labels=self.successor_state_class_labels.to(device),
            candidate_rollouts={k: v.to(device) for k, v in self.candidate_rollouts.items()},
            evaluator_truth=self.evaluator_truth.to(device),
            episode_ids=self.episode_ids,
            optical_config_ids=self.optical_config_ids,
            metadata=dict(self.metadata),
        )


def _randn(shape: tuple[int, ...], generator: torch.Generator) -> torch.Tensor:
    return torch.randn(shape, generator=generator, dtype=torch.float32)


def _uniform(generator: torch.Generator) -> float:
    return float(torch.rand((), generator=generator).item())


def _randint(low: int, high: int, generator: torch.Generator) -> int:
    return int(torch.randint(low, high, (), generator=generator).item())


def _clamp_reflect(value: float, velocity: float) -> tuple[float, float]:
    if value > 0.95:
        return 1.9 - value, -abs(velocity) * 0.7
    if value < -0.95:
        return -1.9 - value, abs(velocity) * 0.7
    return value, velocity


def _candidate(
    *,
    modality: str,
    anchor: str,
    region: str,
    target_u: float,
    target_v: float,
    priority: int,
    index: int,
) -> CandidatePresentationAction:
    visual = modality == "VISUAL"
    return CandidatePresentationAction(
        modality=modality,
        anchor_mode=anchor,
        region=region,
        detail_class="NORMAL" if visual else "NOT_APPLICABLE",
        focus_class="FIXED_FOCUS" if visual else "NOT_APPLICABLE",
        priority=priority,
        requested_duration_ms=250.0 if visual else 180.0,
        requires_user_attention=modality not in {"NONE"},
        has_nonvisual_fallback=visual,
        target_u=max(-1.0, min(1.0, target_u)),
        target_v=max(-1.0, min(1.0, target_v)),
        target_depth_m=1.0 + 2.0 * abs(target_u - target_v),
        content_ref=f"synthetic-content:{index}",
        plan_id=f"synthetic-plan:{index}",
    )


def _make_candidate_vector(
    modality: str,
    anchor: str,
    region: str,
    u: float,
    v: float,
    priority: int,
    index: int,
) -> tuple[float, ...]:
    return encode_candidate_action(_candidate(
        modality=modality,
        anchor=anchor,
        region=region,
        target_u=u,
        target_v=v,
        priority=priority,
        index=index,
    ))


def make_synthetic_presentation_batch(
    *,
    episodes: int,
    horizon: int,
    seed: int,
    max_horizons: int = 4,
    observation_noise: float = 0.025,
    dropout_probability: float = 0.04,
    user_response_gain_range: tuple[float, float] = (0.25, 0.8),
    invalid_calibration_probability: float = 0.05,
    stale_calibration_probability: float = 0.08,
) -> SyntheticPresentationBatch:
    if episodes < 1 or horizon < max_horizons or max_horizons < 1:
        raise ValueError("episodes >= 1 and horizon >= max_horizons >= 1 are required")
    if observation_noise < 0 or not 0 <= dropout_probability < 1:
        raise ValueError("invalid observation noise or dropout probability")
    if not 0 <= invalid_calibration_probability < 1 or not 0 <= stale_calibration_probability < 1:
        raise ValueError("calibration probabilities must lie in [0,1)")
    if invalid_calibration_probability + stale_calibration_probability >= 1:
        raise ValueError("invalid and stale calibration probabilities must sum to < 1")
    if not 0 < user_response_gain_range[0] < user_response_gain_range[1] <= 1:
        raise ValueError("user response gain range must satisfy 0 < low < high <= 1")

    gen = torch.Generator(device="cpu").manual_seed(seed)
    batch, steps = episodes, horizon + 1
    target = torch.rand((batch, 2), generator=gen) * 1.2 - 0.6
    target_velocity = _randn((batch, 2), gen) * 0.035
    gaze = torch.rand((batch, 2), generator=gen) * 1.6 - 0.8
    head_pose = torch.zeros((batch, 2), dtype=torch.float32)
    frame_slip = _randn((batch, 2), gen) * 0.015
    task_progress = torch.zeros((batch,), dtype=torch.float32)

    modalities = {
        "vision": torch.zeros((batch, steps, 4), dtype=torch.float32),
        "gaze": torch.zeros((batch, steps, 2), dtype=torch.float32),
        "imu": torch.zeros((batch, steps, 2), dtype=torch.float32),
        "gesture": torch.zeros((batch, steps, 2), dtype=torch.float32),
        "optical": torch.zeros((batch, steps, 2), dtype=torch.float32),
    }
    evaluator_truth = torch.zeros((batch, steps, 8), dtype=torch.float32)
    executed_actions = torch.zeros((batch, horizon, 62), dtype=torch.float32)
    candidate_rollouts = {
        "visual_world_foveal": torch.zeros((batch, max_horizons, 32), dtype=torch.float32),
        "visual_head_peripheral": torch.zeros((batch, max_horizons, 32), dtype=torch.float32),
        "audio_nonvisual": torch.zeros((batch, max_horizons, 32), dtype=torch.float32),
        "observe_noop": torch.zeros((batch, max_horizons, 32), dtype=torch.float32),
    }

    optical_configs: list[str] = []
    for episode in range(batch):
        gain = user_response_gain_range[0] + (
            user_response_gain_range[1] - user_response_gain_range[0]
        ) * _uniform(gen)
        optical_config = f"sim-ode-config-{seed}-{episode:05d}"
        optical_configs.append(optical_config)
        calibration_draw = _uniform(gen)
        if calibration_draw < invalid_calibration_probability:
            calibration_state = "INVALID"
        elif calibration_draw < invalid_calibration_probability + stale_calibration_probability:
            calibration_state = "STALE"
        else:
            calibration_state = "CURRENT"

        for t in range(steps):
            if t > 0:
                target = target + target_velocity
                for axis in range(2):
                    target[episode, axis], target_velocity[episode, axis] = _clamp_reflect(
                        float(target[episode, axis]), float(target_velocity[episode, axis])
                    )
                head_delta = _randn((2,), gen) * 0.025
                head_pose[episode] = head_pose[episode] + head_delta
                frame_slip[episode] = frame_slip[episode] + _randn((2,), gen) * 0.002

            target_xy = target[episode].clone()
            gaze_xy = gaze[episode].clone()
            vision_noise = _randn((4,), gen) * observation_noise
            gaze_noise = _randn((2,), gen) * observation_noise * 1.2
            imu_noise = _randn((2,), gen) * observation_noise * 0.7
            gesture_noise = _randn((2,), gen) * observation_noise
            optical_noise = _randn((2,), gen) * observation_noise * 0.8

            modalities["vision"][episode, t] = torch.cat((
                target_xy,
                target_velocity[episode],
            )) + vision_noise
            modalities["gaze"][episode, t] = gaze_xy + gaze_noise
            modalities["imu"][episode, t] = head_pose[episode] + imu_noise
            gaze_error = float(torch.linalg.vector_norm(target_xy - gaze_xy).item())
            modalities["gesture"][episode, t] = torch.tensor([
                task_progress[episode].item(),
                1.0 if gaze_error < 0.18 else 0.0,
            ]) + gesture_noise
            modalities["optical"][episode, t] = (
                frame_slip[episode] + optical_noise
            )
            evaluator_truth[episode, t] = torch.tensor([
                target_xy[0].item(), target_xy[1].item(),
                gaze_xy[0].item(), gaze_xy[1].item(),
                task_progress[episode].item(),
                frame_slip[episode, 0].item(), frame_slip[episode, 1].item(),
                gaze_error,
            ])

            if t >= horizon:
                continue

            # Randomized intervention: action class/region/anchor are not
            # deterministically tied to the target trajectory.
            draw = _uniform(gen)
            if draw < 0.58:
                modality = "VISUAL"
                anchor = "WORLD_LOCKED" if _uniform(gen) < 0.72 else "HEAD_LOCKED"
                region = "FOVEAL" if _uniform(gen) < 0.65 else "PERIPHERAL"
            elif draw < 0.76:
                modality, anchor, region = "AUDIO", "NOT_APPLICABLE", "NOT_APPLICABLE"
            elif draw < 0.88:
                modality, anchor, region = "HAPTIC", "NOT_APPLICABLE", "NOT_APPLICABLE"
            elif draw < 0.94:
                modality, anchor, region = "CONVENTIONAL", "NOT_APPLICABLE", "NOT_APPLICABLE"
            else:
                modality, anchor, region = "NONE", "NOT_APPLICABLE", "NOT_APPLICABLE"

            request_u = float(target_xy[0].item())
            request_v = float(target_xy[1].item())
            priority = _randint(1, 11, gen)
            candidate = _candidate(
                modality=modality,
                anchor=anchor,
                region=region,
                target_u=request_u,
                target_v=request_v,
                priority=priority,
                index=episode * horizon + t,
            )

            pose_state = "INVALID" if _uniform(gen) < 0.025 else (
                "DEGRADED" if _uniform(gen) < 0.1 else "VALID"
            )
            if calibration_state == "INVALID" or pose_state == "INVALID":
                optical_quality = "INVALID"
            elif calibration_state == "STALE" or pose_state == "DEGRADED":
                optical_quality = "STALE"
            else:
                optical_quality = "QUALIFIED"

            if modality in {"AUDIO", "HAPTIC", "CONVENTIONAL"}:
                # A separate interaction output provider supplies its own
                # admission and receipt; it is not an optical measurement.
                if _uniform(gen) < 0.04:
                    admission_state = "REJECTED"
                    output_state = "NOT_PRESENTED"
                    latency = None
                    provider_receipt = None
                else:
                    admission_state = "ADMITTED"
                    output_state = "NONVISUAL_OUTPUT_REPORTED"
                    latency = 4.0 + 24.0 * _uniform(gen)
                    provider_receipt = f"sim-nonvisual-receipt:{episode}:{t}"
                quality_state = "NOT_APPLICABLE"
                pose_for_effect = "NOT_APPLICABLE"
                calibration_for_effect = "NOT_APPLICABLE"
                coverage = None
                has_measurement = False
            elif modality == "NONE":
                admission_state = "NOT_CHECKED"
                output_state = "NOT_PRESENTED"
                quality_state = "NOT_APPLICABLE"
                pose_for_effect = "NOT_APPLICABLE"
                calibration_for_effect = "NOT_APPLICABLE"
                latency = None
                coverage = None
                has_measurement = False
                provider_receipt = None
            elif optical_quality == "INVALID":
                admission_state = "REJECTED"
                output_state = "NOT_PRESENTED"
                quality_state = optical_quality
                pose_for_effect = pose_state
                calibration_for_effect = calibration_state
                latency = None
                coverage = None
                has_measurement = False
                provider_receipt = None
            elif optical_quality == "STALE":
                admission_state = "DEFERRED"
                output_state = "NOT_PRESENTED"
                quality_state = optical_quality
                pose_for_effect = pose_state
                calibration_for_effect = calibration_state
                latency = None
                coverage = None
                has_measurement = False
                provider_receipt = None
            else:
                admission_state = "ADMITTED"
                output_state = "SCANNED_OUT"
                quality_state = optical_quality
                pose_for_effect = pose_state
                calibration_for_effect = calibration_state
                latency = 18.0 + 35.0 * _uniform(gen)
                coverage = 0.65 + 0.35 * _uniform(gen)
                has_measurement = False  # synthetic proxy; never call this measured ODE output
                provider_receipt = f"sim-display-receipt:{episode}:{t}"

            effect = ExecutedPresentationEffect(
                candidate=candidate,
                admission_state=admission_state,
                output_state=output_state,
                optical_quality=quality_state,
                pose_state=pose_for_effect,
                calibration_state=calibration_for_effect,
                actual_latency_ms=latency,
                eye_box_coverage=coverage,
                optical_measurement_available=has_measurement,
                event_id=f"sim-presentation-effect:{episode}:{t}",
                provider_receipt_ref=provider_receipt,
            )
            executed_actions[episode, t] = torch.tensor(
                encode_executed_effect(effect), dtype=torch.float32
            )

            # User-response dynamics are causally affected by the realized
            # presentation, not merely by the proposal. This is a toy process,
            # not a calibrated human visual/attention model.
            if output_state == "SCANNED_OUT":
                cue_gain = gain * (0.9 if region == "FOVEAL" else 0.45)
                if anchor == "HEAD_LOCKED":
                    cue_gain *= 0.55
                cue_target = torch.tensor([request_u, request_v], dtype=torch.float32)
                gaze[episode] = gaze[episode] + cue_gain * (cue_target - gaze[episode])
            elif output_state == "NONVISUAL_OUTPUT_REPORTED":
                cue_gain = gain * (
                    0.12 if modality == "AUDIO"
                    else 0.08 if modality == "HAPTIC"
                    else 0.06
                )
                gaze[episode] = gaze[episode] + cue_gain * (target_xy - gaze[episode])
            else:
                gaze[episode] = gaze[episode] + _randn((2,), gen) * 0.004

            new_error = float(torch.linalg.vector_norm(target_xy - gaze[episode]).item())
            if new_error < 0.18:
                task_progress[episode] = min(1.0, float(task_progress[episode].item()) + 0.08)
            else:
                task_progress[episode] = max(0.0, float(task_progress[episode].item()) - 0.015)

    # Previous-effect history is aligned so position t holds the effect that
    # caused observation t; position 0 is the no-previous-effect sentinel.
    past_actions = torch.zeros((batch, steps, 62), dtype=torch.float32)
    past_actions[:, 1:] = executed_actions

    valid_masks: dict[str, torch.Tensor] = {}
    quality_features: dict[str, torch.Tensor] = {}
    time_features: dict[str, torch.Tensor] = {}
    offsets = {"vision": -0.00015, "gaze": 0.0002, "imu": 0.0, "gesture": 0.00035, "optical": -0.00025}
    for index, name in enumerate(sorted(modalities)):
        valid = torch.rand((batch, steps), generator=gen) >= dropout_probability
        valid_masks[name] = valid
        quality = torch.zeros((batch, steps, 4), dtype=torch.float32)
        quality[:, :, 0] = 1.0 / (1.0 + observation_noise * (1 + index))
        quality[:, :, 1] = valid.float()
        quality[:, :, 2] = abs(offsets[name])
        quality[:, :, 3] = 0.0001 * (index + 1)
        quality_features[name] = quality
        time = torch.zeros((batch, steps, 2), dtype=torch.float32)
        time[:, :, 0] = offsets[name]
        time[:, :, 1] = 0.0001 * (index + 1)
        time_features[name] = time

    # Build prospective candidate rollouts. These are requests only, repeated
    # over the horizon to model a persistent presentation policy.
    for episode in range(batch):
        # Candidate requests are constructed from the latest sensor-visible
        # observation only. Do not use simulator target state or evaluator truth
        # here: that would leak hidden future/privileged state into planning.
        latest_observed_target = modalities["vision"][episode, horizon, :2]
        u = float(latest_observed_target[0].item())
        v = float(latest_observed_target[1].item())
        options = {
            "visual_world_foveal": _make_candidate_vector(
                "VISUAL", "WORLD_LOCKED", "FOVEAL", u, v, 7, episode * 10 + 1
            ),
            "visual_head_peripheral": _make_candidate_vector(
                "VISUAL", "HEAD_LOCKED", "PERIPHERAL", u, v, 4, episode * 10 + 2
            ),
            "audio_nonvisual": _make_candidate_vector(
                "AUDIO", "NOT_APPLICABLE", "NOT_APPLICABLE", u, v, 5, episode * 10 + 3
            ),
            "observe_noop": _make_candidate_vector(
                "NONE", "NOT_APPLICABLE", "NOT_APPLICABLE", u, v, 1, episode * 10 + 4
            ),
        }
        for name, vector in options.items():
            candidate_rollouts[name][episode] = torch.tensor(
                [vector] * max_horizons, dtype=torch.float32
            )

    # Proxy labels are derived from agent-visible feature channels, not from
    # evaluator_truth. They are deliberately coarse task-specific classes.
    observation_labels = torch.zeros((batch, horizon, max_horizons), dtype=torch.long)
    successor_labels = torch.zeros_like(observation_labels)
    for start in range(horizon):
        for h in range(1, max_horizons + 1):
            if start + h <= horizon:
                target_x = modalities["vision"][:, start + h, 0]
                progress = modalities["gesture"][:, start + h, 0]
                observation_labels[:, start, h - 1] = (
                    ((target_x + 1.0) / 2.0 * 4.0).clamp(0, 3.999).long()
                )
                successor_labels[:, start, h - 1] = (
                    progress.clamp(0, 0.9999) * 4.0
                ).long()

    episode_ids = tuple(f"presentation-sim-{seed}-{i:05d}" for i in range(batch))
    metadata = {
        "generator": "synthetic_presentation_interaction_v1",
        "seed": seed,
        "episodes": episodes,
        "horizon": horizon,
        "observation_noise": observation_noise,
        "dropout_probability": dropout_probability,
        "user_response_gain_range": list(user_response_gain_range),
        "invalid_calibration_probability": invalid_calibration_probability,
        "stale_calibration_probability": stale_calibration_probability,
        "evidence_class": "SYNTHETIC_MODEL_ONLY",
        "action_representation": "oranthra.presentation.action-features.v1",
        "candidate_action_dim": 32,
        "executed_action_dim": 62,
        "user_response_model": "toy_gaze_response_dynamics",
        "optical_measurement_available": False,
        "human_participant_data_used": False,
        "neural_data_used": False,
        "excluded_claims": [
            "real OIS performance",
            "human gaze or attention dynamics",
            "physical ODE scanout",
            "photometric eye-plane measurement",
            "BCI or neural intent",
        ],
        "evaluator_truth_access": "evaluator_only",
    }
    return SyntheticPresentationBatch(
        modalities=modalities,
        valid_masks=valid_masks,
        quality_features=quality_features,
        time_features=time_features,
        past_actions=past_actions,
        executed_actions=executed_actions,
        observation_class_labels=observation_labels,
        successor_state_class_labels=successor_labels,
        candidate_rollouts=candidate_rollouts,
        evaluator_truth=evaluator_truth,
        episode_ids=episode_ids,
        optical_config_ids=tuple(optical_configs),
        metadata=metadata,
    )


__all__ = ["SyntheticPresentationBatch", "make_synthetic_presentation_batch"]
