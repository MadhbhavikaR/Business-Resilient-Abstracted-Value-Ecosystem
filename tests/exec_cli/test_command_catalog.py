"""Tests for CommandCatalog: collecting and looking up commands from extensions."""

from __future__ import annotations

import pytest
from brave.core.config.models import Config
from brave.exec_cli.command_catalog import CommandCatalog
from brave_core_sdk import CliCommand, CliResult
from doubles.exec_cli.commands_extension import CommandsExtension


def _named_commands(*names: str) -> tuple[CliCommand, ...]:
    return tuple(
        CliCommand(name=name, summary=f"run {name}", handler=lambda _i: CliResult(text="")) for name in names
    )


class _SettingsExtension:
    def __init__(self, commands: tuple[CliCommand, ...]) -> None:
        self._commands = commands
        self.seen: dict[str, object] = {}

    def cli_commands(self, config: dict[str, object]) -> tuple[CliCommand, ...]:
        self.seen = dict(config)
        return self._commands


def test_build_collects_commands_from_every_extension() -> None:
    catalog = CommandCatalog.build(
        {"one": CommandsExtension(_named_commands("a:x")), "two": CommandsExtension(_named_commands("b:y"))},
        Config(values={}),
    )  # type: ignore[dict-item]
    assert [entry.command.name for entry in catalog.entries()] == ["a:x", "b:y"]
    assert catalog.get("b:y").extension_name == "two"


def test_build_passes_each_extension_its_own_config_section() -> None:
    settings = _SettingsExtension(_named_commands("a:x"))
    other = _SettingsExtension(_named_commands("b:y"))
    config = Config(values={"extensions.one.choice": "beta", "extensions.two.choice": "gamma"})

    CommandCatalog.build({"one": settings, "two": other}, config)  # type: ignore[dict-item]

    assert settings.seen == {"choice": "beta"}
    assert other.seen == {"choice": "gamma"}


def test_duplicate_name_across_extensions_is_rejected() -> None:
    with pytest.raises(ValueError, match="declared by both"):
        CommandCatalog.build(
            {
                "one": CommandsExtension(_named_commands("same")),
                "two": CommandsExtension(_named_commands("same")),
            },
            Config(values={}),
        )  # type: ignore[dict-item]


def test_unknown_name_error_gives_fix_pointing_to_list() -> None:
    catalog = CommandCatalog.build({"one": CommandsExtension(_named_commands("a:x"))}, Config(values={}))  # type: ignore[dict-item]
    with pytest.raises(ValueError, match="brave exec --list"):
        catalog.get("nope")
