# ORANTHRA White Paper Dataset Registry

This directory contains dataset manifests and datasheets used by the master white paper and its supporting experiments.

## Rules

- No dataset is considered selected merely because it is listed as a candidate.
- Each active dataset must have one manifest conforming to the white-paper dataset manifest schema.
- The manifest records source, exact version, access date, source hash, license review, modality/channel metadata, time semantics, preprocessing, split policy, privacy and limitations.
- Every derived dataset identifies its parent dataset IDs and transformation code.
- Human-subject data requires the appropriate consent/ethics and data-governance process before capture or publication.
- Restricted or large raw datasets remain in approved storage; the repository carries metadata, stable identifiers, hashes and access instructions.
- Dataset splits must match the generalization claim and be audited for participant/session/sequence overlap and preprocessing leakage.
- Synthetic and reference-fixture data must never be described as real-user or physical measurements.

## Current state

The registry is initialized but this paper branch does not yet approve a dataset for publication use. Existing spatial and neural research branches contain candidate sources and validation work; their exact version, license, split and reproducibility status must be verified before they are cited as evidence.

## Required per-dataset files

- dataset manifest JSON;
- human-readable datasheet;
- license/terms review;
- split manifest and overlap audit where applicable;
- references to experiments, plots and paper claims.
