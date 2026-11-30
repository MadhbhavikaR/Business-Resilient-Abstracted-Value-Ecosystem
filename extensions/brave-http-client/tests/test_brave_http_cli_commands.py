"""Tests for the brave-http-client extension headless CLI commands."""

from __future__ import annotations

import pytest

from brave_core_sdk import CliCommand
from doubles.extensions.brave_http_client.stub_http_client import StubHttpClient

from brave_http_client.brave_http_client_http_cli_commands import HttpCliCommands
from brave_http_client.brave_http_client_http_response import HttpResponse


def _commands(response: HttpResponse) -> tuple[StubHttpClient, dict[str, CliCommand]]:
    client = StubHttpClient(response)
    return client, {command.name: command for command in HttpCliCommands(client).commands()}


@pytest.fixture
def ok_commands() -> tuple[StubHttpClient, dict[str, CliCommand]]:
    response = HttpResponse(status=200, headers={"Content-Type": "text/plain"}, text="hi", content=b"hi")
    return _commands(response)


def test_commands_are_named_and_described(ok_commands) -> None:
    _, commands = ok_commands

    assert set(commands) == {"http:get", "http:request"}
    for command in commands.values():
        assert command.summary.strip()


def test_get_returns_status_headers_and_body(ok_commands) -> None:
    client, commands = ok_commands

    result = commands["http:get"].invoke({"path": "/status"})

    assert result.exit_code == 0
    assert result.text == "hi"
    assert result.data["status"] == 200
    assert result.data["headers"] == {"content-type": "text/plain"}
    assert client.calls == [("GET", "/status", {"caller": "brave-http-client"})]


def test_non_2xx_response_sets_exit_code_one() -> None:
    _, commands = _commands(HttpResponse(status=404, headers={}, text="missing", content=b"missing"))

    result = commands["http:get"].invoke({"path": "/nope"})

    assert result.exit_code == 1
    assert result.data["status"] == 404


def test_request_passes_method_body_and_content_type(ok_commands) -> None:
    client, commands = ok_commands

    commands["http:request"].invoke(
        {
            "method": "POST",
            "path": "/items",
            "body": '{"a": 1}',
            "content_type": "application/json",
        }
    )

    method, path, kwargs = client.calls[-1]
    assert (method, path) == ("POST", "/items")
    assert kwargs == {
        "caller": "brave-http-client",
        "body": '{"a": 1}',
        "content_type": "application/json",
    }


def test_request_rejects_unknown_method(ok_commands) -> None:
    _, commands = ok_commands

    with pytest.raises(ValueError, match="invalid value"):
        commands["http:request"].invoke({"method": "TRACE", "path": "/"})
