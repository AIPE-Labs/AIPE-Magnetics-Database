# Contributing

Contributions are made through pull requests. By opening one you agree that your code is released under the
[MIT licence](LICENSE) and that any data you add keeps the licence of its source ([LICENSING.md](LICENSING.md)).

## Offering measured data

You do not need git to contribute measurements: deposit the files with a DOI and fill in the
[data contribution form](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/issues/new?template=contribute-data.yml).
Rights holders can [grant or clarify rights](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/issues/new?template=grant-rights.yml).
[docs/contributing-data.md](docs/contributing-data.md) explains what to state and what happens to a contribution.

## Adding or changing data

- Name the source: stable URL, commit or DOI, locator, licence and the SHA-256 of every original file. Public
  availability is not redistribution permission; a source without an established licence is added to the registry as a
  reference only ([docs/source-catalogue.md](docs/source-catalogue.md)).
- Convert values to SI and keep the published unit as `original`. Leave an unknown value out or `null`, never zero.
- State the operating conditions (frequency, temperature, flux density, waveform, DC bias) or flag their absence.
- Keep data classes apart: experimental measurements, manufacturer datasheet curves, derived tables and fitted
  parameters are separate records. No model prediction is stored here; models belong in
  [AIPE-Magnetics-Design](https://github.com/AIPE-Labs/AIPE-Magnetics-Design).
- Do not edit `data/normalized`, `data/canonical` or `data/reports` by hand. Change the importer under
  `src/aipe_magnetics_database/ingest/sources/` and regenerate ([docs/ingestion.md](docs/ingestion.md)).
- Never change an observation to make a check pass. Suspect values are kept verbatim and flagged.
- Synthetic examples stay marked `synthetic` and out of the canonical catalogue.

## Checks to run

```sh
python -m pip install -e ".[dev]"
python -m pytest -q                 # unit, data, ingestion, interface and release tests
aipe-magnetics-db validate          # every committed record against schema v0.2, references, canonical layer
aipe-magnetics-db quality           # consistency and plausibility checks; rewrites the quality report
```

A re-import of a committed source must be byte-identical (`aipe-magnetics-db refresh --source <id>`); CI checks this.

## Schema and interfaces

A change to schema semantics needs a new schema version, a migration note and tests for valid and invalid input. The
v0.1 repository tooling (`schemas/magnetic-record.schema.json`, `scripts/validate.py`, `importers/json_record.py`,
`tests/test_records.py`) was removed after 0.3.0 and remains available at tag
[`v0.3.0`](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/tree/v0.3.0). Two v0.1 files stay, unchanged, because
the v0.1 -> v0.2 migration and its tests read them: the packaged schema
`src/aipe_magnetics_database/schemas/v0.1/magnetic-record.schema.json` and the example
`examples/synthetic-transformer.json`; do not edit them.
The Python API, CLI and MCP tools are read-only and return units and provenance with every value
([docs/api.md](docs/api.md)).

## Releases

A release is a pull request that sets the new version (`pyproject.toml`, `src/aipe_magnetics_database/__init__.py`, the
plugin and marketplace manifests, `aipe.yaml`, the README and the tag in the README's links) and adds a `## <version>` section to `CHANGELOG.md`;
`tests/release` checks that these agree. After it is merged and the CI workflow has succeeded on `main`,
`.github/workflows/release.yml` creates the tag `v<version>` at that commit and a GitHub Release with the changelog
section as its notes, then builds the sdist and the wheel from that tag and uploads them to PyPI by Trusted Publishing
(environment `pypi`; no token). It does nothing when the tag exists. If the upload fails, use "Re-run failed jobs" on
that run; to publish an existing tag by hand, start the Release workflow with the tag as input. The macOS tests run in
`.github/workflows/ci-macos.yml` and do not hold a release back; look at their result before merging. The version in the data records is the importer version
(`ingest.common.IMPORTER_VERSION`), so a release does not touch committed data ([docs/ingestion.md](docs/ingestion.md)).

Publishing to Hugging Face is a separate, manual workflow and is not part of a release. Published raw files on Hugging
Face are immutable. Releases are reviewed by a person before they are merged or published; nothing is auto-merged.
