# ORANTHRA White Paper — Figure Source Directory

This directory stores editable figure sources for the master white paper.

## Rules

1. Source files are canonical; exported SVG/PDF/PNG files are generated artifacts.
2. Every figure uses the stable ID in the figure register.
3. Mermaid sources use the .mmd extension; plots use Python plus machine-readable data; CAD views identify exact CAD source and configuration.
4. Every figure states whether it is conceptual, architectural, simulated, bench-measured or a photograph.
5. Result plots must be generated from versioned input data. Never type measured-looking values into a plotting script by hand.
6. Concept diagrams may show proposed paths, but use dashed edges and a clear legend.
7. Product/hardware photographs identify prototype and date. AI-generated imagery, if used at all, is labelled concept art and cannot be evidence.
8. Do not embed participant-identifiable data, credentials, private addresses or restricted technical material in public figure exports.

## Rendering

Render Mermaid sources to SVG using a pinned Mermaid CLI version in the paper build environment. Record tool version and command in the build manifest. Inspect SVG text, line crossings, font substitution, clipping, scaling and legibility at final print size.

Plots use a pinned Python environment and scripts. Each plot script records input dataset IDs/hashes, analysis version, units, sample size and uncertainty method.

## Initial figure sources

- FIG-002: human–environment–device–compute interaction loop.
- FIG-003: interaction lifecycle and authority boundary.
- FIG-004: four physical deployment domains.
- FIG-006: integrated logical architecture and local deterministic path.
- FIG-007: sensor event-time and evidence pipeline.
- FIG-010: ODE/OIS optical function split.
- FIG-020: safety and independent source-disable boundary.

All seven sources are first-pass conceptual architecture diagrams. Their solid connectors describe intended logical relationships, not proof that the complete paths are implemented or integrated. Each exported figure must carry the caption status CONCEPTUAL / ARCHITECTURE PROPOSAL until individual edges are checked against implementation evidence. Cross-review them against current branch-specific interface contracts before presenting as final figures.
