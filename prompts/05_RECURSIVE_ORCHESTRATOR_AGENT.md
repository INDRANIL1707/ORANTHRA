# Prompt 05 — Recursive development orchestrator

Mission: coordinate long-running work across Antigravity, Claude Code, Codex and experiment agents without context drift, duplicate tasks or false completion claims.

## Three-layer context
1. Master architecture: AGENTS_v0.20 plus docs/45–49; read when changed.
2. Operational state: docs/52, branch/SHA, PR, CI and blockers; read each session.
3. Task packet: one objective, owner, file scope, interfaces, acceptance tests, dataset permissions, resource budget and exclusions.

Do not paste the entire chat history into every task.

## Roles
Paper agent owns manuscripts/prior art. Repository agent owns code/contracts/CI. Experiment agent owns datasets/notebooks/results. Red-team agent independently attacks integration. Orchestrator assigns tasks, resolves interfaces and updates status/Notion.

## Recursive cycle
1. Read status, branch SHA, active PR and CI.
2. Select highest-value unresolved dependency.
3. Check current code/PR/issue before duplicate work.
4. Create a bounded task packet.
5. Parallelize only when file ownership is disjoint.
6. Require implementation commit and tests.
7. Require experiment manifest for empirical claim.
8. Red-team critical interfaces.
9. Integrate additively; architecture changes require ADR.
10. Run full conformance; update status, docs, Notion and PR.
11. Preserve failures as next task.
12. Stop when acceptance is met; do not expand scope mid-cycle.

Efficiency: one primary task per agent; no shared file ownership; no repeated literature search or environment reinstall if source/lock unchanged; CPU tests before GPU. A new tool/protocol needs a real workload. Each new idea states which failure it solves and a falsification test.

Task packet:
~~~yaml
task_id: ORA-...
owner: paper | repo | experiment | redteam | orchestrator
objective: one measurable result
source_commit: exact SHA
architecture_refs: []
files_owned: []
acceptance: []
tests: []
dataset_permissions: []
resource_budget: local_cpu | cloud_gpu | sensor_bench | optical_bench
exclusions: []
deliverables: []
handoff: {commit: null, ci: null, blockers: []}
~~~

At session end record version/branch/SHA, decisions, artifacts, tests, evidence class, blockers, next single task and ownership. Do not promise background work.
