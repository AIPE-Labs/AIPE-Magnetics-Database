#!/usr/bin/env python3
"""Version and release notes for the release workflow (.github/workflows/release.yml).

    python tools/release_notes.py version          # the version in pyproject.toml
    python tools/release_notes.py notes [VERSION]  # the CHANGELOG.md section "## VERSION" (exit 3 when there is none)

The notes are the text between the heading ``## <version>`` (optionally followed by more words) and the next ``## ``
heading. Standard library only, so the workflow needs no installation step.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def project_version(pyproject: str) -> str:
    """``version`` of the ``[project]`` table."""
    table = re.search(r"^\[project\]\s*$(.*?)(?=^\[|\Z)", pyproject, re.M | re.S)
    match = re.search(r'^version\s*=\s*"([^"]+)"\s*$', table.group(1) if table else "", re.M)
    if not match:
        raise ValueError("pyproject.toml has no [project] version")
    return match.group(1)


def changelog_section(changelog: str, version: str) -> str | None:
    """Body of the ``## <version>`` section, or ``None`` when the changelog has no such section (or an empty one)."""
    lines = changelog.replace("\r\n", "\n").split("\n")
    heading = re.compile(rf"^## v?{re.escape(version)}(\s.*)?$")
    for start, line in enumerate(lines):
        if heading.match(line):
            end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
            body = "\n".join(lines[start + 1:end]).strip()
            return body or None
    return None


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    version = project_version((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    if args == ["version"]:
        print(version)
        return 0
    if args and args[0] == "notes" and len(args) <= 2:
        wanted = args[1] if len(args) == 2 else version
        notes = changelog_section((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), wanted)
        if notes is None:
            print(f"CHANGELOG.md has no section '## {wanted}'", file=sys.stderr)
            return 3
        print(notes)
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
