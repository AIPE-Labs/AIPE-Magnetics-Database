# Design view

The design view answers one question for every material and every core: *which of the quantities a magnetic design
needs are stored here, and where do they come from?* A design tool can then select materials and cores by data
availability instead of keeping a hand-picked list. It is read-only and available in the Python API, the CLI and the
MCP server. It reads the whole store (1,164 canonical materials, 21,237 MAS cores) and the five curated datasheet cores.

Nothing is computed. The view performs no loss prediction, fitting, interpolation or geometry derivation; it reports
stored values and points to stored tables and fitted-model records. Fitted parameters are those a source published
(`data_class: fitted_parameters`) and stay apart from measurements. The curated catalogue and its typed accessors
(`aipe_magnetics_database.database`, `Catalog.default()`) are unchanged.

## Interfaces

| Python (`aipe_magnetics_database.api`) | CLI (`aipe-magnetics-db view ...`) | MCP tool |
| --- | --- | --- |
| `material_view(query)` | `material <name or id>` | `material_view` |
| `list_material_views(query, manufacturer, material_class, source, has, use, loss_model)` | `materials [--has Q] [--use U] [--loss-model A] ...` | `list_material_views` (plus `limit`, `offset`) |
| `core_view(query)` | `core <name, part number or id>` | `core_view` |
| `list_core_views(query, family, manufacturer, material, kind, has, use, limit, offset)` | `cores [--kind all\|shapes\|parts\|curated] ...` | `list_core_views` |
| `view_coverage()` | `coverage` | `view_coverage` |

`has` names quantities that must be `present`; `use` names uses that must be complete; `loss_model` names a stored
fitted-model architecture. Unknown names are rejected. The constants are in `aipe_magnetics_database.view`:
`MATERIAL_QUANTITIES`, `CORE_QUANTITIES`, `MATERIAL_USES`, `CORE_USES`, `STATUSES`, `VIEW_ID`.

```python
import aipe_magnetics_database.api as db

rows = db.list_material_views(use=["sizing"], loss_model="steinmetz")   # Bsat, mu_i, density and a Steinmetz record
n87 = db.material_view("TDK N87")
toroids = db.list_core_views(family="t", kind="parts", material="TDK N87", has=["dimensions"], limit=20)
print(db.view_coverage()["materials"]["uses_complete"])
```

## Status of a quantity

Every quantity is an object with `status`; any status other than `present` comes with `reason`.

| status | meaning |
| --- | --- |
| `present` | stored with the conditions a design needs |
| `partial` | stored, with a shortcoming named in `reason` |
| `missing` | not stored; `reason` says why |
| `not_applicable` | the quantity does not exist for this kind of record (a core shape has no material) |

## Material view

```text
{ "view": "aipe.magnetics.design-view/0.1",
  "id": "material.canonical-tdk-n87", "name": "TDK N87", "grade": "N87", "material_class": "ferrite_mnzn",
  "quantities": { <quantity>: {"status": ..., ...}, ... },        # every name of MATERIAL_QUANTITIES, always
  "uses": { <use>: {"complete": bool, "requires": [...], "lacking": [...]}, ... },
  "provenance": { "typed_values_from": {"record", "source_id", "data_class", "license"},
                  "members": [...], "evidence": [...], "quality": {...}, "note": "..." } }
```

Typed values are v0.2 objects, copied unchanged from the record named in `provenance.typed_values_from`:
`{"value": {"value": 0.39, "unit": "T", "original": {...}}, "temperature": {"value": 373.15, "unit": "K"},
"field": {...}, "source_ref": "evidence.<id>"}`. `source_ref` names an entry of `provenance.evidence`
(reference, URL, version, licence, review status).

| quantity | fields besides `status` | `present` when |
| --- | --- | --- |
| `saturation_flux_density` | `values`: list of typed points (T) with `temperature` and, where given, `field` | at least one point states its temperature (`partial` otherwise) |
| `initial_permeability` | `value`: typed scalar | stored |
| `permeability_data` | `vs_temperature`: typed points; `tables`: table pointers (initial, complex, amplitude permeability) | points or a retrievable table exist |
| `loss_model` | `data_class` (`fitted_parameters`), `architectures`, `steinmetz_parameter_sets`, `models` | a parameter set states its fitted frequency range (`partial` otherwise) |
| `core_loss_data` | `tables`: pointers to loss tables over frequency, flux density, temperature; `reference_points`: typed datasheet points | a retrievable table exists (`partial`: reference points only, or rows not retrievable) |
| `loss_factor_data`, `bh_curve_data`, `permittivity_data` | `tables` | a retrievable table exists |
| `curie_temperature`, `density`, `resistivity`, `coercivity`, `remanence`, `recommended_frequency_range` | `value` | stored |

**Fitted loss parameters** come in two forms, kept apart:

- `steinmetz_parameter_sets`: the typed sets of the curated catalogue (10 materials). SI form
  `Pv [W/m^3] = k * f[Hz]^alpha * Bpk[T]^beta` with `k`, `alpha`, `beta`, fit `temperature`, `frequency_range`,
  `flux_density_range`, `temperature_range`, `basis`, `fit_metrics` and `source_ref`.
- `models`: the fitted-parameter records of a source (595 materials, all from OpenMagnetics MAS). Each has `id`,
  `architecture` (`steinmetz`, `magnetics`, `micrometals`, `tdg`, `poco`, `roshen`), `equation` (text as published, with
  units), `coefficients`, `validity` (`frequency_range` where the source states one), `source_id`, `license`, `flags`
  and `verification`: "published by the source; not re-fitted or verified by AIPE". The MAS `steinmetz` form is
  `Pv = k * f^alpha * Bpk^beta * (ct0 - ct1*T + ct2*T^2)` (f in Hz, B in T, T in degC) with one coefficient set per
  frequency range (`minimumFrequency`, `maximumFrequency`); it is not the typed form above.

**Table pointer**: `{"id", "quantity", "data_class", "source_id", "license", "row_count", "rows", "conditions",
"flags"}`. `conditions` gives the covered ranges (`frequency` in Hz, `flux_density_peak` in T, `temperature` in K,
`dc_bias_field` in A/m, each `{min, max, unit}`; `waveforms`). `rows` is `inline`, `local`, `huggingface` (in the pinned
release; needs a download) or `unavailable`. Read rows with `get_table(id, ...)`. `data_class` tells measurements
(`experimental_measurement`) from datasheet curves (`manufacturer_datasheet`).

`list_material_views` returns one compact row per material: `id`, `name`, `material_class`, `status` (quantity ->
status), `loss_model_architectures`, `uses` (use -> bool).

## Core view

```text
{ "view": ..., "id": "core.mas-part-00001", "name": "E 100/60/28 - 3C90 - Ungapped", "part_number": "E100/60/28-3C90",
  "kind": "part" | "shape" | "curated_core", "family": "e", "family_subtype": null, "manufacturer": "Ferroxcube",
  "shape": {"id": "core.mas-shape-00142", "name": "E 100/60/28"},      # parts only
  "answered_by": {"record": <id>, "source_id": ..., "kind": ..., "also_matches": [<id>]},   # which record answered
  "quantities": { ... every name of CORE_QUANTITIES ... }, "uses": { ... },
  "provenance": {"source_id", "license", "data_class", "evidence": [...], "quality": {...}} }
```

| quantity | fields besides `status` |
| --- | --- |
| `effective_parameters` | `values`: `effective_area`, `effective_length`, `effective_volume`, `minimum_area` (typed, SI), `data_class`; only where a source publishes them |
| `dimensions` | MAS: `unit` (`m`), `names` (all dimension letters of the record), `nominal_names`, `nominal` (letter -> m), `tolerance_range` (letter -> `{minimum_m, maximum_m}`), `shape_record`, `flags`. Curated: `names`, `values` (typed, AIPE outline names), `basis` |
| `winding_window` | `values`: `window_area`, `bobbin_window_area`, `mean_turn_length` |
| `mass` | `value` |
| `material` | `materials`: `{record, canonical, name}` per material reference |
| `gapping` | MAS parts: `gaps` (as published: `type`, `length` in m; an empty list is an ungapped set), `number_stacks`. Curated: `air_gap_options` |

`family_subtype` (top level, next to `family`; also a column of `list_core_views`) is the MAS field `familySubtype` of
the shape, as a string exactly as MAS states it, or `null` where MAS gives none. It is not interpreted here: its
meaning is defined per family by the upstream (OpenMagnetics) model, which uses it to choose the geometry of a family's
variants when it computes effective parameters. MAS gives one for 111 shapes: `rm` 45 (values 1 to 4), `p` 40 (1 to 4),
`ur` 15 (1 to 4), `efd` 6 (1, 2) and `pm` 5 (1, 2). A part has the subtype of its shape. Its provenance is that of the
shape record (same upstream file and line as the dimensions). It is not repeated inside `quantities.dimensions`.

`null` means that the record which answered gives no subtype, not that the core has none. A part gets the subtype
through the explicit shape reference in its record (all 1,507 parts of the five families have one). A curated core
declares no MAS shape, so it is `null`, and nothing is matched by name. One case exists today: `core_view("PM 87/70")`
resolves to the curated record `core.tdk-pm87-70` (`family_subtype: null`), while the MAS shape of the same name,
`core.mas-shape-00225`, has subtype `2`. `answered_by.also_matches` names that shape; ask for it by id to read the
subtype. The MAS shape record is the place where a subtype is stated.

The five MAS PM shapes carry an angle `alpha` (120 degrees for three, 90 for two) in their upstream dimensions. Since
0.5.0 the records keep it in `angles_deg`, not in the map named `dimensions_nominal_m`; the view reports it as
`dimensions.angles_deg`, as before. MAS publishes
radii only for some shapes (`R1`, `R2` for 5 U shapes, `r1` for 24 P shapes, `R` for 34 RM shapes); the importer copies
every dimension the source gives, so E, ETD and the other families have none upstream.

`dimensions` is `present` when every dimension letter of the record has a nominal value, and `partial` when some or
all letters have tolerance bounds only (no midpoint is inferred). A part takes its dimensions from its shape.

OpenMagnetics MAS publishes dimensions, not effective parameters, so `effective_parameters`, `winding_window` and
`mass` are `missing` for all 21,237 MAS shapes and parts. This repository does not derive them; a design tool computes
them from `dimensions`. **Check set:** only the five curated TDK cores carry datasheet effective parameters
(`data_class: manufacturer_datasheet`): E 65/32/27, E 70/33/32, ETD 59/31/22, PM 87/70 and UU 93/152/30. That is all
a design tool can test a computed Ae / le / Ve against from this repository.

A curated core answers a query by name before a MAS record of the same name (`E 65/32/27`); `answered_by` then
lists the MAS record under `also_matches`, and that record is reachable by its id.

### Basis of the curated outline dimensions

The curated records do not state whether an outline dimension is nominal or a tolerance limit (`basis`). Comparing each
stored value with the tolerance range MAS gives for the shape of the same name shows what it is (values in mm; this is
a comparison between two stored sources, the datasheet drawings were not re-read):

| curated core | MAS shape | stored value against the MAS range [min, max] | reading |
| --- | --- | --- | --- |
| E 65/32/27 | `core.mas-shape-00135` | height 32.8 = max of [32.2, 32.8]; depth 27.4 = max of [26.6, 27.4]; centre leg 20.0 = max of [19.3, 20.0]; window height 22.2 = min of [22.2, 23.0]; window width 44.2 = min of [44.2, 45.7]; length 65.0 inside [63.8, 66.5] | limit values |
| E 70/33/32 | `core.mas-shape-00136` | height 33.2 = max of [32.7, 33.2]; depth 32.0 = max of [31.2, 32.0]; centre leg 22.0 = max of [21.3, 22.0]; window height 21.9 = min of [21.9, 22.6]; window width 48.0 = min of [48.0, 49.5]; length 70.5 = midpoint of [69.5, 71.5] | limit values |
| ETD 59/31/22 | `core.mas-shape-00064` | height 31.2 = max of [30.8, 31.2]; depth 22.1 = max of [21.2, 22.1]; centre leg 22.1 = max of [21.2, 22.1]; window height 22.0 = min of [22.0, 22.9]; window width 43.6 = min of [43.6, 45.8]; length 59.8 = midpoint of [58.4, 61.2] | limit values |
| PM 87/70 | `core.mas-shape-00225` | diameter 87.0 = max of [84.0, 87.0]; centre post 31.7 = max of [30.7, 31.7]; centre hole 8.5 = min of [8.5, 8.8]; total height 70.0 = 2 x max of [34.6, 35.0]; window height 48.0 = 2 x min of [24.0, 24.4] | limit values |
| UU 93/152/30 | `core.mas-shape-00341` (U 93/76/30) | length 93.0, height 76.0, depth 30.0 and single-U window height 48.0 equal the MAS nominal values and the midpoints of [91.2, 94.8], [75.0, 77.0], [29.4, 30.6], [46.2, 49.8]; window width 34.6 = the MAS minimum (no maximum given); leg width 28.0 has no MAS counterpart | nominal, except the window width |

So four of the five curated cores store the base values of one-sided tolerances: the largest ferrite and the smallest
window. An effective area computed from them as if they were nominal comes out too large (about 5 % for the two E
cores); the midpoints of the MAS ranges do not have this bias. As a check set for computed Ae, le and Ve, use the
datasheet effective parameters of the curated core together with the MAS dimensions of the same shape, or treat the
curated dimensions as limits. Only UU 93/152/30 has curated dimensions that can be used as nominal.

**Proposed for a later release (not done; it changes curated records, which are pinned byte for byte):** store each
curated outline dimension with its tolerance as printed on the datasheet (value with upper and lower deviation, or
minimum and maximum), re-read from the cited drawings, and let the view report `nominal`, `minimum` and `maximum` for
curated cores in the same form as for MAS shapes.

`list_core_views` returns `id`, `name`, `part_number`, `kind`, `family`, `manufacturer`, `source_id`,
`dimension_names`, `nominal_dimension_names`, `status`, `uses`.

## Uses

`uses` states whether the quantities a named use needs are all `present`. The lists describe data availability only;
they say nothing about the suitability of a material.

| record | use | requires |
| --- | --- | --- |
| material | `saturation_check` | `saturation_flux_density` |
| material | `inductance` | `initial_permeability` |
| material | `sizing` | `saturation_flux_density`, `initial_permeability`, `density` |
| material | `core_loss_from_fitted_parameters` | `loss_model` |
| material | `core_loss_from_measured_tables` | `core_loss_data` |
| core | `magnetic_circuit_from_effective_parameters` | `effective_parameters` |
| core | `geometry_from_dimensions` | `dimensions` |
| core | `winding_design` | `winding_window` |

## Coverage of the current data

`view_coverage()` returns, for materials and for curated cores, shapes and parts: `count`, per quantity the number of
records per status, and `uses_complete`; `materials.loss_model_architectures`; and `cores.families` (per family:
`shapes`, `shapes_with_complete_nominal_dimensions`, `parts`, `parts_with_complete_nominal_dimensions`,
`curated_cores_with_datasheet_effective_parameters`, `nominal_dimension_sets`).

Materials (1,164):

| quantity | present | partial | missing |
| --- | --- | --- | --- |
| `saturation_flux_density` | 1,130 | 0 | 34 |
| `initial_permeability` | 789 | 0 | 375 |
| `permeability_data` | 430 | 0 | 734 |
| `density` | 1,016 | 0 | 148 |
| `loss_model` | 258 | 338 | 568 |
| `core_loss_data` | 159 | 0 | 1,005 |
| `bh_curve_data` | 217 | 81 | 866 |

Stored loss-model architectures: `steinmetz` 258 materials, `magnetics` 131, `micrometals` 93, `tdg` 67, `poco` 48,
`roshen` 10. The 338 `partial` entries are manufacturer-specific forms whose records state no fitted frequency range.
674 materials are complete for `sizing`; 95 of them also have a `steinmetz` record, 344 a record of any architecture,
and 30 a core-loss table.

Cores, by family (MAS shapes and parts; a part has complete nominal dimensions when its shape has):

| family | shapes | with complete nominal dimensions | parts | with complete nominal dimensions | curated cores with datasheet Ae, le, Ve |
| --- | --- | --- | --- | --- | --- |
| `t` (toroid) | 1,292 | 1,292 | 12,371 | 12,371 | 0 |
| `e` | 106 | 31 | 1,999 | 463 | 2 |
| `rm` | 45 | 0 | 653 | 0 | 0 |
| `eq` | 48 | 43 | 651 | 574 | 0 |
| `pq` | 38 | 8 | 638 | 23 | 0 |
| `p` | 40 | 13 | 587 | 25 | 0 |
| `etd` | 10 | 0 | 385 | 0 | 1 |
| `ep` | 14 | 5 | 340 | 111 | 0 |
| `planarE` | 14 | 0 | 314 | 0 | 0 |
| `efd` | 6 | 0 | 204 | 0 | 0 |
| `planarER` | 24 | 5 | 190 | 3 | 0 |
| `lp` | 8 | 8 | 136 | 136 | 0 |
| `er` | 21 | 2 | 130 | 4 | 0 |
| `u` | 44 | 0 | 83 | 0 | 1 |
| `ec` | 6 | 0 | 76 | 0 | 0 |
| `epx` | 4 | 0 | 61 | 0 | 0 |
| `pm` | 5 | 0 | 43 | 0 | 1 |
| `c` | 124 | 124 | 37 | 37 | 0 |
| `ur` | 15 | 0 | 20 | 0 | 0 |
| `eer` | 7 | 0 | 12 | 0 | 0 |
| `planarEL` | 15 | 0 | 7 | 0 | 0 |
| `drum` | 182 | 179 | 4 | 4 | 0 |
| `drumRing` | 91 | 91 | 2 | 2 | 0 |
| `ui`, `ei`, `rs`, `ds`, `hs`, `epc`, `pqi`, `drumSemishielded`, `ut` (no parts) | 135 | 103 | 0 | 0 | 0 |
| total | 2,294 | 1,904 | 18,943 | 13,753 | 5 |

The 390 shapes without complete nominal dimensions have tolerance ranges for all (209) or some (181) letters. Families
such as `rm`, `etd`, `efd`, `pm` and `u` have tolerance ranges only.
