"""Tests for ExecOutputRenderer: text and JSON output shapes."""

from __future__ import annotations

import json

from brave.exec_cli.catalog_entry import CatalogEntry
from brave.exec_cli.exec_output_renderer import ExecOutputRenderer
from brave_core_sdk import CliCommand, CliResult


def _entry(name: str) -> CatalogEntry:
    command = CliCommand(name=name, summary=f"run {name}", handler=lambda _i: CliResult(text=""))
    return CatalogEntry(extension_name="demo", command=command)


def test_render_result_text_returns_result_text() -> None:
    result = CliResult(text="hello", data={"k": "v"})
    assert ExecOutputRenderer.render_result("say", result, as_json=False) == "hello"


def test_render_result_json_wraps_text_and_data() -> None:
    result = CliResult(text="hello", data={"k": "v"})
    payload = json.loads(ExecOutputRenderer.render_result("say", result, as_json=True))
    assert payload["data"] == {"k": "v"}
    assert payload["text"] == "hello"


def test_render_list_text_has_one_line_per_command() -> None:
    text = ExecOutputRenderer.render_list([_entry("a:x"), _entry("b:y")], as_json=False)
    lines = text.splitlines()
    assert [line.split()[0] for line in lines] == ["a:x", "b:y"]


def test_render_list_empty_names_the_fix() -> None:
    text = ExecOutputRenderer.render_list([], as_json=False)
    assert "fix:" in text
