# ORANTHRA v0.20 agent operating contract

## Mission
Build a reciprocal human–world–compute platform, not an eyewear-only or BCI-only product. Keep eyewear, optical engine, neural/BCI, somatic/neuromotor, optical/ocular, spatial, voice, gesture, conventional input, environment-native capabilities, federated OS and future compute backends in scope. RDC remains a separate foundational computational-architecture programme.

## Canonical context
Read this file, docs/45 through docs/49, docs/52, the active task packet and current branch/CI. Read docs/54 for sensor/receiver work; docs/50/51 for datasets and papers. Do not paste historical chat into every agent context.

## Invariants
- signal != observation != intent != instruction != authorized action != execution receipt.
- Evidence is immutable and provenance carrying; hypotheses are provisional and revision-aware.
- NIRA reconstructs; IIPE fuses/predicts; Interaction Compiler selects communication; CFR authorizes.
- EEG, sEMG, FMG, MMG, ultrasound, optomyography, gaze and IMU have distinct physical forward models.
- Optical presentation, ocular sensing, spatial perception and interaction compilation are separate contracts.
- Data, control, event-time and trust planes are distinct.
- Existing OS compatibility first; no new kernel absent measurable need.
- Devices and environments beyond eyewear are first-class.
- RDC backend claims require equivalent workloads and full-system cost measurements.

## Role separation
Paper agent: prompts/01, literature, equations and manuscripts; no code changes.
Repository agent: prompts/02, runtime/contracts/tests/CI.
Dataset/experiment agent: prompts/03, datasets/notebooks/GPU results.
Red-team: prompts/04, independent integration review.
Orchestrator: prompts/05, bounded tasks and consistency.
One owner per file; no concurrent edits to same path.

## Mandatory workflow
Inspect branch/SHA/tree and recent commits; read current status and one relevant architecture file; define one bounded acceptance-tested task; reuse existing APIs; write tests; implement smallest additive change; run compile, targeted/full tests, schema and notebook checks; record evidence class; update status/changelog; hand off exact commit, test and CI state.

## Toolchain
Python/NumPy/Pytest for reference contracts; PyTorch for model research; MNE/Braindecode/MOABB/BrainFlow for electrophysiology; LSL/XDF for lab synchronization; C++/Rust only for measured native requirements; IPython/Colab/Kaggle for GPU experiments; RCWA/FDTD/CGH for optics; CMake/Cargo for native work; GitHub Actions for CI. Large datasets/checkpoints stay outside Git.

## Data and safety
Unknown license blocks ingestion. Non-commercial terms block commercial model training absent separate rights. Require consent, retention/deletion and bystander policies. Model confidence cannot grant permission. Stale/conflicting/low-quality evidence abstains. Optical safety interlocks are independent of learned presentation. No physical actuator, laser or robot is driven from research notebooks without approved interlocks.

## Done
Fresh checkout reproduces; normal/boundary/invalid/timing/failure tests exist; CI passes or exact blocker reported; documents and evidence updated; no unsupported novelty/performance/clinical claim.
