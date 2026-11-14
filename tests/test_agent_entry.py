"""Contract tests for the coding-agent entry point and its shipped copy."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTS_FILE = ROOT / "AGENTS.md"
CORE_PYPROJECT = ROOT / "packaging" / "brave-core" / "pyproject.toml"
BUILD_SCRIPT = ROOT / "bin" / "build.sh"

_START_HERE_HEADING = "## Start Here For Coding Agents"
_LINK_PATTERN = re.compile(r"\]\((\./[^)\s]+)\)")


def _start_here_section() -> str:
    text = AGENTS_FILE.read_text(encoding="utf-8")
    start = text.index(_START_HERE_HEADING)
    end = text.index("\n## ", start + len(_START_HERE_HEADING))
    return text[start:end]


def test_start_here_links_resolve_to_existing_files() -> None:
    links = _LINK_PATTERN.findall(_start_here_section())

    assert links, "Start Here section must link to the docs reading order"
    missing = [link for link in links if not (ROOT / link.removeprefix("./")).is_file()]
    assert missing == []


def test_core_wheel_declares_agent_docs_package_data() -> None:
    pyproject = CORE_PYPROJECT.read_text(encoding="utf-8")

    assert '[tool.setuptools.package-data]\nbrave = ["agent_docs/**/*"]' in pyproject


def test_build_script_stages_agent_docs_without_sphinx_output() -> None:
    script = BUILD_SCRIPT.read_text(encoding="utf-8")

    assert "stage_agent_docs" in script
    assert "--exclude=docs/sphinx/_build" in script
