"""Tests for the auth extension headless CLI commands."""

from __future__ import annotations

import pytest

from brave_core_sdk import CliCommand

from brave_auth.brave_auth_cli_commands import AuthCliCommands
from doubles.extensions.brave_auth.stub_auth_client import StubAuthClient


@pytest.fixture
def commands() -> dict[str, CliCommand]:
    client = StubAuthClient(("github", "corp"))
    return {command.name: command for command in AuthCliCommands(client).commands()}


def test_commands_are_named_and_described(commands: dict[str, CliCommand]) -> None:
    assert set(commands) == {"auth:providers", "auth:check"}
    for command in commands.values():
        assert command.summary.strip()


def test_providers_lists_configured_names(commands: dict[str, CliCommand]) -> None:
    result = commands["auth:providers"].invoke({})

    assert result.exit_code == 0
    assert result.data == {"providers": ["github", "corp"]}
    assert result.text == "github\ncorp"


def test_providers_reports_empty_list_with_fix(commands: dict[str, CliCommand]) -> None:
    empty = {c.name: c for c in AuthCliCommands(StubAuthClient(())).commands()}

    result = empty["auth:providers"].invoke({})

    assert result.data == {"providers": []}
    assert "fix:" in result.text


def test_check_never_prints_the_token(commands: dict[str, CliCommand]) -> None:
    result = commands["auth:check"].invoke({"provider": "github"})

    assert result.exit_code == 0
    assert "secret-token-value" not in result.text
    assert "secret-token-value" not in str(result.data)
    assert result.data["token_acquired"] is True
    assert result.data["token_length"] == len("secret-token-value")


def test_check_requires_provider(commands: dict[str, CliCommand]) -> None:
    with pytest.raises(ValueError, match="missing required input"):
        commands["auth:check"].invoke({})


def test_check_passes_env_when_given() -> None:
    client = StubAuthClient(("github",))
    check = {c.name: c for c in AuthCliCommands(client).commands()}["auth:check"]

    check.invoke({"provider": "github", "env": "prod"})

    assert client.calls == [("github", "prod")]
