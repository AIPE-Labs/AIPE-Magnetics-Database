# Provenance, licensing and scientific limitations

## What a record guarantees

- The value is the upstream value (converted to SI with the original retained); the upstream file is identified by
  URL, commit / DOI, locator and SHA-256.
- The record validates against schema v0.2 and its references resolve. **This is not an experimental verification.**
  `review_status` is `unreviewed` for every third-party record.

## Data classes are never mixed

Experimental measurements, manufacturer datasheet curves, manufacturer-tool exports, values derived from measurements
and fitted parameters are separate records with an explicit `data_class`; canonical materials copy properties from a
single member, never a blend. No model prediction is stored in the Database.

## Known limitations and flags

| Topic | Handling |
| --- | --- |
| MAS values come largely from manufacturer datasheets (digitised by OpenMagnetics) | MAS is Apache-2.0, but that licence cannot grant rights the manufacturers never gave; records keep the datasheet URL and `third_party_unreviewed`. Rights holders may request removal (open an issue). |
| MAS Curie temperatures | often a datasheet bound (">= 210 degC"); `curie_temperature_may_be_bound` |
| MAS Steinmetz fits | no single fit temperature (temperature polynomial ct0-ct2): kept as `model_metadata`, not converted into AIPE Steinmetz sets |
| MAS shapes | tolerance ranges only; no midpoints, no Ae/le/Ve derived; 3 inverted ranges kept verbatim (`upstream_dimension_range_inverted`) |
| MAS parts | no effective parameters published (`no_effective_parameters`) |
| MAS PM shapes (5) | the angle `alpha` (120 or 90 degrees) is kept in `angles_deg` since 0.5.0; until 0.4.2 it was in `dimensions_nominal_m`, a map named for metres |
| MAS import as a whole | not reproducible from upstream today: the pinned Git LFS object `advanced_core_materials.ndjson` is no longer served, so the materials, loss models, tables and parts of MAS can only be verified against their pinned hashes, not regenerated. Only the shape shard can be regenerated (`python -m aipe_magnetics_database.ingest.sources.mas shapes`), which is why its records carry importer version 0.5.0 and every other record 0.3.0 |
| Curated TDK cores (E 65/32/27, E 70/33/32, ETD 59/31/22, PM 87/70) | outline dimensions are the base values of one-sided datasheet tolerances (largest ferrite, smallest window), not nominal midpoints, and the records do not say so; see [design-view.md](design-view.md#basis-of-the-curated-outline-dimensions). Storing value and tolerance is proposed for a later release |
| MAS 3C94 B-H loop | |B| up to 509.7 indicates mT stored as T upstream; kept and flagged `suspected_unit_error_flux_density` |
| MAS complex permeability | 9,552 rows with negative components kept, record flagged |
| MAS `origin = MagNet` loss points | 27,588 rows; each matches a Princeton row (match fraction 1.0) -> `duplicate` |
| Princeton MagNet | frequency is a 10 Hz Welch estimate (query ranges); temperature is the oil-bath set point; DC bias `round(mean H)` with small negative values (5,307 rows, flag `dc_bias_small_negative_values`) |
| Paderborn LEA | GPL-3.0-only subtree with LICENSE + NOTICE; MagNet-derived permeability = `derived_view`; TDK MDT copies in `datasheet/` not imported; B-H files N27/N30/T37 in mT converted with `unit_reinterpreted_mT`; 46 isolated mT rows excluded; T37 B-H flagged as probable copy of N30; upstream pyproject says MIT, LICENSE says GPL-3.0 (LICENSE treated as authoritative) |
| HEFMAG, Zenodo 21626116 | temperature and DC bias not stated (`temperature_not_stated`); loss as J/m^3 per cycle |
| Identical tables in different MAS materials | 14 groups kept as primary and flagged `identical_table_in_other_material` |
| MAS B-H loops (81 tables, 1,480,706 points; ACME, DMEGC and Sinomag datasheet curves) | rows not available: they were too large for Git, and the upstream Git LFS file they were generated from (`advanced_core_materials.ndjson`) is no longer served at the pinned commit or at `main` (checked 2026-11-27). The records keep row count and SHA-256, so a recovered copy can be verified; the Hugging Face `measurements` table marks them `rows_published = false` |

## Open proposals (not implemented)

**Thermal conductivity for all material classes.** The physical-property library
(`src/aipe_magnetics_database/data/reference/physical-properties.json`) has a thermal conductivity for `ferrite_mnzn`
and `ferrite_nizn` only, so a thermal calculation has nothing to read for `powder_alloy`, `nanocrystalline`, `amorphous`
and `silicon_steel` materials.

1. Class-typical entries for those four classes, in the same form as the ferrite ones: typical value, lower and upper
   bound, basis and a cited source, with a `material_class_map` line each. Suitable sources are manufacturers'
   general-data or application documents for powder cores, for nanocrystalline and amorphous ribbon, and for electrical
   steel. No entry is added without a source that a person has read. Tape-wound cores conduct heat differently along
   the ribbon and across the stack, so an entry must state the direction.
2. Per-material values: OpenMagnetics MAS carries `heatConductivity` for 259 of its 1,137 materials and `heatCapacity`
   for 251 (MnZn 108, powder 79, NiZn 64, amorphous 3, other 5; no nanocrystalline or silicon-steel material). The
   importer does not map them (they are listed in `unmapped_fields`). Importing them needs a place in the record
   standard, an inspection of the upstream values and units first, a new importer version and a regenerated MAS subtree,
   so it is a data release of its own.
3. The design view would then report a `thermal` quantity: `present` (per-material value from a source), `partial`
   (class-typical value only) or `missing`.

**Curated outline dimensions with their tolerances**: see
[design-view.md](design-view.md#basis-of-the-curated-outline-dimensions).

Never use these data beyond their recorded condition ranges without your own validation; the Database neither
interpolates nor extrapolates.

## Licences of committed data

| Directory | Licence | Obligations |
| --- | --- | --- |
| `data/normalized/mas` | Apache-2.0 (MAS) | keep attribution and `data/raw/mas/LICENSE.upstream.md` |
| `data/normalized/princeton-magnet` | MIT | keep the MIT notice; cite the MagNet TPEL papers |
| `data/normalized/paderborn-lea`, `data/raw/paderborn-lea` | GPL-3.0-only | copyleft subtree: LICENSE, NOTICE, source offer |
| `data/normalized/hefmag`, `data/normalized/zenodo-smc-ferrite-triangular`, matching `data/raw/` | CC-BY-4.0 | attribution (citation in the dataset record) |
| curated catalogue (package) | NOASSERTION | transcribed datasheet values with locators |
