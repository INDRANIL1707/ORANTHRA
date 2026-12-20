# ORANTHRA

## ODE grating feasibility screen

The `agentic/v0.15.0-ode-grating-feasibility` branch adds a scalar grating equation and wavelength/period/angle sweep with propagation, TIR eligibility and angular-dispersion sensitivity outputs. It deliberately does not claim efficiency, MTF, eye-box or full wave-optics results. See `docs/40_ODE_GRATING_FEASIBILITY.md` and the synthetic notebook/CSV fixture.

The next ODE stage now includes a versioned optical-input manifest and a strict external wave-optics result validator. The manifest is not yet tied to a real solver version; the comparison harness enforces manifest hashes, solver provenance, complete wavelength/order/channel coverage and energy conservation before comparing propagation/angle output with the scalar screen.
