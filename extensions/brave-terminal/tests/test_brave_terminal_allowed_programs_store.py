"""Persisted allow-list of ``!!`` programs."""

from __future__ import annotations

from pathlib import Path

import pytest
from brave_terminal.brave_terminal_allowed_programs_store import TerminalAllowedProgramsStore


def test_added_names_persist_across_store_instances(tmp_path: Path) -> None:
    path = tmp_path / "allowed.json"
    TerminalAllowedProgramsStore(path).add("Copilot")

    assert TerminalAllowedProgramsStore(path).names() == ("copilot",)


def test_missing_file_has_no_names(tmp_path: Path) -> None:
    assert TerminalAllowedProgramsStore(tmp_path / "absent.json").names() == ()


@pytest.mark.parametrize("name", ["", "../evil", "rm -rf", "-flag"])
def test_rejects_invalid_program_name(tmp_path: Path, name: str) -> None:
    with pytest.raises(ValueError):
        TerminalAllowedProgramsStore(tmp_path / "allowed.json").add(name)


def test_invalid_json_raises_with_fix(tmp_path: Path) -> None:
    path = tmp_path / "allowed.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(RuntimeError, match="fix:"):
        TerminalAllowedProgramsStore(path).names()
