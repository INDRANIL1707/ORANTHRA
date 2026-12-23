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


## Incident evidence — 23 December 2026

The following exact-run inspection was performed through GitHub's Actions jobs API:

- PR #20 umbrella commit `9d37c4eb208c9c841b8f2914f761c6027acfcc889d3271eb3db9660c5bc6f5cb`: nine workflows, 36 matrix jobs; all 36 reported `runner_id=0`, empty runner name, `steps=[]`, and short failures before setup.
- Hardware co-design run `51133834662`: attempt 1 and attempt 2 each had one job; both had `runner_id=0`, empty runner name and `steps=[]`.
- Job-log downloads returned `BlobNotFound`; there is no test output to diagnose.
- Previously green RDC/INT run `50672494226`: all four Python versions had real runner IDs and completed setup, dependency installation, compilation and test steps.

This proves that the observed red checks did not reach pytest/compile commands. It does not expose the underlying account-level reason. The repository is private, so standard GitHub-hosted runner usage draws from the account's included compute allowance; account-level budgets, payment status, usage exhaustion and storage must be inspected by the repository owner. GitHub's Actions billing/troubleshooting docs explain that private runner compute and artifact/cache storage are billed separately, and a budget may stop metered usage.

At the time of diagnosis, GitHub's public status history did not report a GitHub Actions incident on 22 December 2026. Public status does not rule out an account-scoped provisioning fault.

## Repository fan-out correction — commit 1cd5c207

The old trigger topology could launch eight node/integration workflows × four Python versions plus the four-version full-tree matrix on one umbrella PR (36 jobs). Hardware CI also had overlapping branch-push and PR triggers on the same source branch.

Changes made in commit `1cd5c2079ffc4228b354c6f570e6a1b0febe7ac388110f407e5075989f29b4ce`:

- component workflows no longer trigger on every pull request; they remain available through feature-branch push and manual dispatch;
- the integrated PR gate is one full-tree Python 3.12 smoke job;
- Python 3.10–3.13 compatibility is a deliberate manual matrix with max-parallel 2;
- concurrency groups cancel superseded runs;
- hardware CI is filtered to product paths on PRs targeting main, preventing the same hardware source branch from launching duplicate runs for both PR #21 and PR #22 bases.

The same hardware trigger correction was committed separately to the product branch in commit `2994b71cebfe279d2bf7265766187f663583c4ae16394677ebf73a46e24f5510`.

## Unresolved account-side check

The repository cannot read the owner's private billing dashboard through the connected GitHub API. The owner must inspect:

1. `https://github.com/settings/billing` → Usage → Actions: included compute usage and additional usage.
2. Budgets and alerts: any user/account-level budget with “Stop usage when budget limit reached”.
3. Actions storage: artifacts and cache storage usage/allowance.
4. Payment method / billing hold if usage has exceeded the included allowance.

If usage is within allowance, budgets are not stopping usage and storage is below its allowance, retain the exact run/job IDs and open a GitHub Support case for a runner-allocation failure. Do not attribute this to source tests without a run that has actual steps and logs.

## Next diagnostic sequence

1. Obtain one fresh single-job PR smoke on Python 3.12.
2. Confirm runner ID is non-zero and the job includes "Set up job", checkout, setup-python, install, compile and pytest steps.
3. If the runner still fails before steps, use the account usage/budget evidence and exact run/job IDs for GitHub Support.
4. Only after a real runner executes tests should any pytest failure be treated as a code defect.
5. After smoke passes, run the manual 3.10–3.13 matrix at max parallelism 2.


## PR mergeability repair — 23 December 2026

PR #20 was independently found in GitHub's `mergeable_state=dirty`: main had advanced by one commit to add the HAA-0.2 hardware architecture, while the v0.21 branch had independently edited README.md. GitHub documents that pull_request workflows do not run while a PR has a merge conflict.

The latest main commit was merged into the integration branch with a two-parent merge commit. The complete `hardware/HAA-0.2/` architecture directory and its diagrams, neural/BCI, optical, connectivity, IPP and verification documents were retained. README.md was reconciled to preserve both the main HAA-0.2 hardware release and the v0.19–v0.21 software/runtime integration history.

Verification after merge:
- branch head: `8b528337a2fa04a8467c8b02478e3c3d7d94cfab8924b39ff759b8e4a3198c93`;
- PR #20 `mergeable=true`;
- comparison against main: `ahead_by=76`, `behind_by=0`.

No new test result is implied by mergeability. A fresh single-job PR smoke is still required to establish runner allocation and execute tests.
