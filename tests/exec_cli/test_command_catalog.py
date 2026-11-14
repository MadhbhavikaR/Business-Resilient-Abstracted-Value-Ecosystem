"""Tests for CommandCatalog: collecting and looking up commands from extensions."""

from __future__ import annotations

import pytest
from brave.exec_cli.command_catalog import CommandCatalog
from brave_core_sdk import CliCommand, CliResult
from doubles.exec_cli.commands_extension import CommandsExtension


def _named_commands(*names: str) -> tuple[CliCommand, ...]:
    return tuple(
        CliCommand(name=name, summary=f"run {name}", handler=lambda _i: CliResult(text="")) for name in names
    )


def test_build_collects_commands_from_every_extension() -> None:
    catalog = CommandCatalog.build(
        {"one": CommandsExtension(_named_commands("a:x")), "two": CommandsExtension(_named_commands("b:y"))}
    )  # type: ignore[dict-item]
    assert [entry.command.name for entry in catalog.entries()] == ["a:x", "b:y"]
    assert catalog.get("b:y").extension_name == "two"


def test_duplicate_name_across_extensions_is_rejected() -> None:
    with pytest.raises(ValueError, match="declared by both"):
        CommandCatalog.build(
            {
                "one": CommandsExtension(_named_commands("same")),
                "two": CommandsExtension(_named_commands("same")),
            }
        )  # type: ignore[dict-item]


def test_unknown_name_error_gives_fix_pointing_to_list() -> None:
    catalog = CommandCatalog.build({"one": CommandsExtension(_named_commands("a:x"))})  # type: ignore[dict-item]
    with pytest.raises(ValueError, match="brave exec --list"):
        catalog.get("nope")
