# ORANTHRA v0.20 — architecture, research and engineering index

## System architecture
- docs/45_ORANTHRA_SYSTEM_ARCHITECTURE_v0.20.md — RHWCC, system planes, six-component state and boundaries.
- docs/46_NEURAL_SOMATIC_RECONSTRUCTION_ARCHITECTURE_v0.20.md — NIRA, receiver chain, models, datasets and metrics.
- docs/47_OPTICAL_SPATIAL_PERCEPTUAL_SYSTEMS_v0.20.md — optical candidate families and spatial services.
- docs/48_FEDERATED_OS_CONNECTIVITY_AND_RUNTIME_v0.20.md — federated semantic OS, Task Capsule and transport.
- docs/49_PRODUCT_ECOSYSTEM_AND_BUSINESS_ARCHITECTURE_v0.20.md — product families, novel hypotheses and commercial gates.
- docs/54_SOMATIC_NODE_AND_NEURAL_RECEIVER_MICROARCHITECTURE_v0.20.md — physical sensor node, EEG receiver and power/transport.

## Research evidence
- docs/50_DATASET_REPOSITORY_AND_PAPER_ATLAS_v0.20.md
- datasets/catalog_v0.20.json
- datasets/README.md
- docs/51_RESEARCH_PAPER_AND_EXPERIMENT_PROGRAM_v0.20.md
- papers/P01–P04 draft files

## Working contracts
- src/oranthra/coupling.py — immutable evidence, provisional hypotheses, coupling ledger, interaction compiler and Task Capsule reference.
- src/oranthra/sensing.py — active-transduction reference policy.
- schemas/ — versioned evidence, hypothesis, somatic sample and Task Capsule schemas.
- notebooks/11 and 12 — synthetic interaction/compiler smoke and dataset registry audit.
- tests/ — unit, boundary and notebook tests.

## Agent workflows
- prompts/01_PAPER_RESEARCH_AGENT.md
- prompts/02_REPO_ENGINEERING_AGENT.md
- prompts/03_DATASET_EXPERIMENT_AGENT.md
- prompts/04_SYSTEM_INTEGRATION_REDTEAM_AGENT.md
- prompts/05_RECURSIVE_ORCHESTRATOR_AGENT.md

## Validation
Run from repository root:
    python -m compileall -q src tests
    PYTHONPATH=src python -m pytest -q

v0.20 is additive. It does not claim trained NIRA/IIPE models, live hardware, a new OS kernel or a new compute substrate.
