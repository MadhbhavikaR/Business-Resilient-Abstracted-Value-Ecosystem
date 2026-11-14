"""Tests for WorkflowInputResolver source order, typing, and error messages."""

from __future__ import annotations

import pytest

from brave_core_sdk import WorkflowInputError, WorkflowInputResolver
from doubles.brave_core_sdk.prompter import Prompter

SCHEMA = {
    "properties": {
        "developer": {"type": "string", "default": "Extension developer"},
        "track": {"type": "string", "enum": ["full", "ui"], "default": "full"},
        "count": {"type": "integer"},
        "ratio": {"type": "number", "default": 0.5},
        "dry_run": {"type": "boolean", "default": False},
    },
    "required": ["count"],
}


def test_arguments_are_converted_to_declared_types():
    values = WorkflowInputResolver().resolve(SCHEMA, {"count": "3", "ratio": "1.5", "dry_run": "yes"})
    assert values == {
        "developer": "Extension developer",
        "track": "full",
        "count": 3,
        "ratio": 1.5,
        "dry_run": True,
    }


def test_arguments_win_over_stdin_and_stdin_wins_over_defaults():
    values = WorkflowInputResolver().resolve(
        SCHEMA,
        {"count": "1", "developer": "Ada"},
        stdin_text='{"count": 9, "developer": "Bob", "track": "ui"}',
    )
    assert values["count"] == 1
    assert values["developer"] == "Ada"
    assert values["track"] == "ui"


def test_stdin_values_keep_json_types():
    values = WorkflowInputResolver().resolve(SCHEMA, stdin_text='{"count": 4, "dry_run": true}')
    assert values["count"] == 4
    assert values["dry_run"] is True


def test_prompter_answers_only_missing_required_inputs():
    prompter = Prompter({"count": "7"})
    values = WorkflowInputResolver().resolve(SCHEMA, {"track": "ui"}, prompter=prompter)
    assert prompter.asked == ["count"]
    assert values["count"] == 7


def test_missing_required_input_names_it_and_gives_fix():
    with pytest.raises(WorkflowInputError) as raised:
        WorkflowInputResolver().resolve(SCHEMA, {})
    assert raised.value.missing == ("count",)
    assert "missing required input(s): count" in str(raised.value)
    assert "fix: pass each one as name=value" in str(raised.value)


def test_unknown_input_is_an_error_not_ignored():
    with pytest.raises(WorkflowInputError, match="unknown input 'colour'"):
        WorkflowInputResolver().resolve(SCHEMA, {"count": "1", "colour": "red"})


def test_value_outside_enum_is_an_error():
    with pytest.raises(WorkflowInputError, match="invalid value 'expert'"):
        WorkflowInputResolver().resolve(SCHEMA, {"count": "1", "track": "expert"})


def test_bad_integer_text_is_an_error_with_name():
    with pytest.raises(WorkflowInputError, match="'count' must be an integer"):
        WorkflowInputResolver().resolve(SCHEMA, {"count": "three"})


def test_stdin_that_is_not_an_object_is_an_error():
    with pytest.raises(WorkflowInputError, match="stdin must be a JSON object"):
        WorkflowInputResolver().resolve(SCHEMA, stdin_text="[1, 2]")


def test_stdin_bad_json_is_an_error():
    with pytest.raises(WorkflowInputError, match="stdin is not valid JSON"):
        WorkflowInputResolver().resolve(SCHEMA, stdin_text="{nope")


def test_all_problems_are_reported_together():
    with pytest.raises(WorkflowInputError) as raised:
        WorkflowInputResolver().resolve(SCHEMA, {"colour": "red", "count": "x"})
    assert len(raised.value.problems) == 2


def test_malformed_schema_is_a_value_error():
    with pytest.raises(ValueError, match="unsupported type 'date'"):
        WorkflowInputResolver().resolve({"properties": {"when": {"type": "date"}}})


def test_required_name_must_be_declared():
    with pytest.raises(ValueError, match="unknown input"):
        WorkflowInputResolver().resolve({"properties": {}, "required": ["ghost"]})


def test_empty_schema_accepts_no_inputs():
    assert WorkflowInputResolver().resolve({}) == {}


def test_saved_values_sit_between_stdin_and_defaults():
    values = WorkflowInputResolver().resolve(
        SCHEMA,
        {"count": "1"},
        stdin_text='{"track": "ui"}',
        saved={"developer": "Saved Ada", "track": "full"},
    )
    assert values["developer"] == "Saved Ada"
    assert values["track"] == "ui"


def test_stale_saved_value_is_checked_and_reported():
    with pytest.raises(WorkflowInputError) as info:
        WorkflowInputResolver().resolve({"count": "1"}, saved={"track": "nope"})
    assert "track" in str(info.value)


def test_unknown_saved_name_is_an_error():
    with pytest.raises(WorkflowInputError) as info:
        WorkflowInputResolver().resolve(SCHEMA, {"count": "1"}, saved={"gone": "x"})
    assert "gone" in str(info.value)
