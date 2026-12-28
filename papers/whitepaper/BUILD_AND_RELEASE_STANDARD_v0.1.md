# ORANTHRA White Paper — Build and Release Standard

**Revision:** 0.1  
**Status:** proposed document production toolchain  
**Scope:** reproducible internal and public PDF releases

## 1. Separation of source and release artifacts

The manuscript is maintained as version-controlled chapter sources, references, figure sources, data manifests and experiment records. The PDF is a build artifact generated from a pinned source revision. Editing should not take place only in a rendered PDF.

Recommended source arrangement:

- papers/whitepaper/: manuscript structure and chapter index;
- papers/whitepaper/chapters/: chapter source files;
- papers/whitepaper/appendices/: detailed technical appendices;
- papers/whitepaper/references/: BibTeX or CSL references and source notes;
- papers/whitepaper/figures/source/: editable architecture/diagram sources;
- papers/whitepaper/figures/generated/: generated vector/raster exports;
- papers/whitepaper/build/: build scripts, metadata and release manifests.

## 2. Provisional document toolchain

Use LaTeX as the provisional typesetting engine because the paper requires mathematical notation, cross-references, bibliographies, tables, appendices and control over technical figure placement. Keep authoring content in Markdown or structured LaTeX chapter files, but generate the release PDF from one canonical build entry point.

Provisional toolchain:
- LaTeX engine: LuaLaTeX or pdfLaTeX, select one and pin it.
- Build orchestration: latexmk.
- Bibliography: BibLaTeX/Biber or BibTeX, select one and use consistently.
- Equations/units: amsmath, mathtools and siunitx.
- Cross references: cleveref.
- Vector figures: SVG sources rendered to PDF/SVG with pinned versions.
- Plots: Python/Matplotlib with pinned dependencies and input manifests.
- Tables: source data in CSV/JSON and generated tables where practical.

Do not mix multiple manuscript build systems without an explicit reason. A Typst alternative may be evaluated, but only one toolchain should be canonical for a release.

## 3. White-paper visual design

The document should read like a polished engineering research report:
- restrained cover with product title, revision, date, status and authorship;
- abstract and executive technical summary;
- one-column main narrative for architecture readability, with equations and figures at legible widths;
- numbered sections, equations, figures, tables and appendices;
- captions that state what is shown and what it does not establish;
- consistent terminology, units, abbreviation list and citation style;
- diagrams and plots in vector form wherever possible;
- accessible font sizes, contrast and grayscale readability;
- page headers/footers with revision and confidentiality/disclosure status;
- references with DOI/URL and access/release version where relevant.

Do not imitate another company's trade dress or copy its visual identity. Borrow standards of clarity, evidence and layout, not logos, proprietary visuals or distinctive branding.

## 4. Figure export

- Mermaid source is canonical for the initial architecture diagrams.
- Export to SVG using a pinned Mermaid CLI.
- Inspect all SVGs after export; Mermaid syntax success does not guarantee a publication-ready layout.
- Use PDF/SVG vector output for diagrams and plots where the publishing chain supports it.
- Raster photos should use the original image and include prototype, date and source metadata.
- A photograph cannot be edited to conceal missing components or imply a different hardware state.
- Every figure export maps to one row in FIGURE_MANIFEST and one source file/hash.

## 5. Bibliography and citation checks

- Store references in a single canonical bibliography database.
- Every citation key resolves to one source record.
- Verify title, author, venue, date, DOI/URL and version against the primary source.
- Cite claims close to the text they support.
- Prefer primary sources and official standards over secondary summaries.
- Record vendor specifications as vendor claims, not independent measurements.
- Record retrieval dates for changing product specifications and online documentation.
- Distinguish preprints from peer-reviewed publications.

## 6. Build checks

A release build should fail or be blocked if:
- unresolved citations or references remain;
- figure/table IDs are duplicated or undefined;
- a figure is missing its source/manifest row;
- a result plot lacks a dataset/result ID and generation script;
- a bibliography item is missing key metadata;
- paper revision and Git commit are absent from metadata;
- the PDF contains clipped figures, unreadable labels, broken links or serious overfull lines;
- the rendered document is inconsistent with the marked public/internal disclosure level.

Build manifest must include:
- repository and commit SHA;
- paper revision and build timestamp;
- TeX/compiler and package versions;
- diagram renderer version;
- Python and plotting dependency versions;
- bibliography tool version;
- exact build command;
- output PDF SHA-256;
- validation results.

## 7. Public and internal editions

The internal engineering edition may contain detailed design decisions, risk registers, unpublished experiments and controlled-access references. The public/application edition must be reviewed for confidential IP, personal data, restricted datasets, export/licensing constraints and claims not suitable for public disclosure.

Never point reviewers to a private repository as the only evidence location. Create a public-safe project page and a curated evidence package.

## 8. Release levels

- **Working draft:** incomplete chapters, open claims and unreviewed figures.
- **Architecture prospectus:** coherent product/system architecture with explicit maturity and limitations.
- **Evidence-integrated technical release:** reproducible software/simulation/bench results tied to exact source and data.
- **Product qualification report:** results for a defined integrated configuration and operating envelope.

A PDF layout that looks finished does not change the evidence status of the underlying claims.
