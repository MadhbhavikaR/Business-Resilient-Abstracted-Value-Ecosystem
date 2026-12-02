"""Tests for the workflow CLI input rules: no terminal reads, exit codes, and file input."""

from __future__ import annotations

from pathlib import Path

import pytest
from brave_core_sdk import WorkflowInputError
from workflow_dsl_demo.workflow_screen.workflow_cli import WorkflowCliCommands


def _ok(values: object) -> str:
    return str(values)


def test_missing_input_exits_with_one_and_names_the_input() -> None:
    def action() -> None:
        raise WorkflowInputError(
            [
                "missing required input(s): track, developer. "
                "fix: pass each one as name=value, or pipe a JSON object on stdin"
            ],
            missing=("track", "developer"),
        )

    result = WorkflowCliCommands._guarded("sdk-onboarding", action, _ok)

    assert result.exit_code == 1
    assert "track, developer" in result.text
    assert "--input-json" in result.text
    assert "stdin" not in result.text
    assert result.data["missing"] == ["track", "developer"]


def test_invalid_input_still_exits_with_two() -> None:
    def action() -> None:
        raise WorkflowInputError(["track must be one of: ui, api"])

    result = WorkflowCliCommands._guarded("sdk-onboarding", action, _ok)

    assert result.exit_code == 2
    assert result.text == "track must be one of: ui, api"


def test_inline_json_is_returned_as_given() -> None:
    raw = '{"track": "ui"}'

    assert WorkflowCliCommands._read_json_argument(raw) == raw


def test_json_file_path_is_read_from_disk(tmp_path: Path) -> None:
    path = tmp_path / "inputs.json"
    path.write_text('{"track": "api"}', encoding="utf-8")

    assert WorkflowCliCommands._read_json_argument(str(path)) == '{"track": "api"}'


def test_dash_is_not_a_stdin_marker() -> None:
    with pytest.raises(WorkflowInputError) as raised:
        WorkflowCliCommands._read_json_argument("-")

    assert raised.value.missing == ()
    assert "neither inline JSON nor an existing file" in raised.value.problems[0]


def test_unreadable_file_exits_with_one() -> None:
    def action() -> None:
        raise OSError("permission denied")

    result = WorkflowCliCommands._guarded("sdk-onboarding", action, _ok)

    assert result.exit_code == 1
    assert "cannot read input file" in result.text
