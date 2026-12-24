from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"models"))
import numpy as np
import pytest
from fourier_optics import angular_spectrum_propagate, airy_first_zero_radius_m, circular_pupil_field, focal_plane_psf_mtf, incoherent_cutoff_frequency_cycles_per_m

def test_pupil_support_and_obscuration():
    field,x,y=circular_pupil_field(128,10e-6,550e-9,.8e-3,obscuration_ratio=.2)
    assert field.shape==(128,128) and field[64,64]==0 and field[64,84]!=0

def test_angular_spectrum_zero_distance_identity():
    rng=np.random.default_rng(17); field=rng.normal(size=(48,64))+1j*rng.normal(size=(48,64))
    assert np.allclose(angular_spectrum_propagate(field,4e-6,532e-9,0),field,atol=1e-12)

def test_plane_wave_phase():
    wl,z=532e-9,.01; out=angular_spectrum_propagate(np.ones((32,32)),5e-6,wl,z)
    assert np.allclose(out,np.exp(1j*2*np.pi*z/wl),atol=1e-10)

def test_psf_mtf_normalization():
    pupil,_,_=circular_pupil_field(256,7.5e-6,550e-9,3e-3)
    result=focal_plane_psf_mtf(pupil,7.5e-6,550e-9,18e-3,padding_factor=4)
    assert result["psf"].sum()==pytest.approx(1,abs=1e-10)
    assert result["mtf"][result["mtf"].shape[0]//2,result["mtf"].shape[1]//2]==pytest.approx(1)

def test_airy_and_cutoff():
    assert airy_first_zero_radius_m(550e-9,18e-3,3e-3)==pytest.approx(4.026e-6,rel=2e-3)
    assert incoherent_cutoff_frequency_cycles_per_m(550e-9,18e-3,3e-3)==pytest.approx(3e-3/(550e-9*18e-3))

def test_invalid_inputs():
    with pytest.raises(ValueError): circular_pupil_field(12,1e-6,500e-9,1e-3)
    with pytest.raises(ValueError): angular_spectrum_propagate(np.ones((8,8)),1e-6,500e-9,-.1)
    with pytest.raises(ValueError): focal_plane_psf_mtf(np.zeros((16,16)),1e-6,500e-9,.01)
