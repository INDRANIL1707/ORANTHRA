# ADR-0006: Virtual-engine authority is per-state and per-experiment

- Status: Proposed; owner decision required
- Date: 2026-12-22

## Decision proposal

OpenUSD is the composition/exchange representation, not a physics solver. Blender supplies asset preparation, rendering and geometric/visual checks. Isaac Lab/Isaac Sim supplies selected robotics/task simulation using a pinned compatible backend. Other engine instances may be used for comparative rendering or physics, but the manifest states the authoritative engine/backend for each output quantity in a given experiment.

Each scene, task and replay record pins: source revision/hash; asset/scene hash; units and frame conventions; engine version; solver/backend and timestep/substep settings; contact/friction model where applicable; random seeds; sensor model and noise; rendering settings; timebase; and output hashes. Different solvers are not assumed numerically equivalent. Compare them using explicit tolerance and an observed bench target when available.

## Consequences

A scene that looks right is not a validated digital twin. A render is not optical metrology; a robotics physics simulator is not a model of the neural analogue front end; a USD stage does not imply a compatible production solver is installed. v0.5 provides source and contracts only for external engines which were not installed in the authoring runtime.
