# ODE grating feasibility and optical trade-study screen — v0.15.0

## Scope
This branch provides a scalar grating-equation screen for wavelength/period/angle feasibility, output-ray propagation and a total-internal-reflection (TIR) guided-angle proxy. It is an early software trade-study primitive, not full wave-optics modelling or an optical design qualification.

## Model
With angles measured from the interface normal and the sign of order defining tangential momentum direction:
`n_out sin(theta_out) = n_in sin(theta_in) + m lambda / period`.
Wavelength and grating period are both expressed in nm. If the right-hand side divided by `n_out` has magnitude greater than one, no real propagating output angle exists for that order. For `n_core > n_cladding`, the critical angle from the normal is `asin(n_cladding/n_core)`; the guided-angle flag reports only whether `abs(theta_out)` exceeds this threshold.

The local angular-dispersion derivative is returned as degrees per nm where it is finite. Near grazing output, the derivative becomes singular and is marked unavailable rather than reported as a trustworthy finite sensitivity.

## Explicitly not modelled
This screen does **not** calculate diffraction efficiency, polarization response, complex-index absorption, surface-profile effects, coupled-wave/RCWA/FDTD fields, multilayer interference, waveguide leakage, field-uniformity, eye-box, MTF or perceived image quality. Those depend on parameters absent from the current inputs (profile, depth, duty cycle, layer stack, complex refractive indices, polarization and aperture geometry). They remain unknown until a suitable wave-optics solver and validated geometry are available.

## Reproducibility
`notebooks/07_ode_grating_feasibility.ipynb` reads `datasets/synthetic_ode_grating_screen.csv` and evaluates a deterministic parameter sweep. All values are illustrative and not a representation of a selected optical stack. `tests/test_optics.py` covers equation consistency, guided-angle proxy, evanescent orders, order sign, invalid parameters, and deterministic sweep order.

## Next engineering step
First establish an optical input manifest: wavelength band, index dispersion, grating period/profile/depth/duty cycle, substrate and cladding stack, input/output angle convention, polarization, aperture and eye-box constraints. Then compare scalar screening against an independently validated RCWA/coupled-wave model. Track model version, input provenance, output units and solver tolerances for each result.
