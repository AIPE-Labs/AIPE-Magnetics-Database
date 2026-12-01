# Contributing measured data

Universities, manufacturers, companies, laboratories and individuals can contribute measurements of magnetic materials,
cores and wound components on the same terms. You do not need git: an issue form is enough.

## What you must state

- **Who** measured the data and who contributes them.
- **Your right to share them and the licence you grant**: CC BY 4.0 or CC0. No licence, no import: a source without an
  established licence is listed as a reference only, and its values are not redistributed
  ([source catalogue](source-catalogue.md)).
- **What was measured on**: manufacturer and exact material grade; for a core or component the shape, size and part
  number; the samples (number, identifiers, lot or date code where known).
- **The conditions of every value**: frequency, peak flux density, temperature, waveform and duty cycle, DC bias, and
  how each quantity is defined.
- **Method, setup and instruments**, and any processing between the instrument and the files.
- **Uncertainty** where known.
- **The original files**, unmodified, in an archive that gives them a DOI (for example Zenodo).

Missing values are left missing. Nobody estimates, interpolates or fills them in.

## Two ways in

| Way | For whom | What you do |
| --- | --- | --- |
| A. Issue form | anyone | deposit the files with a DOI, then open [Contribute measured magnetics data](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/issues/new?template=contribute-data.yml) |
| B. Pull request | contributors who use git | add the source to the registry and an importer with pinned SHA-256 digests, as described in [CONTRIBUTING.md](../CONTRIBUTING.md) and [ingestion.md](ingestion.md) |

## What happens to a contribution

Nothing is imported automatically; a person reviews every step.

| Status | Meaning |
| --- | --- |
| submitted | The issue is open. A maintainer checks the declarations, the licence on the deposit and that the DOI resolves, and lists the source in the [source catalogue](source-catalogue.md) as a reference. Without an established licence it stays there. |
| validated | A maintainer has written an importer that pins every original file by SHA-256 and converts the values to SI, keeping the published unit. The records pass the automatic checks (schema, references, units, conditions, checksums, quality checks). You are asked to confirm the result in the pull request before it is merged. No person has confirmed the values: the records are `experimental_measurement` with `review_status: unreviewed` and the flag `third_party_unreviewed`. |
| reviewed | A named maintainer has looked at the data and states what was checked. This is a plausibility and completeness check, not a repetition of your measurement. |

Contributed measurements are records of their own, with their own source id, licence and evidence. They are never
merged into manufacturer datasheet records, and suspect values are kept as contributed and flagged, never altered. The
original files are archived with the database (in this repository when small, otherwise in the Hugging Face dataset) at
the time of import. Publication on Hugging Face is a separate, manual step.

## Measurements that are most wanted

- Core loss over frequency, flux density and temperature for materials that have none here: most NiZn ferrites and many
  powder, amorphous and nanocrystalline materials (`aipe-magnetics-db view materials` shows what each material lacks).
- Loss under DC bias and under non-sinusoidal excitation, with the waveforms.
- Measurements above 1 MHz.
- Measured effective parameters or dimensions of cores, which no open source provides.

## Rights holders

If you hold rights in data that are in the database, or that are listed as a reference only, use
[Grant or clarify rights](https://github.com/AIPE-Labs/AIPE-Magnetics-Database/issues/new?template=grant-rights.yml) to
permit redistribution, set terms or a notice, correct values or ask for removal. A maintainer answers in the issue and
records the grant with the source.

## For maintainers

1. Check the form: declarations ticked, the deposit's licence equals the licence granted, the DOI resolves.
2. Add the source to `src/aipe_magnetics_database/ingest/registry.py` as `reference`, citing the issue.
3. If the licence permits redistribution, write the importer (`ingest/sources/<name>.py`, pinned SHA-256 per file,
   `data_class` `experimental_measurement`), run `aipe-magnetics-db refresh --source <id>`, `validate` and `quality`,
   and open a pull request that links the issue. Ask the contributor to confirm it there.
4. Record a rights grant in the registry entry (`license`, `redistribution`) with a link to the issue.
