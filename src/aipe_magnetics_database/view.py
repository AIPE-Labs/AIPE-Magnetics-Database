"""Design view: what a designer needs from each material and core, and whether it is stored (read-only).

For every canonical material and every core the view lists a fixed set of quantities. Each quantity has

* ``status``: ``present`` (stored with the conditions a design needs), ``partial`` (stored, but with a stated
  shortcoming), ``missing`` (not stored; ``reason`` says why) or ``not_applicable``;
* the stored values with their units, or pointers to the measurement tables / fitted-model records that hold them;
* provenance: source id, data class, licence and the evidence the values cite.

``uses`` states, per named use, whether the quantities that use needs are all ``present``, so that a design tool can
filter on data availability instead of keeping a hand-picked list. The requirement lists are :data:`MATERIAL_USES` and
:data:`CORE_USES`; they describe data availability only and are no statement about the suitability of a material.

Nothing is computed here: no loss prediction, fitting, interpolation or derived geometry. Fitted parameters are the
ones a source published (``data_class`` ``fitted_parameters``) and are never mixed with measurements. Effective core
parameters (Ae, le, Ve) are reported only where a source publishes them; they are not derived from dimensions.
"""

from __future__ import annotations

import functools
from pathlib import Path
from typing import Any, Iterable

from aipe_magnetics_database.common.errors import DataNotFoundError, InvalidInputError
from aipe_magnetics_database.store import MagneticDatabase, open_database

VIEW_ID = "aipe.magnetics.design-view/0.1"
STATUSES = ("present", "partial", "missing", "not_applicable")

LOSS_TABLES = ("core_loss", "mass_core_loss", "energy_loss", "energy_loss_and_permeability")
PERMEABILITY_TABLES = ("initial_permeability", "complex_permeability", "amplitude_permeability", "energy_loss_and_permeability")
MATERIAL_TABLE_QUANTITIES = {
    "core_loss_data": LOSS_TABLES,
    "loss_factor_data": ("loss_factor",),
    "bh_curve_data": ("bh_curve",),
    "permittivity_data": ("complex_permittivity", "dielectric_properties"),
}
SCALARS = ("curie_temperature", "density", "resistivity", "coercivity", "remanence", "recommended_frequency_range")
MATERIAL_QUANTITIES = ("saturation_flux_density", "initial_permeability", "permeability_data", "loss_model", *MATERIAL_TABLE_QUANTITIES, *SCALARS)
CORE_QUANTITIES = ("effective_parameters", "dimensions", "winding_window", "mass", "material", "gapping")

MATERIAL_USES: dict[str, tuple[str, ...]] = {
    "saturation_check": ("saturation_flux_density",),
    "inductance": ("initial_permeability",),
    "sizing": ("saturation_flux_density", "initial_permeability", "density"),
    "core_loss_from_fitted_parameters": ("loss_model",),
    "core_loss_from_measured_tables": ("core_loss_data",),
}
CORE_USES: dict[str, tuple[str, ...]] = {
    "magnetic_circuit_from_effective_parameters": ("effective_parameters",),
    "geometry_from_dimensions": ("dimensions",),
    "winding_design": ("winding_window",),
}

ANGLE_NAMES = ("alpha",)  # angular entries among the MAS shape dimensions, in degrees
_EFFECTIVE = ("effective_area", "effective_length", "effective_volume", "minimum_area")
_WINDOW = ("window_area", "bobbin_window_area", "mean_turn_length")


def _missing(reason: str) -> dict[str, Any]:
    return {"status": "missing", "reason": reason}


def _uses(quantities: dict[str, Any], uses: dict[str, tuple[str, ...]]) -> dict[str, Any]:
    out = {}
    for name, needs in uses.items():
        lacking = [q for q in needs if quantities[q]["status"] != "present"]
        out[name] = {"complete": not lacking, "requires": list(needs), "lacking": lacking}
    return out


class DesignView:
    """Design view over one :class:`~aipe_magnetics_database.store.MagneticDatabase` (indexes are built once, lazily)."""

    def __init__(self, db: MagneticDatabase):
        self.db = db

    # -- indexes -------------------------------------------------------------------------------------------
    @functools.cached_property
    def _canonical_of(self) -> dict[str, dict[str, Any]]:
        return {m["record"]: r for r in self.db._canonical_materials for m in r["extensions"]["aipe.canonical"]["members"]}

    @functools.cached_property
    def _tables_of(self) -> dict[str, list[dict[str, Any]]]:
        out: dict[str, list[dict[str, Any]]] = {}
        for e in self.db._measurement_index:
            if e["status"] == "primary" and e["material"]:
                out.setdefault(e["material"], []).append(e)
        return out

    @functools.cached_property
    def _models_of(self) -> dict[str, list[dict[str, Any]]]:
        out: dict[str, list[dict[str, Any]]] = {}
        for r in self.db._loss_models:
            for canon in {self._canonical_of[ref]["id"] for ref in r["properties"].get("material_refs", []) if ref in self._canonical_of}:
                out.setdefault(canon, []).append(r)
        return out

    @functools.cached_property
    def _shapes(self) -> dict[str, dict[str, Any]]:
        return {r["id"]: r for r in self.db._cores if not r["id"].startswith("core.mas-part-")}

    @functools.cached_property
    def _curated_cores(self) -> list[dict[str, Any]]:
        from aipe_magnetics_database.ingest.pipeline import curated_records
        return [r | {"_source": "aipe_curated"} for r in curated_records() if r["kind"] == "core_geometry" and not r["synthetic"]]

    @functools.cached_property
    def _curated_families(self) -> dict[str, str | None]:
        from aipe_magnetics_database.ingest.pipeline import curated_records
        return {r["id"]: r["properties"].get("shape") for r in curated_records() if r["kind"] == "core_family"}

    def _rows_location(self, entry: dict[str, Any]) -> str:
        """Where the rows of a table are: ``inline``, ``local``, ``huggingface`` (pinned release) or ``unavailable``."""
        if not entry.get("rows_file"):
            return "inline"
        directory = self.db.source_indexes[entry["source_id"]]["_directory"]
        if (self.db.normalized / directory / entry["rows_file"]).is_file():
            return "local"
        hub = self.db.hub
        remote = hub.table_path(entry["source_id"], entry["rows_file"]) if hub is not None else None
        return "huggingface" if remote is not None and hub.has(remote) else "unavailable"

    def _table(self, entry: dict[str, Any]) -> dict[str, Any]:
        return {"id": entry["id"], "quantity": entry["quantity"], "data_class": entry["data_class"], "source_id": entry["source_id"],
                "license": entry["license"], "row_count": entry["row_count"], "rows": self._rows_location(entry),
                "conditions": entry["conditions"], "flags": entry.get("flags", [])}

    # -- materials -----------------------------------------------------------------------------------------
    def _tables_quantity(self, tables: list[dict[str, Any]], what: str, extra: dict[str, Any] | None = None) -> dict[str, Any]:
        extra = extra or {}
        if not tables and not extra:
            return _missing(f"no {what} is stored for this material")
        out: dict[str, Any] = {"status": "present", **extra, "tables": tables}
        if not any(t["rows"] != "unavailable" for t in tables):
            out["status"] = "partial"
            out["reason"] = (f"the rows of every {what} table are no longer retrievable (described only)" if tables
                             else "single reference points only; no table over frequency, flux density and temperature")
        return out

    def _material_quantities(self, canon: dict[str, Any]) -> dict[str, Any]:
        props = canon["properties"]
        tables = [self._table(e) for e in self._tables_of.get(canon["id"], [])]

        def of(names: Iterable[str]) -> list[dict[str, Any]]:
            return [t for t in tables if t["quantity"] in names]

        q: dict[str, Any] = {}
        bsat = props.get("saturation_flux_density") or []
        if not bsat:
            q["saturation_flux_density"] = _missing("no saturation flux density is stored for this material")
        else:
            q["saturation_flux_density"] = {"status": "present", "values": bsat}
            if not any(p.get("temperature") for p in bsat):
                q["saturation_flux_density"] |= {"status": "partial", "reason": "no value states its temperature"}

        q["initial_permeability"] = ({"status": "present", "value": props["initial_permeability"]} if props.get("initial_permeability")
                                     else _missing("no initial permeability value is stored (see permeability_data for curves)"))
        points = {"vs_temperature": props["permeability_vs_temperature"]} if props.get("permeability_vs_temperature") else None
        q["permeability_data"] = self._tables_quantity(of(PERMEABILITY_TABLES), "permeability", points)
        if points:
            q["permeability_data"].pop("reason", None)
            q["permeability_data"]["status"] = "present"

        sets = props.get("steinmetz_parameter_sets") or []
        models = [{"id": r["id"], "architecture": r["properties"]["architecture"], "data_class": "fitted_parameters",
                   "equation": r["properties"]["inference_config"]["equation"], "coefficients": r["properties"]["inference_config"]["coefficients"],
                   "validity": r["properties"].get("validity"), "source_id": r["_source"], "license": r["license"],
                   "verification": "published by the source; not re-fitted or verified by AIPE",
                   "flags": r.get("quality", {}).get("flags", [])} for r in self._models_of.get(canon["id"], [])]
        if not sets and not models:
            q["loss_model"] = _missing("no fitted loss-model parameters are published for this material by any integrated source; "
                                       "fitting is outside this data service")
        else:
            q["loss_model"] = {"status": "present", "data_class": "fitted_parameters", "architectures": sorted({m["architecture"] for m in models} |
                                                                                                            ({"steinmetz"} if sets else set())),
                               "steinmetz_parameter_sets": sets, "models": models,
                               "note": "steinmetz_parameter_sets are the typed sets of the curated catalogue (k, alpha, beta in SI with "
                                       "fit temperature and ranges; each cites its evidence in source_ref); models are the fitted-parameter "
                                       "records of a source, with the equation text as published"}
            if not any(s.get("frequency_range") for s in sets) and not any((m["validity"] or {}).get("frequency_range") for m in models):
                q["loss_model"] |= {"status": "partial", "reason": "no parameter set states the frequency range it was fitted for"}

        points = props.get("loss_reference_points") or []
        for name, names in MATERIAL_TABLE_QUANTITIES.items():
            extra = {"reference_points": points} if name == "core_loss_data" and points else None
            q[name] = self._tables_quantity(of(names), name.removesuffix("_data").replace("_", " "), extra)
        for name in SCALARS:
            q[name] = {"status": "present", "value": props[name]} if props.get(name) else _missing(f"no {name.replace('_', ' ')} is stored")
        return q

    def material(self, query: str) -> dict[str, Any]:
        """Design view of one canonical material (id, name such as ``TDK N87``, member record id or unique grade)."""
        canon = self.db.material(query)
        ext = canon["extensions"]["aipe.canonical"]
        quantities = self._material_quantities(canon)
        typed_from = next((m for m in ext["members"] if m["record"] == ext["properties_from"]), None)
        return {
            "view": VIEW_ID, "id": canon["id"], "name": canon["name"], "grade": canon["properties"].get("grade"),
            "material_class": canon["properties"].get("material_class"), "quantities": quantities, "uses": _uses(quantities, MATERIAL_USES),
            "provenance": {
                "typed_values_from": typed_from or {"record": ext["properties_from"]},
                "note": "values of saturation_flux_density, permeability (typed), steinmetz_parameter_sets, reference_points and the scalar "
                        "quantities are copied unchanged from that record and cite an entry of 'evidence' in source_ref; tables and fitted "
                        "models name their own source_id, data_class and license",
                "members": ext["members"], "evidence": canon.get("evidence", []), "quality": canon.get("quality"),
            },
        }

    def _material_row(self, canon: dict[str, Any]) -> dict[str, Any]:
        quantities = self._material_quantities(canon)
        return {"id": canon["id"], "name": canon["name"], "material_class": canon["properties"].get("material_class"),
                "status": {k: v["status"] for k, v in quantities.items()},
                "loss_model_architectures": quantities["loss_model"].get("architectures", []),
                "uses": {k: v["complete"] for k, v in _uses(quantities, MATERIAL_USES).items()}}

    def materials(self, *, query: str | None = None, manufacturer: str | None = None, material_class: str | None = None, source: str | None = None,
                  has: Iterable[str] | None = None, use: Iterable[str] | None = None, loss_model: str | None = None) -> list[dict[str, Any]]:
        """Compact rows (status per quantity, completeness per use) of the materials that pass the filters.

        ``has`` names quantities that must be ``present``; ``use`` names uses that must be complete; ``loss_model`` names a
        fitted-model architecture (``steinmetz``, ``magnetics``, ...) that must be stored."""
        has, use = _names(has, MATERIAL_QUANTITIES, "has"), _names(use, MATERIAL_USES, "use")
        out = []
        for canon in self.db.materials(query=query, manufacturer=manufacturer, material_class=material_class, source=source):
            row = self._material_row(canon)
            if all(row["status"][q] == "present" for q in has) and all(row["uses"][u] for u in use) and \
                    (loss_model is None or loss_model in row["loss_model_architectures"]):
                out.append(row)
        return out

    # -- cores ---------------------------------------------------------------------------------------------
    def _core_quantities(self, rec: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        """``(header, quantities)`` of a core record (MAS shape, MAS part or curated datasheet core)."""
        props, mas = rec["properties"], rec.get("extensions", {}).get("aipe.mas")
        q: dict[str, Any] = {}
        if mas is None:  # curated datasheet transcription: typed values
            header = {"kind": "curated_core", "family": self._curated_families.get(props.get("family_ref")), "family_subtype": None,
                      "manufacturer": None,
                      "shape": None}
            for name, fields in (("effective_parameters", _EFFECTIVE), ("winding_window", _WINDOW)):
                found = {k: props[k] for k in fields if props.get(k)}
                lacking = [k for k in fields if k not in found and k != "window_area"]
                q[name] = (_missing(f"no {name.replace('_', ' ')} is stored") if not found
                           else {"status": "present", "data_class": "manufacturer_datasheet", "values": found})
                if found and lacking:
                    q[name] |= {"status": "partial", "reason": f"not stored: {', '.join(lacking)}"}
            dims = (props.get("dimensions") or {}).get("values") or {}
            q["dimensions"] = ({"status": "present", "names": sorted(dims), "nominal_names": sorted(dims), "naming": "AIPE outline names",
                                "basis": "datasheet outline values as transcribed; the record does not state whether a value is "
                                         "nominal or a tolerance limit",
                                "values": dims} if dims else _missing("no dimensions are stored"))
            q["mass"] = {"status": "present", "value": props["mass"]} if props.get("mass") else _missing("no mass is stored")
            gaps = props.get("air_gap_options") or []
            q["gapping"] = {"status": "present", "air_gap_options": gaps} if gaps else _missing("no air-gap options are stored")
        else:
            is_part = rec["id"].startswith("core.mas-part-")
            shape = self._shapes.get(mas.get("shape_ref")) if is_part else rec
            smas = shape["extensions"]["aipe.mas"] if shape else {}
            # family_subtype: the MAS value of the shape, uninterpreted (its meaning is defined per family by the upstream model)
            header = {"kind": "part" if is_part else "shape", "family": smas.get("family"), "family_subtype": smas.get("family_subtype"),
                      "manufacturer": mas.get("manufacturer"),
                      "shape": {"id": shape["id"], "name": shape["name"]} if is_part and shape else None}
            q["effective_parameters"] = _missing("the source (MAS) publishes no effective area, length or volume for its cores; they are not "
                                                 "derived here - compute them from 'dimensions' in the design tool")
            q["winding_window"] = _missing("the source (MAS) publishes no window area or mean turn length; not derived here")
            q["mass"] = _missing("the source (MAS) publishes no core mass")
            nominal, ranges = dict(smas.get("dimensions_nominal_m") or {}), smas.get("dimensions_range_m") or {}
            # MAS gives the angle of PM shapes as a nominal "dimension"; the records keep it in the metre-named map
            # records since importer 0.5.0 keep angles in angles_deg; older data stores had them among the nominal lengths
            angles = dict(smas.get("angles_deg") or {}) | {k: nominal.pop(k) for k in ANGLE_NAMES if k in nominal}
            if not nominal and not ranges:
                q["dimensions"] = _missing("no dimensions are stored for this shape")
            else:
                names = sorted(set(nominal) | set(ranges))
                complete = bool(nominal) and set(nominal) == set(names)
                q["dimensions"] = {"status": "present" if complete else "partial", "unit": "m", "naming": "MAS dimension letters of the family",
                                   "names": names, "nominal_names": sorted(nominal), "nominal": nominal, "tolerance_range": ranges,
                                   "shape_record": shape["id"], "flags": shape.get("quality", {}).get("flags", [])}
                if angles:
                    q["dimensions"]["angles_deg"] = angles
                if not nominal:
                    q["dimensions"]["reason"] = "tolerance bounds only; the source gives no nominal dimensions and no midpoint is inferred"
                elif not complete:
                    q["dimensions"]["reason"] = ("no nominal value for " + ", ".join(sorted(set(names) - set(nominal))) +
                                                 " (tolerance bounds only); no midpoint is inferred")
            if is_part:
                q["gapping"] = {"status": "present", "unit": "m", "gaps": mas.get("gapping", []), "number_stacks": mas.get("number_stacks"),
                                "note": "as published; an empty list is an ungapped set"}
            else:
                q["gapping"] = {"status": "not_applicable", "reason": "a shape has no gap; see the manufacturer parts of this shape"}
        refs = props.get("material_refs") or []
        if refs:
            q["material"] = {"status": "present", "materials": [
                {"record": ref, "canonical": (self._canonical_of.get(ref) or {}).get("id"), "name": (self._canonical_of.get(ref) or {}).get("name")}
                for ref in refs]}
        elif header["kind"] == "shape":
            q["material"] = {"status": "not_applicable", "reason": "a shape is not tied to a material"}
        else:
            q["material"] = _missing("no material reference is stored")
        return header, {k: q[k] for k in CORE_QUANTITIES}

    def _find_core(self, query: str) -> dict[str, Any]:
        needle = query.strip().casefold()
        for r in self._curated_cores:
            if needle in (r["id"].casefold(), r["name"].casefold(), (r["properties"].get("part_number") or "").casefold()):
                return r
        return self.db.core(query)

    def core(self, query: str) -> dict[str, Any]:
        """Design view of one core: MAS shape or manufacturer part, or a curated datasheet core (id, name, part number, alias)."""
        rec = self._find_core(query)
        header, quantities = self._core_quantities(rec)
        answered = {"record": rec["id"], "source_id": rec["_source"], "kind": header["kind"]}
        if header["kind"] == "curated_core":  # a curated core answers before a MAS record of the same name; say so
            try:
                other = self.db.core(query)
                answered["also_matches"] = [other["id"]]
                answered["note"] = "the curated datasheet core answers this query; the source record of the same name is reachable by its id"
            except DataNotFoundError:
                pass
        return {"view": VIEW_ID, "id": rec["id"], "name": rec["name"], "part_number": rec["properties"].get("part_number"), **header,
                "answered_by": answered,
                "quantities": quantities, "uses": _uses(quantities, CORE_USES),
                "provenance": {"source_id": rec["_source"], "license": rec["license"],
                               "data_class": rec.get("extensions", {}).get("aipe.data", {}).get("data_class", "manufacturer_datasheet"),
                               "evidence": rec.get("evidence", []), "quality": rec.get("quality")}}

    def _core_row(self, rec: dict[str, Any]) -> dict[str, Any]:
        header, quantities = self._core_quantities(rec)
        return {"id": rec["id"], "name": rec["name"], "part_number": rec["properties"].get("part_number"), "kind": header["kind"],
                "family": header["family"], "family_subtype": header["family_subtype"], "manufacturer": header["manufacturer"],
                "source_id": rec["_source"],
                "dimension_names": quantities["dimensions"].get("names", []), "nominal_dimension_names": quantities["dimensions"].get("nominal_names", []),
                "status": {k: v["status"] for k, v in quantities.items()},
                "uses": {k: v["complete"] for k, v in _uses(quantities, CORE_USES).items()}}

    def cores(self, *, query: str | None = None, family: str | None = None, manufacturer: str | None = None, material: str | None = None,
              kind: str = "all", has: Iterable[str] | None = None, use: Iterable[str] | None = None, limit: int | None = 50,
              offset: int = 0) -> list[dict[str, Any]]:
        """Compact rows of the cores that pass the filters; ``kind``: ``all``, ``shapes``, ``parts`` or ``curated``."""
        if kind not in ("all", "shapes", "parts", "curated"):
            raise InvalidInputError(f"kind must be all, shapes, parts or curated, got {kind!r}")
        has, use = _names(has, CORE_QUANTITIES, "has"), _names(use, CORE_USES, "use")
        pool: list[dict[str, Any]] = []
        if kind in ("all", "curated"):
            needle = (query or "").casefold()
            mats = {m["record"] for m in self.db.material(material)["extensions"]["aipe.canonical"]["members"]} if material else None
            for r in self._curated_cores:
                fam = self._curated_families.get(r["properties"].get("family_ref")) or ""
                if (needle and needle not in f"{r['name']} {r['properties'].get('part_number') or ''}".casefold()) or \
                        (family and fam.casefold() != family.casefold()) or (manufacturer and manufacturer.casefold() not in r["name"].casefold()) or \
                        (mats is not None and not mats & set(r["properties"].get("material_refs", []))):
                    continue
                pool.append(r)
        if kind != "curated":
            pool += self.db.cores(query=query, family=family, manufacturer=manufacturer, material=material, kind=kind)
        out, skipped = [], 0
        for rec in pool:
            row = self._core_row(rec)
            if not (all(row["status"][q] == "present" for q in has) and all(row["uses"][u] for u in use)):
                continue
            if skipped < offset:
                skipped += 1
                continue
            out.append(row)
            if limit and len(out) >= limit:
                break
        return out

    # -- coverage ------------------------------------------------------------------------------------------
    def coverage(self) -> dict[str, Any]:
        """Counts of every status per quantity and of complete uses, over all materials and all cores."""
        def tally(rows: list[dict[str, Any]], quantities: tuple[str, ...], uses: dict[str, Any]) -> dict[str, Any]:
            return {"count": len(rows),
                    "quantities": {q: {s: n for s in STATUSES if (n := sum(r["status"][q] == s for r in rows))} for q in quantities},
                    "uses_complete": {u: sum(r["uses"][u] for r in rows) for u in uses}}

        materials = [self._material_row(c) for c in self.db._canonical_materials]
        architectures: dict[str, int] = {}
        for row in materials:
            for a in row["loss_model_architectures"]:
                architectures[a] = architectures.get(a, 0) + 1
        cores = [self._core_row(r) for r in [*self._curated_cores, *self.db._cores]]
        families: dict[str, dict[str, Any]] = {}
        stored = {str(r["family"]).casefold(): str(r["family"]) for r in cores if r["kind"] != "curated_core"}
        for r in cores:  # curated families ("E") are counted under the source's spelling of the same family ("e")
            f = families.setdefault(stored.get(str(r["family"]).casefold(), str(r["family"])), {"shapes": 0, "shapes_with_complete_nominal_dimensions": 0, "parts": 0,
                                                       "parts_with_complete_nominal_dimensions": 0, "curated_cores_with_datasheet_effective_parameters": 0,
                                                       "_sets": {}})
            if r["kind"] == "curated_core":
                f["curated_cores_with_datasheet_effective_parameters"] += r["status"]["effective_parameters"] == "present"
                continue
            key = "shapes" if r["kind"] == "shape" else "parts"
            f[key] += 1
            f[f"{key}_with_complete_nominal_dimensions"] += r["status"]["dimensions"] == "present"
            if r["kind"] == "shape" and r["status"]["dimensions"] == "present":
                names = " ".join(r["nominal_dimension_names"])
                f["_sets"][names] = f["_sets"].get(names, 0) + 1
        for f in families.values():
            sets = f.pop("_sets")
            f["nominal_dimension_sets"] = [{"names": k.split(), "shapes": n} for k, n in sorted(sets.items(), key=lambda kv: (-kv[1], kv[0]))]
        return {"view": VIEW_ID,
                "materials": tally(materials, MATERIAL_QUANTITIES, MATERIAL_USES) | {"loss_model_architectures": dict(sorted(architectures.items()))},
                "cores": {kind: tally([r for r in cores if r["kind"] == key], CORE_QUANTITIES, CORE_USES)
                          for kind, key in (("curated", "curated_core"), ("shapes", "shape"), ("parts", "part"))} |
                         {"families": dict(sorted(families.items()))},
                "uses": {"materials": {k: list(v) for k, v in MATERIAL_USES.items()}, "cores": {k: list(v) for k, v in CORE_USES.items()}}}


def _names(values: Iterable[str] | str | None, allowed: Iterable[str], what: str) -> list[str]:
    if values is None:
        return []
    items = [values] if isinstance(values, str) else list(values)
    unknown = [v for v in items if v not in allowed]
    if unknown:
        raise InvalidInputError(f"{what}: unknown name(s) {unknown}; allowed: {', '.join(allowed)}")
    return items


@functools.lru_cache(maxsize=4)
def _view(root: str | None) -> DesignView:
    return DesignView(open_database(root))


def open_view(root: str | Path | None = None) -> DesignView:
    return _view(str(root) if root else None)


__all__ = ["CORE_QUANTITIES", "CORE_USES", "DesignView", "MATERIAL_QUANTITIES", "MATERIAL_USES", "STATUSES", "VIEW_ID", "open_view"]
