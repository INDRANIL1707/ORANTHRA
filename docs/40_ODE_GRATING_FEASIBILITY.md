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


## Wave-optics input manifest and comparison interface
The versioned `optics/input_manifest_v1.json` now makes the missing physical inputs explicit: dispersion samples for all materials, layer stack, grating profile/depth/duty cycle, incidence geometry, polarization, requested orders, aperture dimensions and solver convergence/energy tolerances. Its solver version is deliberately null because no RCWA/coupled-wave engine has been run; do not treat the bootstrap values as a selected or validated optical design.

`optics_manifest.py` validates the input and computes a canonical SHA-256. Scalar screening cases can be derived from the same material-dispersion table. The external-result validator requires a pinned solver name/version, exact manifest digest, a complete wavelength × diffraction-order × reflection/transmission grid, angle propagation semantics, and an energy-conservation sum no greater than one plus tolerance. It reports the scalar-vs-solver propagation/angle comparison while treating solver efficiency as external-only data; the scalar model does not predict efficiency.

Synthetic unit-test rows only exercise the adapter contract and are explicitly not RCWA results. A true comparison remains open until an installed, versioned solver produces real results for this manifest and convergence is demonstrated by increasing Fourier harmonics and tightening tolerances.
