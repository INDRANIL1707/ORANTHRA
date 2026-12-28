"""Train and evaluate RT-JEPA–WSM v0.3 on synthetic ODE interaction dynamics.

This is a simulator-only causal/action-conditioning experiment. It does not
train on human data, real OIS/ODE measurements, or physical near-eye output.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import random
import time

import torch
import torch.nn.functional as F

from oranthra.rt_jepa_wsm.diagnostics import latent_geometry_report
from oranthra.rt_jepa_wsm.model import RTJEPAWSM, RTJEPAWSMConfig
from presentation_event_dataset import build_presentation_lifecycle_records
from synthetic_presentation import make_synthetic_presentation_batch


def _inputs(batch):
    return batch.agent_inputs()


def _metrics(model, batch):
    model.eval()
    with torch.no_grad():
        result = model.training_loss(**_inputs(batch))
        fused, observed = model.fuse_modalities(
            batch.modalities,
            batch.valid_masks,
            batch.quality_features,
            batch.time_features,
            target=False,
        )
        geometry = latent_geometry_report(fused, observed)
    return {
        "total_loss": float(result.total_loss.cpu()),
        "latent_loss": float(result.latent_loss.cpu()),
        "joint_nll": float(result.joint_nll.cpu()),
        "scale_nll": float(result.scale_nll.cpu()),
        "prediction_count": int(result.prediction_count),
        "valid_target_count": int(result.valid_target_count),
        "representation_geometry": geometry,
    }


def _persistence_baseline(model, batch):
    """Repeat the current fused latent and compare to future EMA target latents."""
    model.eval()
    with torch.no_grad():
        context, context_valid = model.fuse_modalities(
            batch.modalities,
            batch.valid_masks,
            batch.quality_features,
            batch.time_features,
            target=False,
        )
        target, target_valid = model.fuse_modalities(
            batch.modalities,
            batch.valid_masks,
            batch.quality_features,
            batch.time_features,
            target=True,
        )
        time_steps = context.shape[1]
        horizon_limit = model.config.max_horizons
        per_horizon = []
        for horizon in range(1, horizon_limit + 1):
            losses = []
            for start in range(time_steps - horizon_limit):
                mask = context_valid[:, start] & target_valid[:, start + horizon]
                if not bool(mask.any()):
                    continue
                losses.append(F.smooth_l1_loss(
                    context[mask, start],
                    target[mask, start + horizon],
                    reduction="mean",
                ))
            per_horizon.append(
                float(torch.stack(losses).mean().cpu()) if losses else None
            )
    finite = [value for value in per_horizon if value is not None]
    return {
        "per_horizon_smooth_l1": per_horizon,
        "mean_smooth_l1": sum(finite) / len(finite) if finite else None,
        "baseline": "persistence_repeat_current_fused_latent",
        "interpretation": "same representation space and valid context/future-target masks; not a physical/task-space metric",
    }


def _action_ablation(model, batch):
    """Compare actual realized actions with zero and cross-episode shuffled actions."""
    inputs = _inputs(batch)
    with torch.no_grad():
        correct = model.training_loss(**inputs).total_loss
        zero_inputs = dict(inputs)
        zero_inputs["past_actions"] = torch.zeros_like(batch.past_actions)
        zero_inputs["executed_actions"] = torch.zeros_like(batch.executed_actions)
        zero = model.training_loss(**zero_inputs).total_loss

        shuffled = torch.roll(batch.executed_actions, shifts=1, dims=0)
        shuffled_past = torch.zeros_like(batch.past_actions)
        shuffled_past[:, 1:] = shuffled
        shuffled_inputs = dict(inputs)
        shuffled_inputs["past_actions"] = shuffled_past
        shuffled_inputs["executed_actions"] = shuffled
        shuffled_loss = model.training_loss(**shuffled_inputs).total_loss
    return {
        "correct_action_loss": float(correct.cpu()),
        "zero_action_loss": float(zero.cpu()),
        "shuffled_action_loss": float(shuffled_loss.cpu()),
        "zero_minus_correct": float((zero - correct).cpu()),
        "shuffled_minus_correct": float((shuffled_loss - correct).cpu()),
        "interpretation": "diagnostic_only; higher ablation loss is evidence of action use, not proof of causal identification",
    }


def _candidate_rollout_separation(model, batch):
    model.eval()
    with torch.no_grad():
        forecasts = {
            name: model.predict(
                batch.modalities,
                batch.valid_masks,
                batch.quality_features,
                batch.time_features,
                batch.past_actions,
                candidate_sequence,
            )
            for name, candidate_sequence in batch.candidate_rollouts.items()
        }
    reference = forecasts["observe_noop"]
    report = {}
    for name, sequence in forecasts.items():
        if name == "observe_noop":
            continue
        per_horizon = []
        for idx, (forecast, ref) in enumerate(zip(sequence, reference), start=1):
            distance = torch.linalg.vector_norm(
                forecast.predicted_latent - ref.predicted_latent, dim=-1
            ).mean()
            per_horizon.append(float(distance.cpu()))
        report[name] = per_horizon
    return {
        "mean_latent_separation_from_noop_by_horizon": report,
        "interpretation": "model-output sensitivity only; not a task-utility or optical-quality result",
    }


def _train_epoch(model, optimizer, batch, *, grad_clip: float) -> dict[str, float]:
    model.train()
    optimizer.zero_grad(set_to_none=True)
    result = model.training_loss(**_inputs(batch))
    result.total_loss.backward()
    torch.nn.utils.clip_grad_norm_(
        [parameter for parameter in model.parameters() if parameter.requires_grad],
        max_norm=grad_clip,
    )
    optimizer.step()
    model.update_target_encoders()
    return {
        "total_loss": float(result.total_loss.detach().cpu()),
        "latent_loss": float(result.latent_loss.detach().cpu()),
        "joint_nll": float(result.joint_nll.detach().cpu()),
        "scale_nll": float(result.scale_nll.detach().cpu()),
        "valid_target_count": int(result.valid_target_count),
    }


def run(args) -> dict[str, object]:
    if args.epochs < 1 or args.train_episodes < 2 or args.val_episodes < 1 or args.test_episodes < 1:
        raise ValueError("epochs >= 1, train_episodes >= 2, and val/test_episodes >= 1 are required")
    if args.horizon < args.max_horizons or args.max_horizons < 1:
        raise ValueError("horizon must be >= max_horizons >= 1")
    if args.learning_rate <= 0 or args.weight_decay < 0 or args.grad_clip <= 0:
        raise ValueError("invalid optimizer configuration")

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    device = torch.device(args.device)

    # Independent random seeds and episode/configuration IDs prevent trajectory overlap.
    train = make_synthetic_presentation_batch(
        episodes=args.train_episodes,
        horizon=args.horizon,
        seed=args.seed,
        max_horizons=args.max_horizons,
        observation_noise=args.observation_noise,
        dropout_probability=args.dropout_probability,
    ).to(device)
    validation = make_synthetic_presentation_batch(
        episodes=args.val_episodes,
        horizon=args.horizon,
        seed=args.seed + 1_000_003,
        max_horizons=args.max_horizons,
        observation_noise=args.observation_noise,
        dropout_probability=args.dropout_probability,
    ).to(device)
    test = make_synthetic_presentation_batch(
        episodes=args.test_episodes,
        horizon=args.horizon,
        seed=args.seed + 2_000_033,
        max_horizons=args.max_horizons,
        observation_noise=args.observation_noise,
        dropout_probability=args.dropout_probability,
    ).to(device)
    shifted_test = make_synthetic_presentation_batch(
        episodes=args.test_episodes,
        horizon=args.horizon,
        seed=args.seed + 3_000_091,
        max_horizons=args.max_horizons,
        observation_noise=args.observation_noise * 1.5,
        dropout_probability=min(0.25, args.dropout_probability * 2.0),
        user_response_gain_range=(0.85, 0.99),
        invalid_calibration_probability=0.15,
        stale_calibration_probability=0.20,
    ).to(device)

    all_episodes = (
        train.episode_ids + validation.episode_ids + test.episode_ids
        + shifted_test.episode_ids
    )
    all_configs = (
        train.optical_config_ids + validation.optical_config_ids + test.optical_config_ids
        + shifted_test.optical_config_ids
    )
    if len(all_episodes) != len(set(all_episodes)) or len(all_configs) != len(set(all_configs)):
        raise RuntimeError("episode or optical configuration leakage across splits")

    config = RTJEPAWSMConfig(
        modality_dims={
            "vision": 4,
            "gaze": 2,
            "imu": 2,
            "gesture": 2,
            "optical": 2,
        },
        action_dim=2,  # compatibility fallback; explicit typed dimensions override it
        executed_action_dim=62,
        candidate_action_dim=32,
        quality_dim=4,
        time_feature_dim=2,
        latent_dim=args.latent_dim,
        memory_dim=args.memory_dim,
        width=args.width,
        max_horizons=args.max_horizons,
        observation_classes=4,
        successor_state_classes=4,
        ema_tau=args.ema_tau,
    )
    model = RTJEPAWSM(config).to(device)
    optimizer = torch.optim.AdamW(
        [parameter for parameter in model.parameters() if parameter.requires_grad],
        lr=args.learning_rate,
        weight_decay=args.weight_decay,
    )

    history = []
    started = time.perf_counter()
    best_validation = float("inf")
    best_state = None
    for epoch in range(args.epochs):
        train_metrics = _train_epoch(model, optimizer, train, grad_clip=args.grad_clip)
        validation_metrics = _metrics(model, validation)
        row = {
            "epoch": epoch + 1,
            "train": train_metrics,
            "validation": validation_metrics,
        }
        history.append(row)
        if validation_metrics["total_loss"] < best_validation:
            best_validation = validation_metrics["total_loss"]
            best_state = {
                key: value.detach().cpu().clone()
                for key, value in model.state_dict().items()
            }

    if best_state is not None:
        model.load_state_dict(best_state)
    test_metrics = _metrics(model, test)
    test_persistence = _persistence_baseline(model, test)
    action_ablation = _action_ablation(model, test)
    candidate_sensitivity = _candidate_rollout_separation(model, test)
    shifted_test_metrics = _metrics(model, shifted_test)
    shifted_persistence = _persistence_baseline(model, shifted_test)
    shifted_action_ablation = _action_ablation(model, shifted_test)
    elapsed_s = time.perf_counter() - started

    # Build and validate the same causal event lifecycle used by runtime. These
    # are sidecar evidence records, never model input tensors.
    event_splits = {
        "train": build_presentation_lifecycle_records(train),
        "validation": build_presentation_lifecycle_records(validation),
        "test": build_presentation_lifecycle_records(test),
        "shifted_test": build_presentation_lifecycle_records(shifted_test),
    }

    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    event_artifacts = {}
    for split_name, events in event_splits.items():
        event_path = output / f"{split_name}_presentation_events.jsonl"
        event_path.write_text(
            "".join(json.dumps(event, sort_keys=True, allow_nan=False) + "\n" for event in events),
            encoding="utf-8",
        )
        event_artifacts[split_name] = {
            "file": event_path.name,
            "event_count": len(events),
            "sha256": __import__("hashlib").sha256(event_path.read_bytes()).hexdigest(),
            "evidence_class": "SIMULATED",
        }
    checkpoint_path = output / "rt_jepa_wsm_presentation_v0.3.pt"
    torch.save({
        "model_state_dict": model.state_dict(),
        "config": asdict(config),
        "model_contract": model.model_contract,
        "seed": args.seed,
    }, checkpoint_path)

    run_manifest = {
        "model_version": "0.3.0",
        "model_contract": model.model_contract,
        "training_command": "training/rt_jepa_wsm/train_presentation.py",
        "evidence_class": "SYNTHETIC_MODEL_ONLY",
        "real_optical_measurements_used": False,
        "human_participant_data_used": False,
        "neural_data_used": False,
        "device": str(device),
        "seed": args.seed,
        "config": asdict(config),
        "dataset": {
            "generator": "synthetic_presentation_interaction_v1",
            "train": train.metadata,
            "validation": validation.metadata,
            "test": test.metadata,
            "shifted_test": shifted_test.metadata,
            "episode_ids_disjoint": True,
            "optical_config_ids_disjoint": True,
        },
        "history": history,
        "test_metrics": test_metrics,
        "test_persistence_baseline": test_persistence,
        "shifted_test_metrics": shifted_test_metrics,
        "shifted_persistence_baseline": shifted_persistence,
        "action_ablation": action_ablation,
        "shifted_action_ablation": shifted_action_ablation,
        "candidate_rollout_sensitivity": candidate_sensitivity,
        "presentation_event_sidecars": event_artifacts,
        "elapsed_training_s": elapsed_s,
        "checkpoint_file": checkpoint_path.name,
        "checkpoint_sha256": __import__("hashlib").sha256(checkpoint_path.read_bytes()).hexdigest(),
        "synthetic_dynamics_shift": {
            "type": "higher toy gaze-response gain, increased feature noise/dropout, higher calibration-fault rates",
            "meaning": "controlled simulator shift only; not a claim about human or physical device shifts"
        },
        "interpretation_limit": (
            "This benchmark verifies software and synthetic action-conditioning mechanics only. "
            "It does not validate real human response, OIS gaze, ODE optics, visual comfort, "
            "physical latency, safety or a general world model."
        ),
    }
    manifest_path = output / "run_manifest.json"
    manifest_path.write_text(json.dumps(run_manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return run_manifest


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="artifacts/rt_jepa_wsm_presentation")
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--seed", type=int, default=20261228)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--train-episodes", type=int, default=64)
    parser.add_argument("--val-episodes", type=int, default=16)
    parser.add_argument("--test-episodes", type=int, default=16)
    parser.add_argument("--horizon", type=int, default=48)
    parser.add_argument("--max-horizons", type=int, default=4)
    parser.add_argument("--observation-noise", type=float, default=0.025)
    parser.add_argument("--dropout-probability", type=float, default=0.04)
    parser.add_argument("--latent-dim", type=int, default=32)
    parser.add_argument("--memory-dim", type=int, default=64)
    parser.add_argument("--width", type=int, default=96)
    parser.add_argument("--ema-tau", type=float, default=0.02)
    parser.add_argument("--learning-rate", type=float, default=2e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--grad-clip", type=float, default=1.0)
    return parser


if __name__ == "__main__":
    args = build_parser().parse_args()
    result = run(args)
    print(json.dumps({
        "model_version": result["model_version"],
        "evidence_class": result["evidence_class"],
        "test_metrics": result["test_metrics"],
        "test_persistence_baseline": result["test_persistence_baseline"],
        "action_ablation": result["action_ablation"],
        "candidate_rollout_sensitivity": result["candidate_rollout_sensitivity"],
        "checkpoint_sha256": result["checkpoint_sha256"],
    }, indent=2))
