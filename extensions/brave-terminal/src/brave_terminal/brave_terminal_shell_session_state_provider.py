"""Saves the shell working directory and environment into a BRAVE session."""

from __future__ import annotations

from typing import Any

from brave_core_sdk import SessionStateProvider
from brave_terminal.brave_terminal_shell_session import ShellSession

SHELL_STATE_KEY = "terminal.shell"


class ShellSessionStateProvider(SessionStateProvider):
    """Session state provider for the ``!`` shell. Holds the live shell session."""

    key = SHELL_STATE_KEY

    def __init__(self, session: ShellSession | None) -> None:
        self._session = session

    def capture(self) -> dict[str, Any] | None:
        if self._session is None:
            return None
        env = self._session.env
        return {"cwd": self._session.cwd, "env": dict(env) if env is not None else None}

    def working_directory(self) -> str | None:
        if self._session is None:
            return None
        return self._session.cwd or None

    def restore(self, state: dict[str, Any], fallback_cwd: str | None) -> bool:
        if self._session is None:
            return True
        cwd = state.get("cwd") or fallback_cwd
        if not cwd:
            return True
        env = state.get("env")
        return self._session.restore(str(cwd), dict(env) if isinstance(env, dict) else None)
