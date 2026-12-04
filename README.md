# AIPE Magnetics Database

A standardised, provenance-tracked database of soft-magnetic data for power electronics: material properties,
core geometries, and measured core loss, complex permeability, permittivity and B-H data. Records are collected from
open sources (Princeton MagNet, Paderborn LEA, OpenMagnetics MAS, HEFMAG, the Nabih MHz core-loss database, Dartmouth
N87 dielectric data, INRIM, Zenodo and a curated datasheet catalogue), converted to SI units, and deduplicated across
sources. Every value keeps its source, version, licence and data class. The current release holds 1,164 materials,
21,237 core shapes and parts, and 1,764 measurement tables: 867,331 retrievable rows, of which 621,066 are independent
experimental measurements. The rows of 81 digitised MAS datasheet B-H loops are no longer retrievable upstream
([limitations](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/provenance-and-limitations.md)).

Original files, the normalised records and large tables are published on Hugging Face as
[**AIPE-Labs/AIPE-Magnetics-Dataset**](https://huggingface.co/datasets/AIPE-Labs/AIPE-Magnetics-Dataset); this repository
builds, validates and publishes that dataset and reads it back at a pinned commit ([docs/huggingface.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/huggingface.md)).
Its Parquet view loads without this package: `datasets.load_dataset("AIPE-Labs/AIPE-Magnetics-Dataset", "core_loss")`.

This repository serves data only. Loss models, fitting and component design live in
[AIPE-Magnetics-Design](https://github.com/AIPE-Labs/AIPE-Magnetics-Design).

## Explore Online

**[aipe-labs.github.io/AIPE-Magnetics-Database](https://aipe-labs.github.io/AIPE-Magnetics-Database/)**

The AIPE Magnetics Data Explorer is a read-only website for people. Search materials by name, grade, manufacturer or
class; inspect their properties with conditions and evidence; plot core-loss, permeability and B-H tables; browse core
shapes and manufacturer parts; and see the source, licence and data class of every value. It is rebuilt from this
repository's data on every change to `main` ([`tools/build_site.py`](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/tools/build_site.py), [`site/`](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/site/README.md)).

## Use with AI Agents

Claude Code and Codex use the same local, read-only MCP server. Install the package from PyPI first, into the Python
that `python` runs, then add the plugin:

```sh
pip install "aipe-magnetics-database[mcp]"
# Claude Code
claude plugin marketplace add AIPE-Labs/AIPE-Magnetics-Database
claude plugin install aipe-magnetics-database@aipe-magnetics-database
# Codex
codex plugin marketplace add AIPE-Labs/AIPE-Magnetics-Database
codex plugin add aipe-magnetics-database@aipe-magnetics-database
```

From source instead: `pip install "aipe-magnetics-database[mcp] @ git+https://github.com/AIPE-Labs/AIPE-Magnetics-Database.git"`.

The plugins add a data-lookup skill and start `python -m aipe_magnetics_database.mcp.server`. Other MCP clients can
run `aipe-magnetics-db-mcp` (stdio). The tools (`find_measurements`, `get_table`, `material_properties`, `provenance`
and others) return records with units and provenance and never write files. Try: *"Which measured core-loss tables
cover TDK N87 at 100 kHz and 90 °C?"*

## Python / CLI Quick Start

`pip install aipe-magnetics-database` installs the code and the committed data, so queries work offline.

```sh
aipe-magnetics-db materials list --query N87          # search
aipe-magnetics-db materials properties "TDK N87"      # values from every source, plus fitted loss models
aipe-magnetics-db measurements find --material "TDK N87" --quantity core_loss -f "100 kHz" -t "90 degC"
aipe-magnetics-db measurements table measurement.princeton-magnet-n87-core-loss -f "99 kHz..101 kHz" -t "90 degC" --waveform sinusoidal
```

```python
import aipe_magnetics_database.api as db

n87 = db.get_material("TDK N87")
hits = db.find_measurements(material="TDK N87", quantity="core_loss", data_class="experimental_measurement",
                            frequency="100 kHz", temperature="90 degC")
table = db.get_table(hits[0]["id"], frequency="95 kHz..105 kHz", temperature="90 degC", waveform="sinusoidal")
print(n87["properties"]["initial_permeability"], table["rows"][0], db.provenance(hits[0]["id"])["license"])
```

Physical conditions always carry units (`"100 kHz"`, `"90 degC"`, `"50 kHz..200 kHz"`); bare numbers are rejected.

## Data and Documentation

Records are JSON/JSONL in AIPE Magnetic Data Schema v0.2: one record per line, sharded by source under
`data/normalized/<source>/`, consolidated in `data/canonical/`. Values are SI with the published unit kept as
`original`; a missing value is omitted or `null`, never zero. Every record carries its evidence (URL, commit or DOI,
locator), licence, quality flags and `data_class`: experimental measurements, manufacturer datasheet curves, derived
tables and fitted parameters are never mixed. A shortened, schema-valid excerpt of a committed record:

```json
{"schema_version":"0.2.0","id":"material.mas-tdk-n87-0015","kind":"magnetic_material","name":"TDK N87","synthetic":false,
 "license":"Apache-2.0","properties":{"grade":"N87","material_class":"ferrite_mnzn",
 "saturation_flux_density":[{"value":{"value":0.38980000000000004,"unit":"T"},"source_ref":"evidence.mas-source",
 "temperature":{"value":373.15,"unit":"K","original":{"value":100,"unit":"degC"}},"field":{"value":1210.0,"unit":"A/m"}}]},
 "evidence_refs":["evidence.mas-source"],"evidence":[{"id":"evidence.mas-source","kind":"source",
 "reference":"Power-Supply-Manufacturers-Association/MAS","description":"Third-party material catalogue, not independently tested by AIPE.",
 "created_at":"2026-11-02T20:52:36Z","review_status":"unreviewed","license":"Apache-2.0","locator":"data/core_materials.ndjson:L15",
 "version":"c33ccfec8e00e156d632c9a52b02bc1cfdf714dc"}],"quality":{"status":"normalized","flags":["third_party_unreviewed"]}}
```

**What the package distributes.** The wheel and the sdist contain the code (MIT) and the committed data of the sources
named above, each under its own licence: Apache-2.0, MIT, CC-BY-4.0 and, for the Paderborn LEA subtree, GPL-3.0-only.
The package licence expression is therefore `MIT AND Apache-2.0 AND CC-BY-4.0 AND GPL-3.0-only`, and
[LICENSING.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/LICENSING.md) lists every subtree; nothing is relicensed. Values are as published by their sources,
converted to SI and not reviewed by AIPE: read the provenance notes before relying on any value.

| Topic | Document |
| --- | --- |
| Python API, CLI and MCP tools; design view | [docs/api.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/api.md), [docs/design-view.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/design-view.md) |
| Data format and table layout | [docs/data-format.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/data-format.md), [docs/data-standard-v0.2.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/data-standard-v0.2.md) |
| Sources investigated and integrated | [docs/source-catalogue.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/source-catalogue.md), [docs/discovery-2026-11.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/discovery-2026-11.md) |
| Hugging Face dataset, publishing and pinned downloads | [docs/huggingface.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/huggingface.md) |
| Automated quality checks | [docs/quality-summary.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/quality-summary.md) |
| Provenance and limitations | [docs/provenance-and-limitations.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/provenance-and-limitations.md) |
| Licensing, data rights, contributing data | [LICENSING.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/LICENSING.md), [docs/contributing-data.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/contributing-data.md) |
| Re-running the importers | [docs/ingestion.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/ingestion.md) |

## Project Information

- Version 0.4.1 (`aipe-magnetics-database`), schema 0.2.0. Status: prototype; third-party values are unreviewed, and
  schema validation is not an experimental verification.
- Developer: Fulong Li, Spirit Connect / AIPE Labs.
- Licence: code under the [MIT licence](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/LICENSE). Data keep the licence of their source, and AIPE's own data layer is
  CC BY 4.0 ([LICENSING.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/LICENSING.md)).
- Changes: [CHANGELOG.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/CHANGELOG.md). Migrating from 0.2: [docs/migration-v0.3.md](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/v0.4.1/docs/migration-v0.3.md).
