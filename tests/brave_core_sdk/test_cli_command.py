"""Tests for headless CLI command declarations."""

from __future__ import annotations

import pytest
from brave_core_sdk import CliCommand, CliParameter, CliResult


def _echo(inputs: dict[str, str]) -> CliResult:
    return CliResult(text=" ".join(f"{k}={v}" for k, v in sorted(inputs.items())))


def test_resolve_inputs_applies_defaults_and_keeps_supplied_values() -> None:
    command = CliCommand(
        name="contracts:get",
        summary="fetch a contract",
        handler=_echo,
        parameters=(
            CliParameter(name="contract_id", description="id", required=True),
            CliParameter(name="version", description="semver", default="1.0.0"),
        ),
    )

    resolved = command.resolve_inputs({"contract_id": "c-1"})

    assert resolved == {"contract_id": "c-1", "version": "1.0.0"}


def test_resolve_inputs_reports_missing_required_key_with_fix() -> None:
    command = CliCommand(
        name="contracts:get",
        summary="fetch a contract",
        handler=_echo,
        parameters=(CliParameter(name="contract_id", description="id", required=True),),
    )

    with pytest.raises(ValueError) as error:
        command.resolve_inputs({})

    message = str(error.value)
    assert "missing required input(s) for contracts:get: contract_id" in message
    assert "fix: brave exec contracts:get --contract-id <value>" in message


def test_resolve_inputs_rejects_unknown_key() -> None:
    command = CliCommand(name="ping", summary="check", handler=_echo)

    with pytest.raises(ValueError, match="unknown input\\(s\\) for ping: typo"):
        command.resolve_inputs({"typo": "x"})


@pytest.mark.parametrize("name", ["", "has space", "a/b"])
def test_command_name_rejects_invalid_characters(name: str) -> None:
    with pytest.raises(ValueError, match="invalid CLI command name"):
        CliCommand(name=name, summary="x", handler=_echo)


def test_command_rejects_duplicate_parameter_names() -> None:
    with pytest.raises(ValueError, match="repeats parameter"):
        CliCommand(
            name="dup",
            summary="x",
            handler=_echo,
            parameters=(
                CliParameter(name="a", description="one"),
                CliParameter(name="a", description="two"),
            ),
        )
