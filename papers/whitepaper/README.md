# ORANTHRA White Paper Workspace

This directory is the canonical home for the ORANTHRA master technical white paper and its evidence-production process.

## Canonical documents

1. Master outline: ORANTHRA Master Technical White Paper Outline v0.1.
2. Authoring standard: technical depth, equations, figures, tables, tests, datasets, citation and release rules.
3. Chapter authoring briefs: chapter-specific questions, required content, figures, tables and falsifiers.
4. Figure/dataset/test/claim register: stable artifact IDs, planned figures and experiment/data standards.
5. Owner decisions: open questions that require product-owner input.
6. Product and repository roadmap: full development path toward 2028–29.
7. Source map and agent assignments: branch/PR provenance and specialist ownership.

## Production folders

- authoring/: editorial and chapter instructions.
- figures/source/: editable Mermaid architecture/interaction diagrams.
- figures/FIGURE_MANIFEST_v0.1.csv: stable figure IDs, status, ownership and review state.
- figures/FIGURE_PREVIEW.md: GitHub-rendered first-pass architecture diagrams.
- evidence/: result manifests and experiment records will be referenced here or in the central evidence tree.
- appendices/: detailed engineering appendices will be added as chapter drafts mature.
- datasets/registry/: dataset manifests, datasheets, licenses and split audits.
- experiments/whitepaper/: protocols, result reports and reproducibility records.
- schemas/: machine-readable dataset and experiment-result manifests.

## Build and release

See BUILD_AND_RELEASE_STANDARD_v0.1.md for the proposed LaTeX/PDF production pipeline, figure rendering, citation checks and public/internal release gates.

## Current paper maturity

The outline and production system are established. The initial Mermaid diagrams are first architecture drafts and require technical review. There is no claim that the master manuscript is complete, that diagrams have been independently reviewed, or that physical measurement figures exist.

## Working rules

- Keep this branch separate from main until reviewed.
- Cite exact source branch and commit for unmerged work.
- Mark all claims by evidence maturity.
- Never invent datasets, images, test results, users or optical measurements.
- Build one coherent manuscript; do not concatenate source papers.
- Keep the white paper focused on ORANTHRA's human–computer product.
