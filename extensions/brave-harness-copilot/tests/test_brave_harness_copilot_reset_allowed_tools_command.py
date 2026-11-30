"""Tests for the /copilot:reset-allowed-tools command."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from brave_harness_copilot.brave_harness_copilot_reset_allowed_tools_command import (
    COMMAND,
    CopilotResetAllowedToolsCommand,
)
from brave_agents_sdk.harness_approval_store import HarnessApprovalStore


class _Commands:
    def __init__(self) -> None:
        self.handlers: dict[str, Any] = {}

    def register(self, name: str, *, description: str, handler: Any, man_page: str) -> None:
        self.handlers[name] = handler


def test_reset_clears_the_copilot_approvals_and_keeps_other_harnesses(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("BRAVE_HOME", str(tmp_path / "brave-home"))
    store = HarnessApprovalStore()
    store.add("copilot", "Run ls")
    store.add("other", "Run ls")
    commands = _Commands()
    command = CopilotResetAllowedToolsCommand()
    assert command.register({"tui.sdk": SimpleNamespace(commands=commands)})

    message = commands.handlers[COMMAND](None, "")

    assert "cleared 1" in message
    assert not HarnessApprovalStore().is_approved("copilot", "Run ls")
    assert HarnessApprovalStore().is_approved("other", "Run ls")
