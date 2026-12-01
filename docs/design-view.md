# Design view

The design view answers one question for every material and every core: *which of the quantities a magnetic design
needs are stored here, and where do they come from?* A design tool can then select materials and cores by data
availability instead of keeping a hand-picked list. It is read-only and available in the Python API, the CLI and the
MCP server.

Nothing is computed. The view performs no loss prediction, fitting, interpolation or geometry derivation; it reports
stored values and points to stored tables and fitted-model records. Fitted parameters are those a source published
(`data_class: fitted_parameters`) and stay apart from measurements.

## Status of a quantity

| status | meaning |
| --- | --- |
| `present` | stored with the conditions a design needs |
| `partial` | stored, with a shortcoming named in `reason` (for example a table whose rows are no longer retrievable) |
| `missing` | not stored; `reason` says why |
| `not_applicable` | the quantity does not exist for this kind of record (a core shape has no material) |

## Materials

| quantity | content | `present` when |
| --- | --- | --- |
| `saturation_flux_density` | values in T with temperature and field | at least one value states its temperature |
| `permeability` | initial permeability, permeability over temperature, pointers to permeability tables | a typed value or a retrievable table exists |
| `loss_model` | published fitted parameters: typed Steinmetz sets and model records with equation, coefficients and validity | a parameter set states its fitted frequency range (`partial` otherwise) |
| `core_loss_data` | pointers to core-loss tables over frequency, flux density and temperature; datasheet reference points | a retrievable table exists |
| `loss_factor_data`, `bh_curve_data`, `permittivity_data` | pointers to the tables | a retrievable table exists |
| `curie_temperature`, `density`, `resistivity`, `coercivity`, `remanence`, `recommended_frequency_range` | the stored value | stored |

A table pointer carries `id`, `quantity`, `data_class`, `source_id`, `license`, `row_count`, the condition ranges and
`rows`: `inline`, `local`, `huggingface` (in the pinned release) or `unavailable`. Read the rows with `get_table`.

## Cores

| quantity | content |
| --- | --- |
| `effective_parameters` | effective area, length, volume and minimum area, only where a source publishes them |
| `dimensions` | shape dimensions in m: nominal values and tolerance ranges (`partial` when only tolerance bounds exist) |
| `winding_window` | window area, bobbin window area, mean turn length |
| `mass` | core mass |
| `material` | the material records and their canonical material |
| `gapping` | gap lengths in m as published; an empty list is an ungapped set |

OpenMagnetics MAS publishes dimensions, not effective parameters, so `effective_parameters` is `missing` for all MAS
shapes and parts. This repository does not derive them; a design tool computes them from `dimensions`. The five curated
TDK cores carry datasheet effective parameters.

## Uses

`uses` states whether the quantities a named use needs are all `present`. The lists describe data availability only.

| record | use | requires |
| --- | --- | --- |
| material | `saturation_check` | `saturation_flux_density` |
| material | `inductance` | `permeability` |
| material | `core_loss_from_fitted_parameters` | `loss_model` |
| material | `core_loss_from_measured_tables` | `core_loss_data` |
| core | `magnetic_circuit_from_effective_parameters` | `effective_parameters` |
| core | `geometry_from_dimensions` | `dimensions` |
| core | `winding_design` | `winding_window` |

## Interfaces

```python
import aipe_magnetics_database.api as db

usable = db.list_material_views(use=["core_loss_from_fitted_parameters", "saturation_check"], loss_model="steinmetz")
n87 = db.material_view("TDK N87")          # quantities, uses, provenance
cores = db.list_core_views(material="TDK N87", kind="parts", has=["dimensions"], limit=20)
print(db.view_coverage()["materials"]["uses_complete"])
```

```sh
aipe-magnetics-db view coverage
aipe-magnetics-db view materials --use core_loss_from_fitted_parameters --loss-model steinmetz
aipe-magnetics-db view material "TDK N87"
aipe-magnetics-db view cores --material "TDK N87" --kind parts --has dimensions
aipe-magnetics-db view core "E 65/32/27"
```

MCP tools: `material_view`, `list_material_views`, `core_view`, `list_core_views`, `view_coverage`.

## Coverage of the current data

From `aipe-magnetics-db view coverage` (1,164 materials; 5 curated cores, 2,294 MAS shapes, 18,943 MAS parts):

| quantity | present | partial | missing |
| --- | --- | --- | --- |
| material `saturation_flux_density` | 1,130 | 0 | 34 |
| material `permeability` | 1,141 | 0 | 23 |
| material `loss_model` | 258 | 338 | 568 |
| material `core_loss_data` | 159 | 0 | 1,005 |
| material `bh_curve_data` | 217 | 81 | 866 |
| core `effective_parameters` | 5 | 0 | 21,237 |
| core `dimensions` (shapes) | 2,085 | 209 | 0 |
| core `dimensions` (parts, through their shape) | 15,667 | 3,276 | 0 |

The 338 `partial` loss models are manufacturer-specific forms (Magnetics, Micrometals, TDG, POCO) whose records state
no fitted frequency range. Stored architectures: `steinmetz` 258 materials, `magnetics` 131, `micrometals` 93, `tdg` 67,
`poco` 48, `roshen` 10. All of them come from OpenMagnetics MAS or the curated catalogue and are unreviewed.
