"""Tests for CommandArgumentParserBuilder: argparse parsers built from CliCommand."""

from __future__ import annotations

import pytest
from brave.exec_cli.command_argument_parser_builder import CommandArgumentParserBuilder
from brave_core_sdk import CliCommand, CliParameter, CliResult


def _command(parameters: tuple[CliParameter, ...] = ()) -> CliCommand:
    return CliCommand(
        name="contracts:get",
        summary="fetch a contract",
        handler=lambda _inputs: CliResult(text="ok"),
        parameters=parameters,
    )


_PARAMETERS = (
    CliParameter(name="contract_id", description="id", required=True, positional=True),
    CliParameter(name="version", description="semver", default="1.0.0"),
    CliParameter(name="mode", description="mode", choices=("fast", "full"), default="fast"),
)


def test_parser_help_lists_every_input_with_choices_and_default() -> None:
    text = CommandArgumentParserBuilder().build(_command(_PARAMETERS)).format_help()
    for name in ("contract_id", "--version", "--mode", "--json"):
        assert name in text
    assert "fast" in text and "full" in text


def test_to_inputs_keeps_supplied_values_and_leaves_defaults_to_invoke() -> None:
    builder = CommandArgumentParserBuilder()
    command = _command(_PARAMETERS)
    parsed = builder.build(command).parse_args(["c-1", "--version", "2.0.0"])
    assert builder.to_inputs(parsed, command) == {"contract_id": "c-1", "version": "2.0.0"}
    assert command.resolve_inputs(builder.to_inputs(parsed, command)) == {
        "contract_id": "c-1",
        "version": "2.0.0",
        "mode": "fast",
    }


def test_choice_outside_allowed_values_is_rejected() -> None:
    parser = CommandArgumentParserBuilder().build(_command(_PARAMETERS))
    with pytest.raises(SystemExit):
        parser.parse_args(["c-1", "--mode", "turbo"])


def test_required_positional_after_optional_is_rejected() -> None:
    parameters = (
        CliParameter(name="a", description="a", positional=True),
        CliParameter(name="b", description="b", required=True, positional=True),
    )
    with pytest.raises(ValueError, match="follows an optional one"):
        CommandArgumentParserBuilder().build(_command(parameters))


def test_reserved_parameter_name_is_rejected() -> None:
    with pytest.raises(ValueError, match="reserved"):
        CommandArgumentParserBuilder().build(_command((CliParameter(name="json", description="clash"),)))
