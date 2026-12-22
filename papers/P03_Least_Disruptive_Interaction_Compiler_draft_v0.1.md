# Least-Disruptive Sufficient Interaction: An Interaction Compiler for Adaptive Multimodal Computing

**Status:** design/methods draft; no user-study result claimed.

## Abstract

Multimodal environments expose voice, gaze, gesture, haptic, visual and conventional interaction, but users and applications still select a fixed mode. We propose an Interaction Compiler mapping task demand, information density, attention, channel reliability, latency, privacy, interruption and resource constraints into an interaction plan. The plan can present, ask confirmation, defer, gather evidence or do nothing. It never authorizes or executes external operations. A deterministic constrained-selection baseline is specified; later learned policies must beat it on matched tasks. The hypothesis is that adaptive selection reduces task friction and attention disruption without increasing errors, false activations, energy or privacy exposure.

## 1. Formulation

A request describes task ID, information demand, deadline, consequence, attention and hard privacy/interruption limits. A channel describes availability, reliability, information capacity, latency, energy, interruption, privacy, confirmation and usability under occupied attention.

Apply hard feasibility constraints first. Among feasible channels, rank with explicit normalized costs. Hard privacy/deadline violations must not be offset by a favourable scalar score.

For feasible channel c:

J(c|r)=w_R(1-R_c)+w_L L_norm+w_E E_norm+w_I I_c+w_P P_c.

Weights are declared and sensitivity tested. High consequence means ask-confirmation or defer, not execute. CFR remains the authority boundary.

## 2. Evaluation

Compare visual-only, voice-only, haptic-only, fixed multimodal, user-selected modality, deterministic compiler and learned compiler. Measure task success/time, correction count, attention switches, interruption, workload, false activation, privacy exposure, latency, energy and user preference. More modality switches are not themselves a positive outcome.

Falsify if adaptive selection raises cognitive cost or errors without task-level improvement. v0.20 implementation is a deterministic heuristic, not an optimal policy.
