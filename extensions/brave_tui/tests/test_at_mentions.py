"""Tests for ``@`` file mentions in the command center."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.components.command_center.brave_tui_command_center_screen import (
    CommandCenterWidget,
)
from brave_tui.tui_dashboard.workspace.components.command_center.brave_tui_file_mentions import (
    find_mentions,
    fuzzy_score,
)


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "src" / "pkg").mkdir(parents=True)
    (tmp_path / "src" / "pkg" / "lcap_pipeline.py").write_text("", encoding="utf-8")
    (tmp_path / "README.md").write_text("", encoding="utf-8")
    (tmp_path / ".hidden").write_text("", encoding="utf-8")
    (tmp_path / "node_modules" / "dep").mkdir(parents=True)
    (tmp_path / "node_modules" / "dep" / "index.js").write_text("", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_fuzzy_score_prefers_substring_then_subsequence() -> None:
    substring = fuzzy_score("src/lcap_pipeline.py", "lcap")
    subsequence = fuzzy_score("src/pkg/readme.md", "rdm")

    assert substring is not None
    assert subsequence is not None
    assert substring < subsequence
    assert fuzzy_score("README.md", "zzz") is None


def test_find_mentions_matches_fuzzy_names_and_marks_folders(project: Path) -> None:
    file_results = dict(find_mentions(project, "pipe"))
    folder_results = dict(find_mentions(project, "pkg"))

    assert file_results == {"src/pkg/lcap_pipeline.py": False}
    assert folder_results["src/pkg/"] is True


def test_find_mentions_skips_hidden_and_build_folders(project: Path) -> None:
    names = [name for name, _is_dir in find_mentions(project, "")]

    assert not any("node_modules" in name for name in names)
    assert ".hidden" not in names


def test_find_mentions_shows_hidden_files_only_when_query_starts_with_dot(project: Path) -> None:
    names = [name for name, _is_dir in find_mentions(project, ".hid")]

    assert ".hidden" in names


def test_at_mention_suggestions_keep_text_before_the_token(project: Path) -> None:
    widget = CommandCenterWidget(CommandRegistry())

    values = [name for name, _desc in widget._at_mention_suggestions("review @read")]

    assert values == ["review @README.md"]


def test_at_mention_is_a_trigger_only_at_token_start(project: Path) -> None:
    widget = CommandCenterWidget(CommandRegistry())

    assert widget._is_suggestion_trigger("look at @read") is True
    assert widget._is_suggestion_trigger("email@read") is False


def test_at_mention_does_not_apply_inside_slash_commands(project: Path) -> None:
    widget = CommandCenterWidget(CommandRegistry())

    assert widget._at_mention_suggestions("/workflow @read") == [("/workflow @README.md", "Mention file")]
