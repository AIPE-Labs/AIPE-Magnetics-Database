"""Release-level consistency: versions, manifest paths, licence declarations, legacy artefacts untouched."""

from __future__ import annotations

import hashlib
import json
import re
import tomllib_shim  # noqa: F401  (see conftest: provides tomllib on Python 3.10)
from pathlib import Path

import yaml

from aipe_magnetics_database import __version__

ROOT = Path(__file__).resolve().parents[2]


def _toml(path: Path) -> dict:
    import tomllib_shim as shim
    return shim.loads(path.read_text(encoding="utf-8"))


def test_versions_agree_everywhere():
    assert _toml(ROOT / "pyproject.toml")["project"]["version"] == __version__
    for manifest in (ROOT / "plugins/claude/aipe-magnetics-database/.claude-plugin/plugin.json",
                     ROOT / "plugins/codex/aipe-magnetics-database/.codex-plugin/plugin.json"):
        assert json.loads(manifest.read_text(encoding="utf-8"))["version"] == __version__
    for marketplace in (ROOT / ".claude-plugin/marketplace.json", ROOT / ".agents/plugins/marketplace.json"):
        data = json.loads(marketplace.read_text(encoding="utf-8"))
        assert data["plugins"][0]["version"] == __version__
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## {__version__}" in changelog
    manifest = yaml.safe_load((ROOT / "aipe.yaml").read_text(encoding="utf-8"))
    assert manifest["extensions"]["aipe.magnetics"]["package"] == f"aipe-magnetics-database {__version__}"


def test_manifest_documentation_and_evidence_paths_exist():
    manifest = yaml.safe_load((ROOT / "aipe.yaml").read_text(encoding="utf-8"))
    for ref in manifest["documentation"] + manifest["validation"]["evidence"]:
        if ref.startswith("https://"):
            continue
        assert (ROOT / ref).exists(), f"aipe.yaml references missing path {ref}"
    assert manifest["license"] == "MIT"
    assert "MIT License" in (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert manifest["compatibility"]["integration"] == "native"
    standalone = manifest["extensions"]["aipe.magnetics"]["standalone_operation"]
    assert not any(standalone.values()), "standalone operation must not require orchestrator, registry, experts, commercial software or LLM keys"


def test_kept_v01_inputs_are_unchanged_and_the_removed_v01_tooling_stays_out():
    """The v0.1 schema (packaged) and the v0.1 example are the inputs of the v0.1 -> v0.2 migration and stay as they are;
    the v0.1 repository tooling was removed after v0.3.0 and remains available at that tag."""
    kept = {"src/aipe_magnetics_database/schemas/v0.1/magnetic-record.schema.json": "79bc3b1c2d6cca6ab49edc6ca507dd849c350391778e4b0c94af11c7a4593aee",
            "examples/synthetic-transformer.json": "c5fcc01ce2362bc69e339b2d9d657a49da62928674b6e14219730d9fd87ff568"}
    for rel, digest in kept.items():
        assert hashlib.sha256((ROOT / rel).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == digest, f"{rel} changed"
    for rel in ("schemas/magnetic-record.schema.json", "scripts/validate.py", "importers/json_record.py", "tests/test_records.py"):
        assert not (ROOT / rel).exists(), f"{rel} was removed after v0.3.0 (see CHANGELOG.md)"
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "tree/v0.3.0" in changelog and "tree/v0.3.0" in (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")


def test_no_api_keys_or_cloud_endpoints_in_package():
    pattern = re.compile(r"(sk-[A-Za-z0-9]{16,}|api[_-]?key\s*=\s*['\"][A-Za-z0-9]{8,}|https://api\.(openai|anthropic)\.com)")
    for path in (ROOT / "src").rglob("*.py"):
        assert not pattern.search(path.read_text(encoding="utf-8")), path


def test_data_contribution_forms_are_valid_and_keep_the_rules():
    """The issue forms parse, carry the declarations, and the page they link to states the repository's rules."""
    forms = ROOT / ".github" / "ISSUE_TEMPLATE"
    contribute = yaml.safe_load((forms / "contribute-data.yml").read_text(encoding="utf-8"))
    rights = yaml.safe_load((forms / "grant-rights.yml").read_text(encoding="utf-8"))
    for form, label in ((contribute, "data-contribution"), (rights, "data-rights")):
        assert form["name"] and form["description"] and form["labels"] == [label]
        ids = [item["id"] for item in form["body"] if item["type"] != "markdown"]
        assert len(ids) == len(set(ids))
        boxes = [o for item in form["body"] if item["type"] == "checkboxes" for o in item["attributes"]["options"]]
        assert boxes and all(o["required"] for o in boxes)
    required = {item["id"] for item in contribute["body"] if item.get("validations", {}).get("required")}
    assert required >= {"contributor", "deposit", "item", "samples", "measured", "setup", "licence"}
    licence = next(item for item in contribute["body"] if item.get("id") == "licence")
    assert licence["attributes"]["options"] == ["CC-BY-4.0", "CC0-1.0"]
    config = yaml.safe_load((forms / "config.yml").read_text(encoding="utf-8"))
    assert config["contact_links"][0]["url"].endswith("docs/contributing-data.md")
    page = (ROOT / "docs" / "contributing-data.md").read_text(encoding="utf-8")
    for rule in ("listed as a reference only", "Nothing is imported automatically", "a person reviews", "Missing values are left missing"):
        assert rule in page, rule


def _release_notes_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("release_notes", ROOT / "tools" / "release_notes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_release_notes_are_the_changelog_section_of_the_version():
    notes = _release_notes_module()
    assert notes.project_version((ROOT / "pyproject.toml").read_text(encoding="utf-8")) == __version__
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    current = notes.changelog_section(changelog, __version__)
    assert current and "## " not in current.replace("### ", "") and not current.startswith("#")
    assert notes.changelog_section(changelog, "0.3.0").startswith("Released 2026-11-27 (tag `v0.3.0`)")
    assert notes.changelog_section(changelog, "0.2.0").startswith("Branch `feature/aipe-magnetics-v0.2`")  # heading with a subtitle
    assert notes.changelog_section(changelog, "9.9.9") is None
    assert notes.changelog_section("# Changelog\n\n## 1.0.0\n\n## 0.9.0\n\ntext\n", "1.0.0") is None  # empty section: no release
    assert notes.changelog_section("## 1.0.0\r\n\r\n- a\r\n\r\n## 0.9.0\r\n- b\r\n", "1.0.0") == "- a"
    assert notes.changelog_section("## 1.0.01\n\n- a\n", "1.0.0") is None
    assert notes.main(["notes", "9.9.9"]) == 3 and notes.main(["version"]) == 0 and notes.main([]) == 2


def test_release_workflow_runs_after_ci_on_main_and_never_publishes_to_hugging_face():
    text = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    workflow = yaml.safe_load(text)
    trigger = workflow[True]  # YAML 1.1 reads the key "on" as true
    assert list(trigger) == ["workflow_run"]
    ci = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    assert trigger["workflow_run"] == {"workflows": [ci["name"]], "types": ["completed"], "branches": ["main"]}
    assert workflow["permissions"] == {"contents": "write"}
    job = workflow["jobs"]["release"]
    for condition in ("conclusion == 'success'", "event == 'push'", "head_branch == 'main'", "head_repository.full_name == github.repository"):
        assert condition in job["if"], condition
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    assert "github.token" in code and "secrets." not in code
    for forbidden in ("publish-huggingface", "huggingface", "hub publish", "workflow_dispatch", "workflow_call", "uses: ./"):
        assert forbidden not in code.lower(), forbidden
    plan, create = job["steps"][1]["run"], job["steps"][2]
    assert 'git ls-remote --exit-code --tags origin "refs/tags/${tag}"' in plan and "nothing to do" in plan
    assert create["if"] == "steps.plan.outputs.release == 'true'" and '--target "${SHA}"' in create["run"]
    publish = yaml.safe_load((ROOT / ".github" / "workflows" / "publish-huggingface.yml").read_text(encoding="utf-8"))[True]
    assert "workflow_run" not in publish and "release" not in publish and set(publish) == {"push", "workflow_dispatch"}


def test_macos_tests_run_in_their_own_workflow_and_do_not_decide_the_release():
    ci = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    assert ci["jobs"]["test"]["strategy"]["matrix"]["os"] == ["ubuntu-latest", "windows-latest"]
    mac = yaml.safe_load((ROOT / ".github" / "workflows" / "ci-macos.yml").read_text(encoding="utf-8"))
    assert mac["name"] != ci["name"] and mac[True] == ["push", "pull_request"] and mac["permissions"] == {"contents": "read"}
    job = mac["jobs"]["test"]
    assert job["runs-on"] == "macos-latest" and "continue-on-error" not in job  # a real failure stays a failed run
    runs = [step.get("run", "") for step in job["steps"]]
    assert "python -m pytest -q" in runs and "aipe-magnetics-db validate" in runs
    release = yaml.safe_load((ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8"))
    assert release[True]["workflow_run"]["workflows"] == [ci["name"]]
