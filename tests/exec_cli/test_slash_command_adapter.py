"""Tests for SlashCommandAdapter: slash syntax only, same handler path as argparse."""

from __future__ import annotations

import pytest
from brave.core.config.models import Config
from brave.exec_cli.command_catalog import CommandCatalog
from brave.exec_cli.slash_command_adapter import SlashCommandAdapter
from brave_core_sdk import CliCommand, CliParameter, CliResult
from doubles.exec_cli.commands_extension import CommandsExtension


def _adapter(calls: list[dict[str, str]]) -> SlashCommandAdapter:
    def handler(inputs: dict[str, str]) -> CliResult:
        calls.append(dict(inputs))
        return CliResult(text="ok", data=dict(inputs))

    command = CliCommand(
        name="contracts:get",
        summary="fetch a contract",
        handler=handler,
        parameters=(
            CliParameter(name="contract_id", description="id", required=True),
            CliParameter(name="mode", description="mode", choices=("fast", "full"), default="fast"),
        ),
    )

    return SlashCommandAdapter(
        CommandCatalog.build({"demo": CommandsExtension((command,))}, Config(values={}))
    )  # type: ignore[dict-item]


def test_execute_passes_key_value_inputs_to_handler() -> None:
    calls: list[dict[str, str]] = []
    result = _adapter(calls).execute("/contracts:get contract_id=c-1")
    assert result.data == {"contract_id": "c-1", "mode": "fast"}
    assert calls == [{"contract_id": "c-1", "mode": "fast"}]


def test_value_outside_choices_is_rejected_with_fix() -> None:
    with pytest.raises(ValueError, match="fix: use one of fast, full"):
        _adapter([]).execute("/contracts:get contract_id=c-1 mode=turbo")


def test_bare_token_is_an_error_not_silently_dropped() -> None:
    with pytest.raises(ValueError, match="fix: write /contracts:get key=value"):
        SlashCommandAdapter.parse("/contracts:get contract_id=c-1 oops")


def test_line_must_start_with_slash() -> None:
    with pytest.raises(ValueError, match="must start with '/'"):
        SlashCommandAdapter.parse("contracts:get contract_id=c-1")


def test_duplicate_key_is_rejected() -> None:
    with pytest.raises(ValueError, match="given twice"):
        SlashCommandAdapter.parse("/contracts:get contract_id=a contract_id=b")
