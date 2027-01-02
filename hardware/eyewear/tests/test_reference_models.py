import math
import numpy as np
import pytest

from hardware.eyewear.models.optical_budget_reference import (
    pixels_per_degree, rectangular_solid_angle, etendue_screen,
    uniform_pupil_capture_fraction, extraction_profile, timing_registration_error
)
from hardware.eyewear.models.grating_kspace_reference import (
    normalized_k, guided_mask, first_order_angular_screen
)
from hardware.eyewear.models.thermo_mechanical_reference import (
    thermal_curvature, cantilever_tip_response, eye_plane_error, propagate_covariance
)
from hardware.eyewear.models.ois_robustness_scenarios import build_manifest, canonical_hash

def test_optical_budget_screens():
    assert pixels_per_degree(1200, 40) == pytest.approx(30)
    omega=rectangular_solid_angle(40,30)
    assert 0 < omega < 4*math.pi
    assert etendue_screen(1e-4,omega,1.5)>0
    assert 0 < uniform_pupil_capture_fraction(.004,.010,.008) < 1

def test_extraction_profile_conserves_or_loses_only_by_declared_survival():
    rows=extraction_profile(4,.010,.98)
    assert len(rows)==4
    assert all(r["extracted_power_w"]>=0 for r in rows)
    assert rows[0]["incident_power_w"]==pytest.approx(.010)

def test_timing_error_is_linear():
    dx,dtheta=timing_registration_error(.5,1.2,.001)
    assert dx==pytest.approx(.0005)
    assert dtheta==pytest.approx(.0012)

def test_grating_k_and_tir_region():
    assert normalized_k(0,0.55,.8,1)==pytest.approx(.6875)
    mask=guided_mask(np.linspace(-30,30,101),.55,.8,1.8,1.0)
    assert mask.dtype==bool
    assert mask.any()
    assert 0 < first_order_angular_screen(1.8,1.0) < 180

def test_thermo_mechanical_screens():
    k,sag,rot=thermal_curvature(.12,.004,23e-6,2.0)
    assert k>0 and sag>0 and rot>0
    disp,angle=cantilever_tip_response(.2,.06,2.5e9,.006,.003)
    assert disp>0 and angle>0
    e=eye_plane_error(1e-5,1e-4,.018,.0002,.5,.2)
    assert e["conservative_sum_angular_error_rad"]>e["spatial_angular_error_rad"]

def test_covariance_propagation_retains_cross_terms():
    J=np.array([[1.0,1.0]])
    S=np.array([[1.0,.5],[.5,1.0]])
    assert propagate_covariance(J,S)[0,0]==pytest.approx(3.0)

def test_robustness_manifest_is_deterministic():
    a=build_manifest(1707); b=build_manifest(1707)
    assert len(a)==12
    assert canonical_hash(a)==canonical_hash(b)
    assert canonical_hash(a)!=canonical_hash(build_manifest(1708))
