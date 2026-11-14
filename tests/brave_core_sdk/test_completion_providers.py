"""Tests for the SDK completion contract and its CLI-derived provider."""

import pytest

from brave_core_sdk import (
    CliCommand,
    CliCompletionProvider,
    CliParameter,
    CliResult,
    CompletionItem,
    LiteralArgumentCompletionProvider,
    ValueCompletionProvider,
)


def _handler(_inputs):
    return CliResult(text="ok")


def _commands():
    return (
        CliCommand(
            name="workflow:run",
            summary="Run a workflow",
            handler=_handler,
            parameters=(
                CliParameter(name="developer", description="Developer name.", required=True),
                CliParameter(
                    name="track",
                    description="Track to run.",
                    choices=("ui", "api", "data"),
                    default="ui",
                ),
                CliParameter(
                    name="mode",
                    description="Run mode.",
                    choices=("fast", "full"),
                    default="fast",
                    positional=True,
                ),
            ),
        ),
    )


def test_completion_item_rejects_empty_value_and_description():
    with pytest.raises(ValueError):
        CompletionItem(value=" ", description="x")
    with pytest.raises(ValueError):
        CompletionItem(value="ui", description=" ")


def test_value_provider_filters_by_prefix_and_command():
    provider = ValueCompletionProvider(
        command_token="/login",
        values=lambda: ("copilot", "github", "azure"),
        description="Auth provider",
    )

    values = [item.value for item in provider.complete("/login", "co")]
    assert values == ["copilot"]
    assert provider.complete("/status", "") == ()
    assert provider.complete("/login", "copilot extra") == ()


def test_literal_provider_suggests_keyword_at_its_position():
    provider = LiteralArgumentCompletionProvider(
        command_token="/session:delete",
        position=1,
        literals=("confirm",),
        description="Confirm delete",
    )

    assert provider.complete("/session:delete", " ") == ()
    assert [i.value for i in provider.complete("/session:delete", "work ")] == ["work confirm"]
    assert [i.value for i in provider.complete("/session:delete", "work c")] == ["work confirm"]
    assert provider.complete("/session:delete", "") == ()
    assert provider.complete("/session:delete", "work x") == ()
    assert provider.complete("/session:delete", "work confirm ") == ()
    assert provider.complete("/reload", "work ") == ()


def test_literal_provider_at_position_zero_suggests_first_token():
    provider = LiteralArgumentCompletionProvider(
        command_token="/reload",
        position=0,
        literals=("confirm",),
        description="Confirm reload",
    )

    assert [i.value for i in provider.complete("/reload", " ")] == ["confirm"]
    assert [i.value for i in provider.complete("/reload", " c")] == ["confirm"]
    assert provider.complete("/reload", " x") == ()


def test_cli_provider_suggests_option_choices_after_flag():
    provider = CliCompletionProvider(commands=_commands())

    values = [item.value for item in provider.complete("/workflow:run", "--track ")]
    assert values == ["--track ui", "--track api", "--track data"]


def test_cli_provider_filters_option_choices_by_typed_prefix():
    provider = CliCompletionProvider(commands=_commands())

    values = [item.value for item in provider.complete("/workflow:run", "--developer Ada --track a")]
    assert values == ["--developer Ada --track api"]


def test_cli_provider_suggests_flags_when_typing_dashes():
    provider = CliCompletionProvider(commands=_commands())

    values = [item.value for item in provider.complete("/workflow:run", "--tr")]
    assert values == ["--track"]


def test_cli_provider_suggests_positional_choices_after_required_value_filled():
    provider = CliCompletionProvider(commands=_commands())

    values = [item.value for item in provider.complete("/workflow:run", "--developer Ada ")]
    assert "--developer Ada fast" in values
    assert "--developer Ada full" in values


def test_cli_provider_returns_nothing_for_unknown_command():
    provider = CliCompletionProvider(commands=_commands())

    assert provider.complete("/nope", "") == ()
