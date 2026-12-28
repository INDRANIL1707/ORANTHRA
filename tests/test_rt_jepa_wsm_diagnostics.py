from __future__ import annotations

import pytest
torch = pytest.importorskip("torch")

from oranthra.rt_jepa_wsm.diagnostics import latent_geometry_report


def test_random_multidimensional_latent_has_measurable_geometry():
    generator = torch.Generator().manual_seed(101)
    values = torch.randn(16, 12, 8, generator=generator)
    report = latent_geometry_report(values)
    assert report["status"] == "measurable"
    assert report["sample_count"] == 192
    assert report["latent_dim"] == 8
    assert report["active_dimension_fraction"] == 1.0
    assert report["effective_rank"] > 4.0
    assert 0.5 < report["normalized_effective_rank"] <= 1.0


def test_constant_representation_is_flagged_as_collapsed():
    values = torch.ones(8, 6, 12)
    report = latent_geometry_report(values)
    assert report["status"] == "collapsed"
    assert report["active_dimension_fraction"] == 0.0
    assert report["effective_rank"] == 0.0
    assert report["rank_relative_1e6"] == 0


def test_rank_one_representation_exposes_low_effective_rank():
    generator = torch.Generator().manual_seed(102)
    scalar = torch.randn(10, 5, 1, generator=generator)
    values = scalar.expand(-1, -1, 8).clone()
    report = latent_geometry_report(values)
    assert report["active_dimension_fraction"] == 1.0
    assert report["effective_rank"] == pytest.approx(1.0, rel=1e-5)
    assert report["normalized_effective_rank"] == pytest.approx(1.0 / 8, rel=1e-5)
    assert report["status"] == "collapsed"


def test_valid_mask_excludes_unobserved_rows():
    generator = torch.Generator().manual_seed(103)
    values = torch.randn(4, 5, 6, generator=generator)
    mask = torch.zeros(4, 5, dtype=torch.bool)
    mask[0, 0] = True
    mask[1, 1] = True
    report = latent_geometry_report(values, mask)
    assert report["sample_count"] == 2


def test_insufficient_valid_samples_are_not_misreported_as_zero_variance():
    values = torch.randn(4, 5, 6)
    mask = torch.zeros(4, 5, dtype=torch.bool)
    mask[0, 0] = True
    report = latent_geometry_report(values, mask)
    assert report["status"] == "insufficient_samples"
    assert report["sample_count"] == 1


def test_nonfinite_values_and_bad_masks_are_rejected():
    values = torch.randn(4, 5, 6)
    values[0, 0, 0] = float("nan")
    with pytest.raises(ValueError, match="finite"):
        latent_geometry_report(values)
    with pytest.raises(ValueError, match="shape"):
        latent_geometry_report(torch.randn(4, 5, 6), torch.ones(4, dtype=torch.bool))
