# ORANTHRA White Paper Experiments

This directory holds protocols and result records supporting claims made in the master white paper.

## Before running an experiment

1. Assign an EXP ID.
2. Define the falsifiable question and hypothesis.
3. Link claims and requirements.
4. Define baseline, metric, units, sample size and acceptance rule.
5. Identify code, data, calibration, apparatus and configuration.
6. Review licensing, privacy, consent and safety obligations.
7. Define stopping and failure criteria before examining outcomes.

## After running an experiment

Create an immutable run folder with a machine-readable manifest, raw or referenced data, analysis code, results, report, figures and review record. Do not overwrite previous runs. Preserve failed, negative and inconclusive results.

Use the white-paper experiment-result JSON Schema for machine-readable result records. Each result must point to the exact source commit, run configuration, environment, dataset IDs/hashes, procedure, metric definitions, uncertainty, acceptance decision and limitations.

## Result interpretation

- A software unit test verifies a software behavior under its fixture.
- A simulation verifies behavior of a model under its assumptions.
- A bench measurement characterizes a physical setup and its uncertainty.
- A human study supports claims only within its protocol, sample and population.
- An integrated qualification applies only to the exact tested configuration and operating envelope.

Do not transfer results between these classes.
