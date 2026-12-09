# Changelog


## 0.5.0

Tag `v0.5.0`, created by the release workflow and published on PyPI. A data and interface addition: the MAS shape
records are regenerated; nothing else in the data changes.

- **`family_subtype` of MAS core shapes.** The upstream field `familySubtype`, dropped by the importer until now, is
  kept in `extensions["aipe.mas"]["family_subtype"]` exactly as MAS states it (a string) for the 111 shapes that have
  one: `rm` 45, `p` 40, `ur` 15, `efd` 6, `pm` 5. `core_view` returns it at the top level next to `family` and
  `list_core_views` as a column; a part has the subtype of its shape. It is not interpreted: its meaning is defined per
  family by the upstream model. A design tool needs it to compute the effective parameters of RM cores.
- **Correction: the PM angle moves between two maps of the record.** For the five MAS PM shapes the angle `alpha`
  (120 or 90 degrees) was stored in `extensions["aipe.mas"]["dimensions_nominal_m"]`, a map named for metres. It is now
  in `extensions["aipe.mas"]["angles_deg"]`. A reader that took `alpha` from `dimensions_nominal_m` must read
  `angles_deg["alpha"]`; the design view already reported it as `dimensions.angles_deg` and is unchanged.
- **Two importer versions coexist.** The 2,294 MAS shape records now carry `provenance.tool.version` `0.5.0`; every
  other record keeps `0.3.0`. Only the shape shard could be regenerated, from the pinned `data/core_shapes.ndjson`
  (SHA-256 verified; `python -m aipe_magnetics_database.ingest.sources.mas shapes`): the rest of the MAS import cannot
  be re-run because its pinned `advanced_core_materials.ndjson` Git LFS object is no longer served upstream. Record ids,
  shard names and the source index are unchanged.
- **Hugging Face.** Nothing was published. The repository is now ahead of release `2cca63a2` in five files (the MAS
  shape shard); `aipe-magnetics-db hub status` reports `identical_to_data_store: false` and lists them
  ([docs/huggingface.md](docs/huggingface.md)). A manual publication brings the two back in line.
- No schema, data-standard or design-view version changes: the additions are optional fields.

## 0.4.2

Tag `v0.4.2`, created by the release workflow and published on PyPI. Manifest and documentation only: no data record,
no importer and no interface changed; the importer version in the records stays `0.3.0`.

- **`aipe.yaml`: `quickstart` and `tasks`** for the task-first index of AIPE-Registry v0.3.0: the one-line installation
  from PyPI, the self-test (which fails when the data are absent), a first command, the MCP server, the Claude Code
  plugin commands, the explorer, dataset and documentation addresses, and five tasks with the usual next step.
  Every command was run in a fresh environment from an empty directory before it was declared; the Codex plugin commands
  were not run (no Codex CLI at hand) and are therefore not declared yet.
- Release workflow: the check for a version that is already on PyPI reads the project's release list instead of the
  per-version address, which can lag behind an upload by some minutes.

## 0.4.1

Tag `v0.4.1`, created by the release workflow; the first version published on PyPI
(`pip install aipe-magnetics-database`). No committed data record and no file of the Hugging Face release `2cca63a2`
changed; the importer version in the records stays `0.3.0`.

- **PyPI.** The release workflow now also builds the sdist and the wheel from the tag it created, checks them
  (`twine check`) and uploads them to PyPI by Trusted Publishing (GitHub OIDC, environment `pypi`; no token is stored).
  The upload runs only when that run created the tag and the GitHub Release, or when the workflow is started by hand
  for an existing tag; a tag that does not match the package version, or a version already on PyPI, is refused with a
  message. A failed upload can be re-run without creating the tag or the Release twice. The Hugging Face publication is
  not part of it and stays manual.
- **Dependency**: `jsonschema[format-nongpl]` replaces `jsonschema[format]`, which pulled in the GPL-licensed
  `rfc3987`. The two format checks the schemas use (`date-time`, `uri-reference`) are unchanged.
- **MCP self-test** (`aipe-magnetics-db-mcp --self-test`) now also reads the data store: it counts materials,
  measurement records and cores, reads one material back, reports them, and fails when the data are absent.
- CI builds the sdist and the wheel, runs `twine check`, installs the wheel alone into a clean environment and queries it.
- The Hugging Face dataset card names the PyPI installation first (it takes effect at the next Hugging Face
  publication; nothing was published).
- README: installation from PyPI first; a statement of what the package distributes and under which licences; links
  are absolute and pinned to the release tag so that they work on PyPI.
- CI: the macOS tests moved from `ci.yml` into a workflow of their own (`ci-macos.yml`, Python 3.12), approved by the
  owner. On 2026-12-01 queued macOS jobs were repeatedly cancelled by GitHub without getting a runner; each time the CI
  run turned red and the release workflow was skipped until the job was re-run. The macOS result stays visible on every
  commit and a real failure there still shows as a failed run, but it no longer decides the CI result or the release
  trigger. Linux and Windows are unchanged. No test was removed; macOS with Python 3.10 is no longer run.
- Design view: the angle `alpha` of the five MAS PM shapes is reported as `angles_deg`, no longer among the nominal
  lengths in metres (the records keep it in `dimensions_nominal_m`; no record changed).
- Documentation: basis of the outline dimensions of the five curated cores, from a comparison with the MAS tolerance
  ranges of the same shapes. Four of them (E 65/32/27, E 70/33/32, ETD 59/31/22, PM 87/70) store limit values, not
  nominal ones; UU 93/152/30 stores nominal values. Known limitation, with the proposed fix (value plus tolerance in the
  curated records) left for a later release ([docs/design-view.md](docs/design-view.md)). No record changed.
- Documentation: open proposal for thermal conductivity of powder, nanocrystalline, amorphous and steel materials
  (class-typical library entries with cited sources; later the per-material values MAS carries)
  ([docs/provenance-and-limitations.md](docs/provenance-and-limitations.md)). Nothing added.

## 0.4.0

Tag `v0.4.0`, created by the release workflow. A minor version: it adds a public interface (the design view) and
removes the v0.1 repository tooling. No committed data record and no file of the Hugging Face release `2cca63a2`
changed; the importer version in the records stays `0.3.0`.

- **Capability ids renamed** in `aipe.yaml`: `magnetics-mcp-server` is now `magnetics-data-mcp-server` and
  `magnetics-agent-plugin` is now `magnetics-data-agent-plugin`, so that they cannot be confused with the server and
  plugin of AIPE-Magnetics-Design. `magnetics-material-lookup` stays here.
- **Schema identifiers**: published schema versions keep their `$id`; the next schema version will use an `AIPE-Labs`
  base ([schemas/README.md](schemas/README.md)).

- **Release workflow** (`.github/workflows/release.yml`): after the CI workflow succeeds on `main`, a version in
  `pyproject.toml` that has no tag and has a section in this changelog is tagged at the tested commit and published as
  a GitHub Release with that section as its notes (`tools/release_notes.py`). It does nothing when the tag exists, and
  it neither triggers nor includes the Hugging Face publication, which stays manual.
- **Contribution door for measured data**: issue forms to offer measurements (who measured, what, how, on which
  equipment, the licence granted; a DOI deposit is required) and for rights holders to grant or clarify redistribution
  rights, and [docs/contributing-data.md](docs/contributing-data.md) on what happens to a contribution (submitted,
  validated, reviewed). The existing rules stay: a source without an established licence is a reference only, nothing
  is imported automatically, a person reviews.
- **v0.1 repository tooling removed**: `schemas/magnetic-record.schema.json`, `scripts/validate.py` (with `scripts/`),
  `importers/json_record.py` (with the top-level `importers/`), `tests/test_records.py` and the test that kept them
  byte-identical. They remain available at tag [`v0.3.0`](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/tree/v0.3.0).
  Kept, unchanged and pinned by SHA-256, because the v0.1 -> v0.2 migration and its tests read them: the packaged v0.1
  schema (`src/aipe_magnetics_database/schemas/v0.1/`) and `examples/synthetic-transformer.json`. v0.1 records are
  validated by the packaged rules alone (as in an installed wheel before); their messages are pinned in a test.
- Links to AIPE-Magnetics-Design point to `AIPE-Labs`. The schema `$id`s keep naming `FulongLi/...`: they are
  identifiers, not links.
- **Package version decoupled from the data records.** `provenance.tool.version` of every record, `importer_version`
  of the import reports and `builder_version` of the canonical index now come from `ingest.common.IMPORTER_VERSION`
  (`0.3.0`), which states the importer that produced a record and changes only with importer output. A package release
  no longer rewrites or invalidates committed data; no committed record and no file published on Hugging Face changed.
  `tools/build_catalog.py` states the tool version of its transcription and reproduces the committed catalogue byte for
  byte, which a test now checks ([docs/ingestion.md](docs/ingestion.md)).
- **Design view** (`aipe_magnetics_database.view`; API `material_view`, `list_material_views`, `core_view`,
  `list_core_views`, `view_coverage`; CLI `aipe-magnetics-db view ...`; MCP tools of the same names): for every material
  and core, each quantity a design needs with a status (`present`, `partial`, `missing` with reason), units, provenance
  and completeness per use, so a design tool can select on data availability. Read-only; nothing is computed, fitted or
  derived; the curated catalogue and its typed accessors are unchanged. Coverage: 1,130 materials with saturation data,
  789 with an initial permeability value, 596 with published fitted loss parameters (258 stating their frequency
  range), 159 with core-loss tables. No MAS core has effective parameters (only the five curated TDK cores do);
  1,904 of 2,294 shapes and 13,753 of 18,943 parts have complete nominal dimensions
  ([docs/design-view.md](docs/design-view.md)).
- **Hugging Face release `2cca63a2`** (2026-11-27, recorded in `data/huggingface.json`, 344 files verified): the first
  release published from `AIPE-Labs/AIPE-Magnetics-Database` to `AIPE-Labs/AIPE-Magnetics-Dataset`. The data are those
  of `485a5e9f`; the dataset card and the manifests carry the new repository and dataset addresses.

## 0.3.0

Released 2026-11-27 (tag `v0.3.0`), the first tagged release.

Repository separation and open-data integration. The engineering half of 0.2.0 (models, design, simulation,
verification, workflows, design API/CLI/MCP) moved to **AIPE-Magnetics-Design**, which depends on this package.

- Distribution `aipe-magnetics-database`, import package `aipe_magnetics_database` (data-only runtime: numpy,
  pydantic, jsonschema, referencing; optional h5py and mcp). CLI `aipe-magnetics-db`, MCP server
  `aipe-magnetics-db-mcp` (read-only), Claude Code / Codex plugin `aipe-magnetics-database`.
- `aipe_magnetics_database.ingest`: pinned, SHA-256-verified, idempotent importers for OpenMagnetics MAS
  (materials, shapes, 18,943 core parts, fitted loss models, loss / permeability / permittivity / B-H tables),
  Princeton MagNet (575,009 rows), Paderborn LEA materialdatabase (GPL-3.0 subtree), HEFMAG (Zenodo 8292861) and
  the SMC / ferrite triangular-excitation set (Zenodo 21626116); user-supplied-file adapters for PSMA and ASU data.
- `aipe.magnetics.table/0.1` layout for tabulated data inside v0.2 `measurement` records (schema unchanged).
- Canonical catalogue (`data/canonical/`): source-aware deduplication (MAS re-publications of MagNet match the
  Princeton rows 1:1), derived views, cross-material copy flags; 1,142 canonical materials.
- `aipe_magnetics_database.store` / `api`: query materials, cores, measurements by conditions, tables,
  provenance and export. `aipe-magnetics-db refresh` re-runs everything and regenerates reports.
- The 1,137 MAS material and 2,294 shape records of the first import keep their identifiers and property values.
- Moved to Design: `LossEvaluator`, `estimate_material_loss`, MagNet-Hub inference (`run_model`).

### Data publication, licensing and the move to AIPE-Labs

- The repository moved to the AIPE-Labs organisation: <https://github.com/AIPE-Labs/AIPE-Magnetics-Database>, Data
  Explorer at <https://aipe-labs.github.io/AIPE-Magnetics-Database/>. The Hugging Face dataset moved to
  [AIPE-Labs/AIPE-Magnetics-Dataset](https://huggingface.co/datasets/AIPE-Labs/AIPE-Magnetics-Dataset). Links, install
  commands, plugin marketplace metadata and the publishing workflow use the new names; the old addresses redirect.
  Schema `$id` values are unchanged.
- **Hugging Face release `485a5e9f`** (2026-11-27, recorded in `data/huggingface.json`, 344 files verified): the first
  release with the tabular view and all 10 publishable sources, the MagNet oscilloscope waveforms included. It holds
  867,331 table rows in 15 configs; `datasets.load_dataset` and pinned reads from this package were checked against it.
- The rows of the 81 MAS B-H cycle tables (1,480,706 points) are not recoverable for now: the upstream Git LFS file is no
  longer served at the pinned commit or at `main`, and the transfer asset that was meant to carry them was never
  uploaded. The records stay, marked `rows_published = false` on Hugging Face; README and docs say so.
- Fix: `hub stage` failed for a waveform-only source because waveform samples were counted as table rows.

- **Licence**: the code is released under the MIT licence (`LICENSE`); it was `NOASSERTION` before. Third-party data keep
  the licence of their source and nothing is relicensed. AIPE's own data layer (selection, normalisation, canonical
  catalogue, quality flags, documentation) is offered under CC BY 4.0 to the extent AIPE holds rights in it. The curated
  datasheet catalogue stays `NOASSERTION`. Package metadata, `aipe.yaml`, the plugin manifests and
  [LICENSING.md](LICENSING.md) are updated; `CONTRIBUTING.md` is rewritten for the 0.3 layout and commands.
- **Hugging Face tabular view** (`hub/tabular.py`, [docs/huggingface.md](docs/huggingface.md)): `hub stage` also writes
  `tabular/v0.2/<config>/<source-id>.parquet` with named, typed SI columns: `materials`, `material_properties`, `cores`,
  `measurements` and one config per table quantity. The dataset card declares these configs, so `datasets.load_dataset`
  and the dataset viewer work without this package (they did not: the row sidecars are JSON arrays without column names
  and the viewer was switched off). Each row names its measurement, source, data class, duplicate status and licence; one
  file per source keeps licences apart. Layout `aipe.magnetics.hf-layout/1.1` (additive).
- Dataset card: reports the table rows that are in the release, not only the rows the records describe (the published
  release states 2,348,037 rows but holds 867,331, because the 81 large MAS B-H tables were left out), marks such tables
  `rows_published = false`, and no longer gives a `pip install` from PyPI, where the package is not published.

- **Data Explorer charts**: axes carry the quantity and a display unit (`Core loss Pv [W/m³]`, `Peak flux density B̂ [mT]`,
  °C) instead of column names; a column with more than eight values colours rows by value band (core loss by frequency
  band by default) on a one-hue ramp; material pages open with a chart per quantity drawn from the best-ranked published
  table at one waveform and temperature; a new comparison view (`#/compare`) overlays up to six materials at a chosen
  frequency and temperature by selecting rows, without interpolation, and lists the table and data class of each curve.
- **Data Explorer material map and dark theme**: Bsat against μi for every material that reports both, coloured by class,
  on the overview and as a view of the filtered Materials list (click a point to open the material); a dark theme that
  follows the system setting; measurement lists no longer spend a column on "Primary".
- Data Explorer previews of large tables share the row budget equally between waveform/temperature groups, so sinusoidal
  rows are no longer thinned to a few dozen (MagNet N87 at 90 °C: 416 rows instead of 33). The sample is not proportional
  to group sizes; the page says so.
- Data Explorer fixes: Steinmetz `k` was shown as `[object Object]`; the "Table rows" column of the source table showed
  `NaN`; the overview claimed no Hugging Face release was recorded; the local cache path is no longer written to
  `summary.json`.
- **Hugging Face storage layer** (`aipe_magnetics_database.hub`, [docs/huggingface.md](docs/huggingface.md)): `hub stage` builds
  `raw/`, `normalized/v0.2/`, `manifests/` (sources, dataset-index, checksums, quality-report) and the dataset card;
  `hub publish` uploads to a review branch, `main` or a Hub pull request (resumable, idempotent), refuses to replace raw
  files, never deletes and verifies every SHA-256 before reporting success (Trusted Publisher tokens can write branches
  but cannot open Hub pull requests; test publication verified on the Hub branch `ci-test`, commit `3c9057f6`); `hub sync` records the exact published commit in `data/huggingface.json`;
  tables only on Hugging Face are read at that commit on opt-in (`AIPE_MAGNETICS_ALLOW_DOWNLOAD=1`, `allow_download=True`),
  cached and verified. `.github/workflows/publish-huggingface.yml` publishes through a Trusted Publisher (GitHub OIDC,
  `id-token: write` only in the publish job, no stored token), on manual dispatch.
- **Quality checks** (`aipe-magnetics-db quality`, `ingest/quality.py`): schema, units, non-finite values, physical ranges,
  duplicates, sidecar and raw checksums, material identities, operating conditions, record-count drift and GitHub/HF
  consistency; `data/reports/quality-report.json` and [docs/quality-summary.md](docs/quality-summary.md). Flags only.
  Found: half of the MAS Ferroxcube 3C94 B-H cycle is stored as about -508 T (apparently mT); kept and flagged.
- **Readers** (`ingest/readers.py`): magic-byte detection; CSV/TSV/text, XLSX/XLS, MAT v4/v5/v7.3, HDF5, Parquet,
  JSON/JSONL and ZIP (in memory); optional `importers` extra.
- **New sources**: Nabih MHz ferrite loss / permeability / permittivity database (MIT; MS Access via a reproducible
  Jackcess export), Guillod N87 permittivity and conductivity (MIT; MATLAB files at full precision), Zenodo 7368936 MagNet
  N87 piecewise-linear loss with exact waveforms (CC-BY-4.0; the R34 set linked as a duplicate of Princeton MagNet), INRIM
  first magnetisation curves (CC-BY-4.0; units not stated, flagged). 41 candidates investigated
  ([docs/discovery-2026-11.md](docs/discovery-2026-11.md)); 10 further sources added to the registry as references.
- **Upstream loss**: GitHub no longer serves the MAS Git LFS object `advanced_core_materials.ndjson` (pinned and HEAD). Its
  normalised records stay; the 81 derived B-H tables are restored from a pinned transfer asset for publication, and CI's
  full refresh skips MAS.
- Data Explorer: per-source Hugging Face status and links to the pinned release.

- **AIPE Magnetics Data Explorer**: read-only GitHub Pages site (`site/`, built by `tools/build_site.py`, deployed by
  `.github/workflows/pages.yml`) with material search and detail pages, measurement browsing with interactive plots
  and row filters, the core catalogue, and source / licence / data-class information. It reads the committed store
  through `MagneticDatabase`; tables over 5,000 rows are published as labelled samples with a link to the full data.
  No change to records, schema, importers or the Python API, CLI and MCP server.
- Explorer restyled to the aipel.co.uk visual language: AIPE logo and favicon, Bricolage Grotesque and Inter type
  (Google Fonts, as on aipel.co.uk), pill navigation and buttons, aipel.co.uk-style hero search, stat strip, cards,
  status badges and footer, and an AIPE-toned chart palette checked for colour-vision-deficiency separation. Light
  only, like aipel.co.uk. Headers, labels and badges that carry symbols, units or grades keep their original case.
  Long file paths now wrap, so material pages no longer scroll sideways on phones.
- README shortened to an introduction for people (web explorer) and agents (plugins, MCP, Python/CLI); install
  commands for the Claude Code and Codex plugins verified against the current CLIs.

## Unreleased — branch `feat/dab-10kw-workflow` (package version stays 0.2.0 until the release step records new evidence)

### Added
- **Waveform import** (`aipe_magnetics.engineering.waveform_import`): sampled converter waveforms from the AIPE DAB
  HDF5 layout (`/time`, `/channels/<name>` with `unit` / `description` / `sign_convention` attributes, JSON
  `metadata`; optional `h5py`), CSV (explicit units, strict numerals) and JSON documents; window selection, period
  detection (unbiased autocorrelation + zero-crossing refinement, checked against a frequency hint), extraction of the
  last complete period with explicit closure residual and steady-state metrics, exact piecewise-linear waveforms
  (`PiecewiseLinear`), flux linkage by trapezoidal integration of a voltage (drift removed), flux-density waveforms.
- **Waveform-informed DAB transformer design** - public capability `design_transformer_from_waveforms`
  (`WaveformInformedTransformerRequest`, CLI `design waveform-transformer`, MCP tool): actual primary / secondary
  currents and the transformer voltage (or SPS parameters synthesised with `design/transformers/dab.py`) -> exact RMS
  and Fourier harmonics, flux from the voltage integral, iGSE core loss on that flux at the design temperature
  (temperature interpolation / flagged extrapolation), per-layer harmonic Dowell copper loss for litz (strand
  sub-layers) and foil with the MMF profile of the arrangement, 1-D leakage inductance and the external inductance
  still required (`L_total - L_leak`), magnetising inductance (reluctance model with a stated residual gap and the
  datasheet AL where recorded), window fill, current density, thermal network (E cores, electrothermal) or lumped
  surface estimate; ranked integer-turn candidates with explicit violations, comparison with the square-current
  approximation (same geometry with `P / V` RMS and Dowell at the fundamental, actual RMS at the fundamental, and the
  public `design_transformer`), material comparison for the excitation (missing data listed), optional AIPE-Core
  Engineering State export whose analytical evidence derives from the waveform source evidence (path + SHA-256;
  evidence kinds stay assumption / analytical / source).
- **Measurement requests** - public capability `measurement_requests` (`MeasurementRequestSpec`, CLI
  `measurement-requests`, MCP tool): per material the coverage of B-H data, core loss vs f/B/T, DC bias, saturation vs
  temperature, complex permeability, winding AC resistance and thermal conductivity, and one structured request per
  gap with test conditions and priority (schema `aipe.magnetics.measurement-request/0.3`).
- Packaged MES 0.3.0 JSON Schema (`src/aipe_magnetics/schemas/state/v0.3.0/magnetic-engineering-state.schema.json`,
  mirrored under `schemas/state/v0.3.0/`), which `state/schema.py` already referenced.
- Optional-dependency extras `viz` (matplotlib), `mesh` (gmsh), `cad` (cadquery) named by the v0.3 install hints.
- Tests for the v0.3 `design/transformers/dab.py` path (SPS power / inductance / phase-shift relations, exact
  piecewise-linear current against the executed ngspice metrics), the waveform import, the waveform-informed design
  (synthetic sources and, when present, the executed DAB waveform file), the measurement requests, the loss-evaluator
  range check, the packaged state schema, the workflow verification record and the new CLI commands.
- `aipe.yaml`: capabilities `magnetics-waveform-informed-transformer-design`, `magnetics-measurement-requests`,
  inputs / outputs for converter waveforms and measurement requests, optional extras, model maturity entries.

### Fixed
- `database/loss.py`: the flux-density range check tested the lower bound with the two-sided `_covers`, so a value
  above the fitted range also produced the "below the fitted range" message and a value below produced "exceeds";
  upper and lower bounds are now checked separately (array inputs report the smallest non-zero element).
- `workflows/dab_transformer.py`: `WorkflowOptions.created_at` no longer defaults to a literal date; the caller must
  pass the run timestamp. The verification record is built from what was executed (`build_verification_record`):
  the software/schema level is `passed` only after the state validated in that run, the numerical level is at most
  `partial` because the workflow's energy-balance / convergence / mesh checks are self-consistency checks, and the
  reference to a non-existent `docs/release-verification-v0.3.0.md` is gone.
- `integrations/aipe_core/bridge.py`: a design result of any `design_transformer*` capability is exported as a
  transformer (previously only an exact `design_transformer` suffix).

### Known limitations of the new capability
- No evidence record exists yet in the bundled registry for `aipe.magnetics.design_transformer_from_waveforms`;
  its results therefore report `L0 unverified` for the sizing relations (the iGSE loss model keeps its own L2
  status in `data.loss_model_verification`). Adding `@check` evidence changes the bundle fingerprint and needs the
  maintainer's `verify --update-bundled` release step.
- Catalogue materials other than N87 carry loss parameter sets up to 90 degC only; at a 100 degC design temperature
  their losses are extrapolated from the 90 degC set and flagged. Only N87, 3C90 and 3C94 have saturation data; the
  other grades are listed as not evaluable with the missing data named, and the measurement requests ask for it.

## 0.2.0 — AIPE Magnetics v0.2 (unified magnetic engineering & standalone expert plugin)

Branch `feature/aipe-magnetics-v0.2`. The v0.1 files, commands and tests are preserved unchanged.

### Added
- **Python package `aipe-magnetics`** (`src/aipe_magnetics`, Python ≥ 3.10, `pyproject.toml`) with
  five functional modules (`data`, `models`, `engineering`, `verification`, `integrations`) and thin
  interaction layers (`api`, `cli`, `mcp`). All mathematics is callable without a language model.
- **Magnetic Data Schema v0.2** (`aipe_magnetics.data.records`, generated JSON Schema 2020-12 in
  `src/aipe_magnetics/schemas/v0.2` mirrored to `schemas/v0.2`): manufacturers, materials with
  datasheet parameters and Steinmetz parameter sets, core families/geometries, winding geometry,
  components, operating conditions, excitation waveforms, measurements, B-H loops, core-loss tables,
  HDF5 waveform datasets, datasets, model metadata; explicit SI with original units, checksums,
  provenance, quality, uncertainty (never fabricated), licence per record and evidence item.
- **v0.1 → v0.2 migration** (`aipe-magnetics schema migrate`), strict validation of both versions.
- **HDF5 waveform store** (`aipe.magnetics.waveforms/0.2` layout) with per-array units, sampling,
  timebase, sign convention, NaN missing values and SHA-256 checksums.
- **Bundled catalogue** generated by `tools/build_catalog.py` with full provenance: TDK N87 datasheet
  parameters (June 2025 datasheet), ten MnZn ferrites with temperature-specific Steinmetz sets fitted
  reproducibly from the Princeton MagNet scalar databases (MIT), Mühlethaler 2012 N87 parameters,
  five TDK core geometries (E 65/32/27, E 70/33/32, ETD 59/31/22, PM 87/70, UU 93/152/30).
- **Source adapters** for Princeton MagNet, MagNet Challenge 2, Paderborn materialdatabase and
  mag-net-hub (discovery, metadata, extraction, normalisation, integrity, attribution, pinned
  versions, licence checks, caching, explicit errors); no third-party data redistributed.
- **Model framework**: Magnetic Model Contract (identity, validity domain, domain policy),
  classical Steinmetz, iGSE (analytic PWL and sampled waveforms, minor-loop detection), Bertotti
  loss separation, Jiles-Atherton hysteresis on a reusable ODE framework (state, excitation, solver
  configuration, convergence study, periodic steady state, energy accounting), data-driven adapter
  (architecture / weights / inference configuration separation; numpy ANN + LSTM, Neural ODE,
  optional torch and mag-net-hub backends, verified synthetic reference ANN).
- **Engineering engine**: material lookup/comparison, flux density, core-loss estimation,
  inductor and transformer sizing (every catalogue core offered in the material evaluated and the
  feasible, completely evaluated candidates ranked by total estimated loss), saturation screening,
  Dowell winding resistance and copper loss, operating-point validation, Markdown/JSON reports.
- **Verification framework**: evidence per capability and operating range at levels L1/L2/L3,
  check suite with machine- and human-readable reports, release evidence file consulted by every
  API result (`verified` / `partially_verified` / `out_of_range` / `unverified`; `L0 unverified` with an
  explicit statement while the file has not been recorded by the release step).
- **Stable API and CLI** (`aipe_magnetics.api`, `aipe-magnetics`), typed requests and result
  envelopes (`aipe.magnetics.result/0.2`).
- **Local stdio MCP server** (`aipe-magnetics-mcp`, mcp SDK 2.x): read-only by default, gated and
  path-confined report writing, no keys, no cloud, no shell execution.
- **Codex and Claude Code plugins** sharing five skills and one `.mcp.json`; marketplaces at the
  repository root (`.agents/plugins/marketplace.json`, `.claude-plugin/marketplace.json`).
- **AIPE-Core round-trip adapter** (export → offline contract validation → import) with pinned
  Core/Registry schemas; `aipe.yaml` updated to v0.2 capabilities (`integration: native`).
- **10 kW / 100 kHz DAB transformer demonstration** (`aipe-magnetics demo dab-10kw`).
- **CI** workflow (Linux/Windows/macOS × Python 3.10/3.12), clean-environment wheel install test,
  offline check, plugin packaging checks. Its `verify --check-bundled` step passes only once the
  bundled evidence file is committed (release step); no green run is recorded in this branch state.
- Documentation: architecture, v0.1 audit, data standard, models, verification, API, MCP,
  plugins (install/uninstall/troubleshooting), sources and licensing, Core integration, demo.

### Fixed during the pre-release review
- Catalogue: `core.tdk-e70-33-32` mean turn length corrected from 230.5 mm (two-core-set former) to
  209 mm (B66372B1000T001, one core set, AR 15.8 uOhm) per the TDK datasheet coil-former table p.4; AR
  values recorded for every coil former; UU 93/152/30 window height stored as the drawn single-U 48 mm
  with the derived 96 mm marked as derived; Muhlethaler 2012 N87 set validity reduced to the Table I
  fit span (20-50 kHz); unsupported `power` tags and E/U-family standards removed.
- `design_transformer` / `design_inductor`: candidates whose copper loss or window fill cannot be
  evaluated are reported as not feasible (`evaluation: incomplete`) instead of being ranked on core
  loss alone; a winding the Dowell model cannot evaluate or a foil wider than the window makes the
  candidate infeasible; the selected candidate's warnings, Curie/frequency-range/loss-parameter
  checks, a `zero_dc_bias` and (for trapezoidal voltage) a `trapezoidal_voltage_as_square` assumption
  reach the top level; several secondaries share the throughput power (equal split or `power_share`);
  user-supplied currents are labelled `specified`; the no-feasible-candidate error names the reasons.
- `design_inductor`: `ripple_duty` (default 0.5) controls the triangular ripple waveform used by iGSE
  and is recorded as an assumption; a ripple larger than 2 x the peak current is rejected.
- Dowell porosity for round wire uses the equivalent square-conductor width (eta = h / pitch);
  conductor temperatures outside the stated validity of the linear resistivity model are flagged.
- `compare_materials` derives its verification block from the evidence registry (per material in
  `data.comparison[].loss_verification`) instead of asserting L2.
- Bertotti with user coefficients works (`model_parameters` k_h, beta_h, k_c, k_e).
- `validate_design` reports `data.passed = null` (inconclusive) when a required check could not be
  evaluated; the Curie check repeats the record note about the datasheet bound.
- Evidence registry: a condition that is not supplied no longer counts as out of range
  (`in_verified_range: null` with the unchecked dimension named); the missing bundled evidence file is
  named in every status, in `aipe-magnetics info` and in `verification_status()`; `--update-bundled`
  re-runs the suite until the bundle is stable and omits wall-clock durations.
- MCP server: unknown or misspelled tool arguments are refused instead of silently dropped;
  `evaluate_hysteresis` defaults match the API (`periods=10`, `steady_state_tol` exposed); write
  authorisation requires an output directory at construction; `AIPE_MAGNETICS_MCP_ALLOW_WRITE` is parsed
  explicitly; an existing destination is `destination_exists`, not `authorization_required`.
- CLI: `--flux-fraction 0` reaches validation (rejected explicitly); `--duty-rise` alone derives the
  symmetric trapezoid; malformed `--param`, missing files and non-envelope inputs give one
  `ERROR <code>: <message>` line (exit 1); `report` accepts single envelopes, JSON reports and the demo
  `steps[]` output; `mcp serve --allow-write` requires `--output-dir`.
- Typed inputs: numeric strings and booleans are rejected for quantities, integers and floats; an
  `unknown` uncertainty carries no numbers; the trapezoid constraint `2*(duty_rise + duty_flat) == 1`
  is enforced at validation (`duty_flat` derived when omitted); `flux_density_peak` must be positive;
  sampled waveforms declare `endpoint_included`.
- Reports render material comparisons and validation check verdicts, print quantified uncertainties,
  escape table pipes and no longer truncate candidate notes.
- Documentation, manifest, skills and CI wording no longer claim area-product screening, an executed
  ecosystem release run, host-validation runs, a reviewer-run torch test or committed release
  evidence; the state of the bundled evidence file is stated wherever verification is mentioned.

### Known issues (maintainer)
- The bundled evidence `src/aipe_magnetics/verification/evidence/v0.2.0.json` (58 checks, all passing)
  and its Markdown twin `docs/verification-report-v0.2.0.md` were produced by the release run on
  2026-10-19 (`verify --update-bundled`); re-run the release step after changing any check, otherwise
  `verify --check-bundled` and CI fail.
- Verification evidence is L1/L2 only (software, numerical and physical consistency); no L3
  experimental validation is bundled. Linux/macOS CI legs are defined but had not run at release time.
- `.github/workflows/validate.yml` runs its original `python -m unittest discover -s tests -v`
  unchanged: the pytest-only suites live in sub-directories without package markers (and the release
  tests in `tests/release/`), so unittest discovery still finds exactly the 17 v0.1 tests.

### Changed
- `aipe.yaml`: `name` AIPE Magnetics, `type: tool`, capabilities and tools extended, `aipe.core`
  dependency optional, `extensions["aipe.magnetics"]` added; manifest `schema_version` stays 0.1.0.
- `LICENSING.md` extended with the third-party component table; repository licence stays
  `NOASSERTION`.

### Unchanged (preserved)
- `schemas/magnetic-record.schema.json` (v0.1.0), `scripts/validate.py`, `importers/json_record.py`,
  `tests/test_records.py`, `examples/synthetic-transformer.json`, `.github/workflows/validate.yml`.

## 0.1.0 — proposed scaffold

- Establish canonical AIPE Magnetics Database identity and Registry manifest.
- Define strict SI magnetic record kinds with source/evidence metadata.
- Add offline validation, conservative JSON import and negative tests.
- Document Core mappings and raw/canonical/derived provenance boundaries.
- Add one synthetic identity-only example, with no fabricated real data.
