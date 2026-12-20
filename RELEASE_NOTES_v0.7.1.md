# ORANTHRA v0.7.1 — optical grating feasibility extension

This patch extends the v0.7.0 engineering baseline with a first-order waveguide grating feasibility model.

## Optical extension

- Signed 1-D grating momentum equation with diffraction-order direction.
- Forward solver distinguishing propagating and non-propagating orders.
- Inverse grating-period calculator.
- In-coupler/out-coupler scan over wavelength and external field angle.
- Core/cladding critical-angle and total-internal-reflection feasibility checks.
- Per-ray failure reasons and aggregate kinematic feasibility fraction.
- Equation-led model note and parameter scan notebook in the local source distribution.

## Interpretation limits

This is a kinematic grating/TIR model only. It does not calculate coupling efficiency, material dispersion, polarization, mode overlap, RCWA/FDTD fields, waveguide loss, pupil expansion, uniformity, MTF, eye-box performance, thermal behavior or eye safety. No physical component or bench result is included.

The broader v0.7.x baseline remains an experimental software/reference implementation. Neural datasets have not been downloaded or trained; IIPE/NIRA are untrained; no production OS/provider, live scheduler, physical ODE/OIS/SIE device or RDC substrate is claimed.
