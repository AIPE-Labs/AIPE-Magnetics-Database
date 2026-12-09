"""Design view: status, units and provenance per design quantity; read-only, nothing computed."""
from __future__ import annotations

import json

import pytest

import aipe_magnetics_database.api as api
from aipe_magnetics_database.cli.main import main
from aipe_magnetics_database.common.errors import InvalidInputError
from aipe_magnetics_database.view import CORE_QUANTITIES, MATERIAL_QUANTITIES, MATERIAL_USES, STATUSES


def test_material_view_reports_every_quantity_with_status_units_and_provenance():
    view = api.material_view("TDK N87")
    assert view["id"] == "material.canonical-tdk-n87" and set(view["quantities"]) == set(MATERIAL_QUANTITIES)
    for name, q in view["quantities"].items():
        assert q["status"] in STATUSES, name
        assert q["status"] == "present" or q.get("reason"), name
    canonical = api.get_material("TDK N87")["properties"]
    assert view["quantities"]["saturation_flux_density"]["values"] == canonical["saturation_flux_density"]  # copied, not recomputed
    assert all(p["value"]["unit"] == "T" and p["source_ref"] for p in view["quantities"]["saturation_flux_density"]["values"])
    loss = view["quantities"]["loss_model"]
    assert loss["data_class"] == "fitted_parameters" and "steinmetz" in loss["architectures"]
    assert all(m["equation"] and m["license"] and m["source_id"] for m in loss["models"])
    tables = view["quantities"]["core_loss_data"]["tables"]
    assert "measurement.princeton-magnet-n87-core-loss" in {t["id"] for t in tables}
    assert all(t["data_class"] != "fitted_parameters" and t["license"] and t["conditions"] for t in tables)
    assert view["provenance"]["typed_values_from"]["source_id"] == "aipe_curated"
    refs = {e["id"] for e in view["provenance"]["evidence"]}
    assert {p["source_ref"] for p in view["quantities"]["saturation_flux_density"]["values"]} <= refs
    assert view["uses"]["core_loss_from_fitted_parameters"] == {"complete": True, "requires": ["loss_model"], "lacking": []}
    assert view["quantities"]["initial_permeability"]["value"] == canonical["initial_permeability"]
    assert all(m["verification"].startswith("published by the source") and m["data_class"] == "fitted_parameters" for m in loss["models"])
    assert loss["steinmetz_parameter_sets"] == canonical["steinmetz_parameter_sets"]  # typed sets stay apart from source model records
    assert view["uses"]["sizing"]["complete"] is True


def test_missing_quantities_are_flagged_not_filled():
    rows = api.list_material_views()
    assert len(rows) == api.summary()["canonical"]["canonical_materials"]
    lacking = next(r for r in rows if r["status"]["loss_model"] == "missing" and r["status"]["core_loss_data"] == "missing")
    view = api.material_view(lacking["id"])
    assert "fitting is outside this data service" in view["quantities"]["loss_model"]["reason"]
    assert not view["uses"]["core_loss_from_fitted_parameters"]["complete"]
    assert view["uses"]["core_loss_from_fitted_parameters"]["lacking"] == ["loss_model"]


def test_material_filters_select_on_data_availability():
    fitted = api.list_material_views(use=["core_loss_from_fitted_parameters", "saturation_check"])
    assert len(fitted) > 200 and all(r["status"]["loss_model"] == "present" and r["status"]["saturation_flux_density"] == "present" for r in fitted)
    steinmetz = api.list_material_views(loss_model="steinmetz")
    assert len(steinmetz) > len(fitted) - 50 and all("steinmetz" in r["loss_model_architectures"] for r in steinmetz)
    measured = api.list_material_views(has=["core_loss_data"], material_class="ferrite_mnzn")
    assert measured and all(r["material_class"] == "ferrite_mnzn" for r in measured)
    with pytest.raises(InvalidInputError, match="unknown name"):
        api.list_material_views(has=["core_loss"])
    with pytest.raises(InvalidInputError, match="unknown name"):
        api.list_material_views(use=["anything"])


def test_unretrievable_tables_are_partial():
    rows = [r for r in api.list_material_views() if r["status"]["bh_curve_data"] == "partial"]
    assert len(rows) == 81  # the MAS B-H loops whose upstream Git LFS object is gone
    q = api.material_view(rows[0]["id"])["quantities"]["bh_curve_data"]
    assert "no longer retrievable" in q["reason"] and all(t["rows"] == "unavailable" for t in q["tables"])


def test_core_view_never_derives_effective_parameters():
    part = api.core_view("core.mas-part-00001")
    assert part["kind"] == "part" and set(part["quantities"]) == set(CORE_QUANTITIES)
    assert part["quantities"]["effective_parameters"]["status"] == "missing"
    assert "not derived" in part["quantities"]["effective_parameters"]["reason"]
    assert part["uses"]["magnetic_circuit_from_effective_parameters"]["complete"] is False
    dims = part["quantities"]["dimensions"]
    assert dims["unit"] == "m" and dims["shape_record"] == part["shape"]["id"]
    shape = api.get_core(part["shape"]["id"])["extensions"]["aipe.mas"]
    assert dims["tolerance_range"] == shape["dimensions_range_m"] and dims["nominal"] == shape.get("dimensions_nominal_m", {})
    assert dims["names"] == sorted(shape["dimensions_range_m"]) and dims["nominal_names"] == [] and dims["status"] == "partial"
    toroid = api.list_core_views(family="t", kind="shapes", limit=1)[0]
    assert toroid["status"]["dimensions"] == "present" and toroid["nominal_dimension_names"] == toroid["dimension_names"] == ["A", "B", "C"]
    assert part["quantities"]["material"]["materials"][0]["canonical"] == "material.canonical-ferroxcube-3c90"
    assert part["provenance"]["license"] == "Apache-2.0" and part["provenance"]["evidence"]
    assert api.core_view(part["shape"]["id"])["quantities"]["material"]["status"] == "not_applicable"


def test_curated_cores_carry_datasheet_effective_parameters():
    curated = api.list_core_views(kind="curated", use=["magnetic_circuit_from_effective_parameters"])
    assert {r["id"] for r in curated} >= {"core.tdk-e65-32-27", "core.tdk-etd59-31-22"} and all(r["source_id"] == "aipe_curated" for r in curated)
    assert not any("synthetic" in r["id"] for r in curated)
    core = api.core_view("core.tdk-e65-32-27")
    area = core["quantities"]["effective_parameters"]["values"]["effective_area"]
    assert area["unit"] == "m^2" and area["original"] == {"unit": "mm^2", "value": 535.0}
    assert core["quantities"]["effective_parameters"]["data_class"] == "manufacturer_datasheet"
    by_name = api.core_view("E 65/32/27")["answered_by"]  # the curated core shadows the MAS shape of the same name, visibly
    assert by_name["record"] == "core.tdk-e65-32-27" and by_name["source_id"] == "aipe_curated"
    assert by_name["also_matches"] == [api.get_core("E 65/32/27")["id"]]
    assert api.core_view(by_name["also_matches"][0])["answered_by"] == {"record": by_name["also_matches"][0], "source_id": "openmagnetics_mas",
                                                                          "kind": "shape"}
    assert api.list_core_views(kind="parts", use=["magnetic_circuit_from_effective_parameters"], limit=5) == []


def test_core_filters_and_paging():
    page1 = api.list_core_views(family="t", kind="parts", has=["dimensions"], limit=5)
    page2 = api.list_core_views(family="t", kind="parts", has=["dimensions"], limit=5, offset=5)
    assert len(page1) == 5 and len(page2) == 5 and not {r["id"] for r in page1} & {r["id"] for r in page2}
    assert all(r["kind"] == "part" and r["status"]["dimensions"] == "present" for r in page1 + page2)
    with pytest.raises(InvalidInputError):
        api.list_core_views(kind="everything")


def test_coverage_counts_are_consistent():
    cov = api.view_coverage()
    m = cov["materials"]
    assert m["count"] == api.summary()["canonical"]["canonical_materials"]
    for q in MATERIAL_QUANTITIES:
        assert sum(m["quantities"][q].values()) == m["count"], q
    assert m["uses_complete"]["core_loss_from_fitted_parameters"] == m["quantities"]["loss_model"]["present"]
    assert set(m["uses_complete"]) == set(MATERIAL_USES)
    assert cov["cores"]["parts"]["quantities"]["effective_parameters"] == {"missing": cov["cores"]["parts"]["count"]}
    assert cov["cores"]["curated"]["uses_complete"]["magnetic_circuit_from_effective_parameters"] == cov["cores"]["curated"]["count"]
    families = cov["cores"]["families"]
    assert sum(f["shapes"] for f in families.values()) == cov["cores"]["shapes"]["count"]
    assert sum(f["parts"] for f in families.values()) == cov["cores"]["parts"]["count"]
    assert sum(f["curated_cores_with_datasheet_effective_parameters"] for f in families.values()) == 5
    assert families["e"]["curated_cores_with_datasheet_effective_parameters"] == 2
    assert families["t"]["nominal_dimension_sets"] == [{"names": ["A", "B", "C"], "shapes": families["t"]["shapes"]}]


def test_cli_view(capsys):
    assert main(["view", "coverage"]) == 0
    assert json.loads(capsys.readouterr().out)["materials"]["count"] > 1000
    assert main(["view", "materials", "--query", "N87", "--use", "core_loss_from_measured_tables"]) == 0
    assert "material.canonical-tdk-n87" in capsys.readouterr().out
    assert main(["view", "material", "TDK N87"]) == 0
    assert json.loads(capsys.readouterr().out)["quantities"]["initial_permeability"]["status"] == "present"
    assert main(["view", "cores", "--kind", "curated", "--json"]) == 0
    assert len(json.loads(capsys.readouterr().out)) == 5
    assert main(["view", "core", "no such core 123"]) == 1
    assert main(["view", "materials", "--has", "nonsense"]) == 1


def test_angles_of_pm_shapes_are_not_reported_as_lengths():
    dims = api.core_view("core.mas-shape-00225")["quantities"]["dimensions"]  # PM 87/70
    assert dims["angles_deg"] == {"alpha": 90} and "alpha" not in dims["nominal"] and "alpha" not in dims["names"]
    assert dims["unit"] == "m" and all(0 < v < 1 for bounds in dims["tolerance_range"].values() for v in bounds.values())


def test_family_subtype_is_kept_as_mas_states_it_and_shown_in_one_place():
    import collections
    seen = collections.defaultdict(set)
    shapes = api.list_core_views(kind="shapes", limit=None)
    for row in shapes:
        if row["family_subtype"] is not None:
            seen[row["family"]].add(row["family_subtype"])
    assert {k: sorted(v) for k, v in seen.items()} == {"rm": ["1", "2", "3", "4"], "p": ["1", "2", "3", "4"], "ur": ["1", "2", "3", "4"],
                                                      "efd": ["1", "2"], "pm": ["1", "2"]}
    assert sum(r["family_subtype"] is not None for r in shapes) == 111
    rm = api.core_view("core.mas-shape-00023")
    record = api.get_core("core.mas-shape-00023")["extensions"]["aipe.mas"]
    assert rm["family"] == "rm" and rm["family_subtype"] == record["family_subtype"] and isinstance(rm["family_subtype"], str)
    assert "family_subtype" not in rm["quantities"]["dimensions"] and record["unmapped_fields"] == []
    assert api.core_view("core.mas-shape-00142")["family_subtype"] is None  # E 100/60/28: MAS gives no subtype
    assert api.core_view("core.tdk-e65-32-27")["family_subtype"] is None
    part = api.list_core_views(family="rm", kind="parts", limit=1)[0]  # a part takes the subtype of its shape
    assert part["family_subtype"] == api.core_view(api.core_view(part["id"])["shape"]["id"])["family_subtype"] is not None


def test_pm_angle_is_stored_as_an_angle():
    record = api.get_core("core.mas-shape-00225")["extensions"]["aipe.mas"]  # PM 87/70
    assert record["angles_deg"] == {"alpha": 90} and "dimensions_nominal_m" not in record
    pm = [api.get_core(r["id"])["extensions"]["aipe.mas"] for r in api.list_core_views(family="pm", kind="shapes", limit=None)]
    assert sorted(x["angles_deg"]["alpha"] for x in pm) == [90, 90, 120, 120, 120]
    assert not any("alpha" in (x.get("dimensions_nominal_m") or {}) for x in pm)


def test_null_subtype_means_the_answering_record_gives_none():
    by_name = api.core_view("PM 87/70")  # the curated record answers and declares no MAS shape: nothing is matched by name
    assert by_name["id"] == "core.tdk-pm87-70" and by_name["family_subtype"] is None
    shape = by_name["answered_by"]["also_matches"][0]
    assert shape == "core.mas-shape-00225" and api.core_view(shape)["family_subtype"] == "2"
    curated = api.list_core_views(kind="curated")
    assert all(r["family_subtype"] is None for r in curated)
