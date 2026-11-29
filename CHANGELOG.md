# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.1] — 2026-11-28

### Added

- **Generic reference-driven reading** (`readladder/colorcard.py`): any colour
  card or POCT strip can be read against a user-supplied reference. References
  can be an image, a PDF page (rendered with PyMuPDF), or a saved colour-scale
  JSON. Output is the nearest integer level, CIEDE2000 distance, runner-up
  level and an abstention flag.
- Two-zone web UI: sample photos (multi-select or a whole folder) plus a
  reference (image / PDF / JSON); extracted swatch strip, order selector
  (`reading` or `luma`), per-file results and CSV export.
- CLI: `readladder reference` and `readladder colorcard` (batch directories,
  CSV / JSON output).
- MCP tool `readladder_colorcard`; the server now exposes five tools.
- Four self-contained contract tests, including a synthetic colour ladder and
  an HTTP double-upload test.
- Architecture diagram, benchmark tables, install / usage / MCP documentation.

### Changed

- The platform is presented as **ReadLadder · colorimetric card reader**;
  Flu A+B is one of two modes instead of the whole product.
- Integer grades are the only external representation: UI, CLI, JSON summaries
  and CSV all report `N / M` instead of two-decimal scores.
- Version bumped to 0.1.1.

### Documentation

- New [`docs/ENTRYPOINTS.md`](docs/ENTRYPOINTS.md) is now the canonical index for
  every entry: online demo, single-file offline page, Windows bundle, pip/source,
  local platform, MCP server, agent skill, WorkBuddy/CodeBuddy plugin, DSH
  snippet, documentation, reports and release checksums.
- `README.md` was restructured around a one-screen entry table, a 0.1.1 change
  table, a shorter quick start and an explicit file-to-entry map. `README.en.md`
  mirrors the same entry points.
- Public integration templates now use `<PYTHON>` / `<READLADDER_DIR>`
  placeholders instead of one machine's absolute paths; the WorkBuddy plugin
  config follows the same rule.

### Fixed

- PDF references now read vector colour bars directly (`extract_pdf_palette`)
  instead of rendering the page and hoping the generic swatch detector finds
  them; line-based colour cards are extracted by `extract_line_levels`. Both
  paths return ordered levels and structured errors instead of a bare 500.
- Web CSV exports use Chinese column headers; JSON references without `lab`
  fields are normalised before matching, so a saved palette no longer raises
  `KeyError`.
- The browser page, offline page and local platform now share one `ui.html`;
  the example photo and its pre-computed result are inlined in
  `web/sample_data.js`, so the Pages demo no longer expires after a second
  request is reset.
- The Windows bundle ships a native no-console `ReadLadder.exe` (compiled from
  `scripts/launcher.cs`) and PyMuPDF, and the README/GIF/architecture links are
  mirrored in `web/readme.html` for networks where github.com is unreachable.

- The model endpoint rejected raw base64 payloads from the browser (it treated
  the string as a file path and returned 500). Payloads without a data-URL
  prefix are now wrapped before decoding.
- `cv2.imwrite` silently failed for non-ASCII paths in the MCP test; the test
  now uses the package's Unicode-safe writer.

## [0.1.0] — 2026-11-27

### Added

- Frozen Flu A+B readout model and the L0–L4 conditioning ladder
  (raw frame → wordmark crop → similarity warp → ECC refinement → flat-field
  and paper-white normalisation).
- Zero-dependency HTTP platform with drag-and-drop upload, per-rung crops and
  scores, quality flags and CSV export.
- MCP stdio server with four tools; agent skill definition; DSH, WorkBuddy,
  Claude and Cursor integration snippets.
- Technical report and one-page summary (Chinese) describing the experiment,
  confidence intervals, abstention curves and cross-centre results.
