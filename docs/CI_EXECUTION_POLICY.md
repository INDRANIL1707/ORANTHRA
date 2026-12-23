# CI execution policy — ORANTHRA

**Purpose:** prevent duplicate hosted-runner demand while retaining component-level and full-system test coverage.

## Validation tiers

### Tier 1 — pull-request smoke

- The canonical integrated workflow runs the complete Python test suite on Python 3.12 for PRs targeting `main` when source, tests, schemas, notebooks, scripts, requirements or workflow definitions change.
- The hardware product workflow runs one CPU-only scenario/contract job for product and hardware paths on PRs targeting `main`.
- Superseded runs for the same PR/ref are cancelled through concurrency groups.

### Tier 2 — compatibility matrix

The integrated workflow exposes `workflow_dispatch` for the Python 3.10, 3.11, 3.12 and 3.13 matrix. Run this deliberately after the PR smoke has succeeded and before accepting a release candidate. The matrix caps parallel jobs at two to avoid burst allocation.

### Tier 3 — component isolation

AIE, GIE/CIE, SIE/OIS, ODE, IIPE/NIRA, CFR/KSOI, RDC/INT and historical joined-integration workflows remain available on their dedicated feature-branch push triggers and through manual `workflow_dispatch`. They no longer all launch on every pull request. The consolidated integrated workflow already exercises the shared tree.

## Why this is necessary

The prior arrangement had an unrestricted `pull_request:` trigger in eight node/integration workflows, each with four Python matrix jobs. A single umbrella PR therefore requested 32 component/integration jobs, in addition to the four-job v0.20 full-conformance matrix. Hardware product CI could also trigger on both branch pushes and PR events for the same commit.

This duplication did not itself explain jobs that failed before a runner was allocated, but it magnified consumption and provisioning pressure and made red checks difficult to interpret.

## Evidence classification

- A job with a real runner ID and recorded steps has executed; its test result can be assessed.
- A failed job with `runner_id=0`, blank runner name and `steps=[]` has not reached workflow commands. Treat this as runner allocation/startup failure, not as a Python test failure.
- No new test pass is claimed merely because a workflow definition or YAML file validates.

## Incident dependency

The Actions runner-allocation incident is tracked in GitHub issue #24. Current private-repository billing/usage and budget state must be checked in the account's Billing & Licensing UI. This repository workflow policy does not change account billing, payment method, included compute allowance or a hard-stop budget.
