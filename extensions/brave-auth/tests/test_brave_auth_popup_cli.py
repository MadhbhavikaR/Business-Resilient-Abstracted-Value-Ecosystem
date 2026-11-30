"""Tests for the headless auth popup CLI commands."""

from __future__ import annotations

import pytest

from brave_auth.brave_auth_popup_cli_commands import AuthPopupCliCommands

_COMMANDS = {command.name: command for command in AuthPopupCliCommands().commands()}
_MASK = "********"


def _run(name: str, args: dict[str, str]):
    return _COMMANDS[name].handler(args)


def test_registers_mode_kind_and_device_commands() -> None:
    assert set(_COMMANDS) == {
        "auth:popup:mode",
        "auth:popup:basic",
        "auth:popup:personal_access_token",
        "auth:popup:authorization_header",
        "auth:popup:environment",
        "auth:popup:client_credentials",
        "auth:popup:device",
        "auth:popup:capture",
    }


def test_basic_accepts_and_masks_password() -> None:
    result = _run("auth:popup:basic", {"username": "alice", "password": "s3cret"})

    assert result.data["accepted"] == {"username": "alice", "password": _MASK}
    assert "s3cret" not in result.text


def test_basic_missing_password_raises_with_fix() -> None:
    with pytest.raises(ValueError, match="fix:"):
        _run("auth:popup:basic", {"username": "alice", "password": ""})


def test_personal_access_token_masks_token() -> None:
    result = _run("auth:popup:personal_access_token", {"token": "ghp_value"})

    assert result.data["accepted"] == {"token": _MASK}


def test_personal_access_token_missing_token_raises() -> None:
    with pytest.raises(ValueError, match="fix:"):
        _run("auth:popup:personal_access_token", {"token": "   "})


def test_authorization_header_value_is_masked_in_output() -> None:
    result = _run("auth:popup:authorization_header", {"authorization_header": "Bearer abc123"})

    assert result.data["accepted"] == {"authorization_header": _MASK}
    assert "abc123" not in result.text


def test_environment_needs_no_input() -> None:
    result = _run("auth:popup:environment", {})

    assert result.data == {"kind": "environment", "accepted": {}}
    assert "needs no input" in result.text


def test_client_credentials_needs_no_input() -> None:
    result = _run("auth:popup:client_credentials", {})

    assert result.data == {"kind": "client_credentials", "accepted": {}}


def test_device_requires_code_and_url() -> None:
    with pytest.raises(ValueError, match="fix:"):
        _run("auth:popup:device", {"user_code": "ABCD"})


def test_device_accepts_optional_message() -> None:
    result = _run(
        "auth:popup:device",
        {
            "user_code": "ABCD-1234",
            "verification_url": "https://example.test/device",
            "message": "Open the page",
        },
    )

    assert result.data["accepted"] == {
        "user_code": "ABCD-1234",
        "verification_url": "https://example.test/device",
        "message": "Open the page",
    }


def test_mode_routes_to_the_chosen_kind() -> None:
    result = _run("auth:popup:mode", {"kind": "basic", "username": "bob", "password": "pw"})

    assert result.data["kind"] == "basic"
    assert result.data["accepted"]["username"] == "bob"


def test_mode_rejects_unknown_kind_with_fix() -> None:
    with pytest.raises(ValueError, match="fix: use one of"):
        _run("auth:popup:mode", {"kind": "unknown"})


def test_capture_rejects_non_https_origin_with_fix() -> None:
    with pytest.raises(ValueError, match="fix:"):
        _run("auth:popup:capture", {"provider": "capture", "origin": "ftp://example.test"})
