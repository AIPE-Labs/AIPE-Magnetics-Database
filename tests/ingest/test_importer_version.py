"""The version written into data records is the importer version, not the package version: a package release that
leaves importer output unchanged must not rewrite, or invalidate, any committed record."""
from __future__ import annotations

import json
import re
from pathlib import Path

import aipe_magnetics_database
from aipe_magnetics_database.ingest.common import IMPORTER_VERSION, importer_attribution
from aipe_magnetics_database.ingest.sources.mas import SHAPES_IMPORTER_VERSION
from aipe_magnetics_database.ingest.sources import zenodo

ROOT = Path(__file__).resolve().parents[2]
TOOL = re.compile(r'"tool":\{[^{}]*?"version":"([^"]+)"[^{}]*\}')


def test_committed_records_carry_the_importer_version():
    seen = 0
    files = [*(ROOT / "data" / "normalized").rglob("*.jsonl"), ROOT / "data" / "canonical" / "materials.jsonl"]
    for path in files:
        if path.parent.name in ("tables", "tables-local"):
            continue  # row sidecars hold no records
        versions = TOOL.findall(path.read_text(encoding="utf-8"))
        # only the MAS shape shard was regenerated after 0.3.0 (the rest of MAS cannot be re-imported from upstream today)
        expected = SHAPES_IMPORTER_VERSION if path.parent.name == "shapes" and path.parent.parent.name == "mas" else IMPORTER_VERSION
        assert set(versions) == {expected} or not versions, f"{path}: {set(versions)}"
        seen += len(versions)
    assert seen > 25000
    assert json.loads((ROOT / "data" / "canonical" / "index.json").read_text(encoding="utf-8"))["builder_version"] == IMPORTER_VERSION
    reports = sorted((ROOT / "data" / "reports").glob("import-*.json"))
    assert reports and all(json.loads(p.read_text(encoding="utf-8"))["importer_version"] == IMPORTER_VERSION for p in reports)


def test_import_pipeline_does_not_read_the_package_version():
    """``hub`` (release manifests) and the user-file importers state the package that ran; the import pipeline must not."""
    for path in (ROOT / "src" / "aipe_magnetics_database" / "ingest").rglob("*.py"):
        assert "__version__" not in path.read_text(encoding="utf-8"), path
    assert importer_attribution("mas")["version"] == IMPORTER_VERSION


def test_a_package_version_bump_leaves_a_reimport_byte_identical(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(aipe_magnetics_database, "__version__", "99.0.0")
    zenodo.run_hefmag(tmp_path, local_dir=ROOT / "data" / "raw" / "hefmag" / "files")
    committed = ROOT / "data" / "normalized" / "hefmag"
    produced = sorted(p for p in (tmp_path / "hefmag").rglob("*") if p.is_file())
    assert produced
    for path in produced:
        assert path.read_bytes() == (committed / path.relative_to(tmp_path / "hefmag")).read_bytes(), path


def test_importer_versions_are_exactly_two():
    assert (IMPORTER_VERSION, SHAPES_IMPORTER_VERSION) == ("0.3.0", "0.5.0")
