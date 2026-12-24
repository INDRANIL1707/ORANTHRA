"""Scalar Fourier optics for ORANTHRA: monochromatic scalar fields only."""
from __future__ import annotations
import math
import numpy as np


def _pos(value,name):
    value=float(value)
    if not math.isfinite(value) or value<=0: raise ValueError(f"{name} must be finite and >0")
    return value


def circular_pupil_field(samples,sample_pitch_m,wavelength_m,diameter_m,*,amplitude=1.0,obscuration_ratio=0.0,opd_m=None):
    if isinstance(samples,bool) or int(samples)!=samples or samples<16: raise ValueError("samples must be integer >=16")
    dx=_pos(sample_pitch_m,"sample_pitch_m"); wavelength=_pos(wavelength_m,"wavelength_m"); diameter=_pos(diameter_m,"diameter_m")
    amp=float(amplitude); obsc=float(obscuration_ratio)
    if not math.isfinite(amp) or amp<0 or not math.isfinite(obsc) or not 0<=obsc<1: raise ValueError("invalid amplitude/obscuration")
    x=(np.arange(int(samples))-int(samples)//2)*dx
    xx,yy=np.meshgrid(x,x,indexing="xy"); r=np.hypot(xx,yy); outer=diameter/2
    field=((r<=outer)&(r>=outer*obsc)).astype(np.complex128)*amp
    if opd_m is not None:
        opd=np.asarray(opd_m,dtype=float)
        if opd.shape!=field.shape or not np.all(np.isfinite(opd)): raise ValueError("OPD must be finite and match pupil grid")
        field*=np.exp(1j*2*np.pi*opd/wavelength)
    return field,x,x.copy()


def angular_spectrum_propagate(field,sample_pitch_m,wavelength_m,distance_m,*,refractive_index=1.0,evanescent="decay"):
    u=np.asarray(field,dtype=np.complex128)
    if u.ndim!=2 or min(u.shape)<2 or not np.all(np.isfinite(u)): raise ValueError("field must be finite 2D")
    dx=_pos(sample_pitch_m,"sample_pitch_m"); wl=_pos(wavelength_m,"wavelength_m"); n=_pos(refractive_index,"refractive_index")
    z=float(distance_m)
    if not math.isfinite(z) or z<0: raise ValueError("distance must be finite and non-negative")
    if evanescent not in {"decay","discard"}: raise ValueError("evanescent must be decay or discard")
    ny,nx=u.shape; fx=np.fft.fftfreq(nx,d=dx); fy=np.fft.fftfreq(ny,d=dx)
    fxx,fyy=np.meshgrid(fx,fy,indexing="xy"); k=2*np.pi*n/wl; kz2=k*k-(2*np.pi*fxx)**2-(2*np.pi*fyy)**2
    if evanescent=="discard":
        propagating=kz2>=0; kz=np.sqrt(np.maximum(kz2,0)); transfer=np.exp(1j*kz*z)*propagating
    else:
        kz=np.sqrt(kz2.astype(np.complex128)); transfer=np.exp(1j*kz*z)
    return np.fft.ifft2(np.fft.fft2(u)*transfer)


def focal_plane_psf_mtf(pupil_field,sample_pitch_m,wavelength_m,focal_length_m,*,padding_factor=4):
    pupil=np.asarray(pupil_field,dtype=np.complex128)
    if pupil.ndim!=2 or min(pupil.shape)<2 or not np.all(np.isfinite(pupil)): raise ValueError("pupil must be finite 2D")
    dx=_pos(sample_pitch_m,"sample_pitch_m"); wl=_pos(wavelength_m,"wavelength_m"); f=_pos(focal_length_m,"focal_length_m")
    if isinstance(padding_factor,bool) or int(padding_factor)!=padding_factor or padding_factor<1: raise ValueError("padding factor must be positive integer")
    ny,nx=pupil.shape; py,px=ny*int(padding_factor),nx*int(padding_factor)
    padded=np.zeros((py,px),dtype=np.complex128); y0=(py-ny)//2; x0=(px-nx)//2; padded[y0:y0+ny,x0:x0+nx]=pupil
    image_field=np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(padded))); intensity=np.abs(image_field)**2
    energy=float(intensity.sum())
    if not math.isfinite(energy) or energy<=0: raise ValueError("pupil field has zero/invalid energy")
    psf=intensity/energy; dxi=wl*f/(px*dx); dyi=wl*f/(py*dx)
    x=(np.arange(px)-px//2)*dxi; y=(np.arange(py)-py//2)*dyi
    otf=np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(psf))); cy,cx=py//2,px//2; dc=float(abs(otf[cy,cx]))
    mtf=abs(otf)/dc if dc>0 else np.zeros_like(psf)
    fx=np.fft.fftshift(np.fft.fftfreq(px,d=dxi)); fy=np.fft.fftshift(np.fft.fftfreq(py,d=dyi))
    return {"psf":psf,"mtf":mtf,"x_image_m":x,"y_image_m":y,"fx_cycles_per_m":fx,"fy_cycles_per_m":fy,"image_sample_pitch_m":(dxi,dyi),"padding_factor":int(padding_factor),"dc_otf_magnitude":dc}


def airy_first_zero_radius_m(wavelength_m,focal_length_m,pupil_diameter_m):
    return 1.22*_pos(wavelength_m,"wavelength_m")*_pos(focal_length_m,"focal_length_m")/_pos(pupil_diameter_m,"pupil_diameter_m")


def incoherent_cutoff_frequency_cycles_per_m(wavelength_m,focal_length_m,pupil_diameter_m):
    return _pos(pupil_diameter_m,"pupil_diameter_m")/(_pos(wavelength_m,"wavelength_m")*_pos(focal_length_m,"focal_length_m"))
