"""Tests for the terminal shell session state provider."""

from __future__ import annotations

from pathlib import Path

from brave_terminal.brave_terminal_shell_session import ShellSession
from brave_terminal.brave_terminal_shell_session_state_provider import (
    SHELL_STATE_KEY,
    ShellSessionStateProvider,
)


def test_provider_uses_the_terminal_shell_key() -> None:
    assert ShellSessionStateProvider(None).key == SHELL_STATE_KEY == "terminal.shell"


def test_capture_returns_cwd_and_env(tmp_path: Path) -> None:
    session = ShellSession(start_dir=str(tmp_path))
    session.restore(str(tmp_path), {"FOO": "bar"})

    captured = ShellSessionStateProvider(session).capture()

    assert captured == {"cwd": str(tmp_path), "env": {"FOO": "bar"}}


def test_capture_without_session_returns_none() -> None:
    provider = ShellSessionStateProvider(None)

    assert provider.capture() is None
    assert provider.working_directory() is None
    assert provider.restore({"cwd": "/workspace"}, None) is True


def test_restore_adopts_saved_cwd_and_env(tmp_path: Path) -> None:
    session = ShellSession(start_dir=str(tmp_path))

    restored = ShellSessionStateProvider(session).restore({"cwd": str(tmp_path), "env": {"A": "1"}}, None)

    assert restored is True
    assert session.cwd == str(tmp_path)
    assert session.env == {"A": "1"}


def test_restore_falls_back_to_session_folder_when_state_is_empty(tmp_path: Path) -> None:
    session = ShellSession(start_dir=str(tmp_path))
    other = tmp_path / "other"
    other.mkdir()

    restored = ShellSessionStateProvider(session).restore({}, str(other))

    assert restored is True
    assert session.cwd == str(other)


def test_restore_reports_missing_directory_and_keeps_state(tmp_path: Path) -> None:
    session = ShellSession(start_dir=str(tmp_path))
    missing = tmp_path / "gone"

    restored = ShellSessionStateProvider(session).restore({"cwd": str(missing), "env": None}, None)

    assert restored is False
    assert session.cwd == str(tmp_path)
