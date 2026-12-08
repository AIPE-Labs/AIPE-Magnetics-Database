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
    assert set(trigger) == {"workflow_run", "workflow_dispatch"}
    ci = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    assert trigger["workflow_run"] == {"workflows": [ci["name"]], "types": ["completed"], "branches": ["main"]}
    assert list(trigger["workflow_dispatch"]["inputs"]) == ["tag"] and trigger["workflow_dispatch"]["inputs"]["tag"]["required"] is True
    assert workflow["permissions"] == {}, "every job states its own permissions"
    job = workflow["jobs"]["release"]
    assert job["permissions"] == {"contents": "write"}
    for condition in ("github.event_name == 'workflow_run'", "conclusion == 'success'", "event == 'push'", "head_branch == 'main'",
                      "head_repository.full_name == github.repository"):
        assert condition in job["if"], condition
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    assert "secrets." not in code and "password" not in code.lower() and "token:" not in code.replace("id-token:", "")
    for forbidden in ("publish-huggingface", "huggingface", "hub publish", "hf_", "workflow_call", "uses: ./"):
        assert forbidden not in code.lower(), forbidden
    plan = next(step for step in job["steps"] if step.get("id") == "plan")["run"]
    create = next(step for step in job["steps"] if step.get("id") == "create")
    assert 'git ls-remote --exit-code --tags origin "refs/tags/${tag}"' in plan and "nothing to do" in plan
    assert create["if"] == "steps.plan.outputs.release == 'true'" and '--target "${SHA}"' in create["run"] and "created=true" in create["run"]
    publish = yaml.safe_load((ROOT / ".github" / "workflows" / "publish-huggingface.yml").read_text(encoding="utf-8"))[True]
    assert "workflow_run" not in publish and "release" not in publish and set(publish) == {"push", "workflow_dispatch"}


def test_pypi_upload_uses_trusted_publishing_and_only_follows_a_release_made_by_the_same_run():
    workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8"))
    jobs = workflow["jobs"]
    assert list(jobs) == ["release", "build", "publish"]
    build, publish = jobs["build"], jobs["publish"]
    # the names PyPI's trusted publisher is registered with
    assert publish["environment"] == {"name": "pypi", "url": "https://pypi.org/project/aipe-magnetics-database/"}
    assert _toml(ROOT / "pyproject.toml")["project"]["name"] == "aipe-magnetics-database"
    # the OIDC permission sits on the upload job only, and that job runs no code of this repository
    assert publish["permissions"] == {"id-token": "write"} and build["permissions"] == {"contents": "read"}
    assert all("run" not in step for step in publish["steps"])
    uses = [step["uses"] for job in jobs.values() for step in job["steps"] if "uses" in step]
    assert len(uses) == 4 and uses[0].startswith("actions/checkout@") and all(re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", u) for u in uses), "actions are pinned by commit"
    assert uses[-1].startswith("pypa/gh-action-pypi-publish@") and "with" in publish["steps"][-1]
    assert "password" not in publish["steps"][-1]["with"]
    # build only after this run created the tag and the Release, or by hand for an existing tag
    assert build["needs"] == "release" and publish["needs"] == "build"
    assert "needs.release.outputs.created == 'true'" in build["if"] and "github.event_name == 'workflow_dispatch'" in build["if"]
    assert jobs["release"]["outputs"]["created"] == "${{ steps.create.outputs.created }}"
    assert "needs.build.result == 'success'" in publish["if"]
    script = "\n".join(step.get("run", "") for step in build["steps"])
    for needed in ("does not match the package version", "is already on PyPI", "release_notes.py on-pypi", "python\" -m build", "twine check --strict",
                   "--self-test"):
        assert needed in script, needed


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


def test_readme_serves_as_pypi_long_description():
    """PyPI shows the README outside the repository: no relative links, repository links pinned to this version's tag."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert not re.findall(r"\]\((?!https?://|#)[^)]+\)", text), "relative links do not work on PyPI"
    base = "https://github.com/AIPE-Labs/AIPE-Magnetics-Database/blob/"
    pinned = re.findall(re.escape(base) + r"([^/]+)/([^)#]+)", text)
    assert len(pinned) >= 15
    for ref, path in pinned:
        assert ref == f"v{__version__}", f"README link to {path} is pinned to {ref}, not v{__version__}"
        assert (ROOT / path).exists(), path
    assert 'pip install "aipe-magnetics-database[mcp]"' in text and "pip install aipe-magnetics-database" in text
    project = _toml(ROOT / "pyproject.toml")["project"]
    assert project["readme"] == "README.md" and project["license"] in text and "LICENSING.md" in text
    assert "as published by their sources" in text


def test_no_gpl_format_plugin_is_required():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")  # read as text: the Python 3.10 TOML shim has no multi-line arrays
    block = re.search(r"^dependencies = \[\n(.*?)^\]", text, re.M | re.S).group(1)
    deps = re.findall(r'^\s*"([^"]+)",?\s*$', block, re.M)
    assert len(deps) >= 4
    assert any(d.startswith("jsonschema[format-nongpl]") for d in deps) and not any(d.startswith("jsonschema[format]") for d in deps)
    assert not any("@" in d or "git+" in d for d in deps), "PyPI refuses direct-URL dependencies"


def test_pypi_version_check_reads_the_project_release_list():
    import urllib.error
    notes = _release_notes_module()
    listed = json.dumps({"releases": {"1.0.0": [{"filename": "x.whl"}], "1.0.1": []}}).encode()
    assert notes.on_pypi("x", "1.0.0", fetch=lambda url: listed) == "yes"
    assert notes.on_pypi("x", "1.0.1", fetch=lambda url: listed) == "no"  # a version without files can still be uploaded
    assert notes.on_pypi("x", "2.0.0", fetch=lambda url: listed) == "no"

    def missing(url):
        raise urllib.error.HTTPError(url, 404, "Not Found", None, None)

    def down(url):
        raise OSError("no network")

    assert notes.on_pypi("x", "1.0.0", fetch=missing) == "no" and notes.on_pypi("x", "1.0.0", fetch=down) == "unknown"
    assert notes.on_pypi("x", "1.0.0", fetch=lambda url: b"not json") == "unknown"


def test_manifest_quickstart_and_tasks_name_this_release_and_this_manifest():
    manifest = yaml.safe_load((ROOT / "aipe.yaml").read_text(encoding="utf-8"))
    quick = manifest["quickstart"]
    assert quick["install"] == f'python -m pip install "aipe-magnetics-database[mcp]=={__version__}"'
    assert quick["self_test"] == "aipe-magnetics-db-mcp --self-test" and quick["first_command"].startswith("aipe-magnetics-db ")
    assert quick["mcp"] == {"command": "aipe-magnetics-db-mcp", "transport": "stdio"}
    scripts = _toml(ROOT / "pyproject.toml")["project"]["scripts"]
    assert quick["self_test"].split()[0] in scripts and quick["first_command"].split()[0] in scripts
    commands = [quick["install"], quick["self_test"], quick["first_command"], *[c for p in quick["plugins"] for c in p["commands"]]]
    assert all("\n" not in c and len(c) <= 600 for c in commands)
    # only hosts whose commands were run are declared; the Codex commands (README, docs/api.md) were not, so they are left out
    assert {p["host"] for p in quick["plugins"]} == {"claude-code"}
    kinds = {e["kind"]: e["url"] for e in quick["entry_points"]}
    assert set(kinds) == {"explorer", "dataset", "documentation"} and all(u.startswith("https://") for u in kinds.values())
    assert f"/blob/v{__version__}/" in kinds["documentation"]
    assert (ROOT / kinds["documentation"].split(f"/blob/v{__version__}/")[1]).is_file()
    tasks = manifest["tasks"]
    assert 2 <= len(tasks) <= 5 and len({t["task"] for t in tasks}) == len(tasks)
    for item in tasks:
        assert set(item) <= {"task", "capability", "next"} and item["capability"] in manifest["capabilities"]
        assert 8 <= len(item["task"]) <= 160 and "|" not in item["task"] and "\n" not in item["task"]
        assert manifest["id"] not in item.get("next", [])
