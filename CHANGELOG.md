# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [0.2.1] — 2026-11-29

### Added

- **Reference-format regression tests.** Synthetic vector PDF bars and a
  graded line card now cover the two formats that used to fail with
  `reference load failed`; the tests assert level count, order and geometry.
- **Python ↔ browser model parity test.** Parses `web/model.js` and compares
  all 80-dimensional A/B weights, biases, means, scales and grade cuts against
  `readladder/models/readout_L4.npz`; the browser demo can no longer drift from
  the local platform silently.
- **`scripts/verify_all.py`**: one command runs nine tests, Python/JS syntax
  checks, generated-page version consistency (index / adapter / README mirror /
  sample result), the public benchmark, metadata consistency (core / pyproject /
  CITATION / UI / CHANGELOG / README) and model provenance.

### Changed

- **MCP file access is confined by default.** `readladder_read_image`,
  `readladder_read_batch` and `readladder_colorcard` now resolve paths against
  `READLADDER_ALLOWED_ROOTS`. If unset, only the process working directory and
  bundled samples are readable; batch patterns containing `..` are rejected.
  Set the variable to a semicolon-separated list (Windows) or colon-separated
  list (POSIX) to opt in to a clinical folder.
- README and `docs/ENTRYPOINTS.md` now show the 0.2.1 filenames and the
  security model.
- The `dev` extra now includes Pillow, because the colour-card tests build
  synthetic images; `.[pdf,dev]` is the documented test install.
- GitHub Actions now runs `scripts/verify_all.py` on Ubuntu and Windows with
  Python 3.11/3.12 for every push and pull request.
- `LICENSE` is now the canonical MIT text so GitHub detects it as MIT. The
  sample-photograph boundary moved to `NOTICE` and is linked from README and
  DATA.md.

## [0.2.0] — 2026-11-29

### Added

- **Auditable attribution in every model result.** `Readout.read()` now returns
  `attribution` for both channels: the L0 and L4 scores, whether the sign
  flipped, the first rung at which it flipped, all flipping rungs and the
  margin gain. The UI prints `L0 阴性 → L2 翻阳`; the CLI appends the same to
  its one-line summary; the batch CSV has `A_effect` / `A_first_flip` columns.
- **Retake advice** (`quality.advice`): a stable code and a Chinese instruction
  derived from `blurry` / `glare` / `weak_mark` / `low_alignment` / `no_card`,
  instead of a bare list of flags.
- **Model provenance** (`provenance`): model file, SHA-256 of the weights,
  package version, decision thresholds and the five rung definitions. This lets
  a report state exactly which weights produced a number.
- **Threshold recalibration** (`readladder calibration`): choose a score
  threshold at a target specificity from a labelled CSV, optionally per centre,
  and write JSON. The clinical report's cross-centre conclusion is that ranking
  transfers but the threshold does not; this command is the operational form of
  that conclusion.
- **Public benchmark** (`python -m benchmarks.run_public`): deterministic
  synthetic 10-patch chart, 10-line card, vector PDF chart, the four
  de-identified samples, and a model-hash check. It writes JSON and Markdown and
  exits non-zero on any regression.
- `MODEL_CARD.md`, `DATA.md`, `SECURITY.md`, `CONTRIBUTING.md`, issue templates
  and a sixth contract test (`tests/test_benchmark.py`).

### Changed

- Version bumped to 0.2.0. Model weights and the L0–L4 definitions are
  unchanged from 0.1.1; all new fields are additive.
- `docs/BENCHMARKS.md` now separates the public, redistributable checks from the
  clinical n=60 table, which needs the original photographs and is therefore
  documented rather than shipped.

### Fixed

- `tools.write`-style truncation is not a runtime issue, but the release now
  ships the benchmark so a future edit cannot silently break the four sample
  calls without CI noticing.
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
