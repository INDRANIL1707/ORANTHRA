# ORANTHRA HAA Agentic Engineering Workflow

## Objective and source of truth

Use parallel agents for bounded research, simulation, verification and review while retaining one architecture owner and one canonical register. The repository is canonical: master architecture, requirements, interface-control register, decisions, evidence ledger, experiment protocol and source/configuration files. Notion is the programme index/decision memory, not a second source repository. The NEXUS repository is predecessor software/runtime research; do not copy its code into this physical hardware tree. RDC/ARC is a separate computational-substrate programme.

## Ownership

| Role | Work package | Owns | Must not change unilaterally |
|---|---|---|---|
| Chief hardware architect | HAA-ARCH | Node/domain boundaries, ADRs, requirements | Specialist optical/analog/protocol parameters |
| Optical systems scientist | OPT-01/02 | Ray/EM models, waveguide, pupil expansion, calibration | NAE/OCSF/IPP ABI |
| Neural/BCI engineer | NEU-01/BCI-02 | Electrode/AFE, sample integrity, calibration and BCI protocol | Optical/IPP/OCSF contract |
| Connectivity/embedded engineer | OCSF | Buses, clock mapping, envelope, drivers, recovery | Optical material/BCI hypothesis |
| IPP microarchitect | IPP | Stream descriptors, DMA, buffers, scheduler, RTL/FPGA | BCI semantic meaning and optical safety |
| Verification/statistics engineer | V&V | Tests, statistics, uncertainty, failure injection | Held-out test data/thresholds after preregistration |
| Evidence/white-paper editor | PAPER | Provenance, citations, maturity labels | Converting proposals to demonstrated results |
| Integration/red-team engineer | SYS-INT | Cross-node interface conflicts and fault analysis | Shared ABI without approval |
| Visualization/CAD engineer | CAD/VIS | Parametric model, exploded view, coordinates | Claiming render as fit/optical/thermal proof |

## Agent task contract

Every assignment states exact revision/interface versions, one bounded hypothesis, upstream/downstream dependencies, source provenance, output file paths, tool/license constraints, test criteria, assumptions and refutation condition. Every return includes STATUS (VERIFIED/DERIVED/PROPOSED/HYPOTHESIS/OPEN), methods, data/config hashes, test result, failure cases, interface impact and change summary.

## Execution protocol

A. Read README, master architecture, decisions, requirement and interface registers before writing. Search before adding files.  
B. Work on a named branch/worktree; one owner per shared file. Shared schemas/decisions require architect review.  
C. Work with discipline-specific tools; distinguish analytical model from bench measurement.  
D. Verify with unit/property tests, independent numerical check, conformance tests and red-team review. Do not report an unexecuted test.  
E. Submit concise delta report; resolve interface conflicts before merge.  
F. Release: update changelog, evidence ledger, requirements/ICD, commit hash and paper only from released evidence.

## Conflict rules

- Incompatible bus/clock/field proposals stop integration; raise an interface-change request.
- ADR conflicts require comparison and proposed ADR revision; never silently overwrite.
- Missing evidence stays OPEN; do not fill it with plausible values.
- Restrictive data/simulator licenses must be cleared before reuse.
- Null results are preserved and hypotheses updated, not hidden.

Role-specific prompts are stored in docs/agentic/prompts. One prompt per bounded work package; no single agent is asked to redesign the whole stack.
