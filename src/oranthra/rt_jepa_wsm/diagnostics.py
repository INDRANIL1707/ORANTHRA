"""Representation-geometry diagnostics for RT-JEPA–WSM.

These are training/evaluation diagnostics, not proof of semantic sufficiency.
They quantify variance utilization and covariance spectrum on explicitly
valid representation samples.
"""
from __future__ import annotations

import math
from typing import Any

import torch


def latent_geometry_report(
    representations: torch.Tensor,
    valid_mask: torch.Tensor | None = None,
    *,
    variance_threshold: float = 1e-3,
) -> dict[str, Any]:
    """Summarize representation variance, covariance spectrum and effective rank.

    Args:
        representations: tensor shaped [..., D], e.g. [B,T,D].
        valid_mask: optional boolean mask shaped representations.shape[:-1].
        variance_threshold: minimum per-dimension standard deviation counted active.

    A report marked insufficient_samples or collapsed is a diagnostic warning,
    not an automatic model rejection. Interpret it with task information tests
    and matched baselines.
    """
    if not isinstance(representations, torch.Tensor) or representations.ndim < 2:
        raise ValueError("representations must be a tensor shaped [..., D]")
    if representations.shape[-1] < 1:
        raise ValueError("latent dimension must be positive")
    if isinstance(variance_threshold, bool) or not math.isfinite(float(variance_threshold)) or variance_threshold < 0:
        raise ValueError("variance_threshold must be finite and non-negative")

    values = representations.detach().reshape(-1, representations.shape[-1]).to(dtype=torch.float64)
    if not torch.isfinite(values).all():
        raise ValueError("representations must be finite")
    if valid_mask is not None:
        if not isinstance(valid_mask, torch.Tensor) or valid_mask.dtype != torch.bool:
            raise ValueError("valid_mask must be a boolean tensor")
        if tuple(valid_mask.shape) != tuple(representations.shape[:-1]):
            raise ValueError("valid_mask shape must match representation leading dimensions")
        mask = valid_mask.detach().reshape(-1).to(device=values.device)
        values = values[mask]

    sample_count, latent_dim = values.shape
    if sample_count < 2:
        return {
            "status": "insufficient_samples",
            "sample_count": int(sample_count),
            "latent_dim": int(latent_dim),
            "active_dimension_fraction": 0.0,
            "effective_rank": 0.0,
            "normalized_effective_rank": 0.0,
            "rank_relative_1e6": 0,
            "mean_std": None,
            "min_std": None,
            "max_std": None,
        }

    centered = values - values.mean(dim=0, keepdim=True)
    standard_deviation = centered.square().mean(dim=0).sqrt()
    active = standard_deviation > float(variance_threshold)
    covariance = centered.T @ centered / float(sample_count - 1)
    eigenvalues = torch.linalg.eigvalsh(covariance).clamp_min(0.0)
    total_variance = eigenvalues.sum()
    if float(total_variance.item()) <= 0.0:
        effective_rank = 0.0
        relative_rank = 0
    else:
        probabilities = eigenvalues / total_variance
        nonzero = probabilities > 0
        entropy = -(probabilities[nonzero] * torch.log(probabilities[nonzero])).sum()
        effective_rank = float(torch.exp(entropy).item())
        relative_rank = int((eigenvalues > eigenvalues.max() * 1e-6).sum().item())

    active_fraction = float(active.to(torch.float64).mean().item())
    status = "collapsed" if active_fraction == 0.0 or effective_rank <= 1.05 else "measurable"
    return {
        "status": status,
        "sample_count": int(sample_count),
        "latent_dim": int(latent_dim),
        "active_dimension_fraction": active_fraction,
        "effective_rank": effective_rank,
        "normalized_effective_rank": effective_rank / float(latent_dim),
        "rank_relative_1e6": relative_rank,
        "mean_std": float(standard_deviation.mean().item()),
        "min_std": float(standard_deviation.min().item()),
        "max_std": float(standard_deviation.max().item()),
    }


__all__ = ["latent_geometry_report"]
