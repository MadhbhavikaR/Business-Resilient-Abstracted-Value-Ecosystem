"""Tests for the /copilot:mode popup."""

from __future__ import annotations

from typing import Any

import pytest

from brave_harness_copilot.brave_harness_copilot_mode_command import CopilotModeCommand, _AUTOPILOT_NOTE

_AUTOPILOT = "https://agentclientprotocol.com/protocol/session-modes#autopilot"
_AGENT = "https://agentclientprotocol.com/protocol/session-modes#agent"
_CARDS = [
    {"id": _AGENT, "name": "Agent", "description": "Default agent mode"},
    {"id": _AUTOPILOT, "name": "Autopilot", "description": "Runs until done"},
]


class _FakeAdapter:
    def __init__(self) -> None:
        self.chosen: list[str] = []

    def list_modes(self) -> list[dict[str, str]]:
        return _CARDS

    def current_mode(self) -> str:
        return _AGENT

    def set_mode(self, mode_id: str) -> None:
        self.chosen.append(mode_id)


class _ImmediateApp:
    def call_from_thread(self, fn: Any, *args: Any) -> None:
        fn(*args)


class _FakeRuntime:
    def __init__(self) -> None:
        self.panel: list[tuple[str, str]] = []

    def append_bottom_panel(self, header: str, body: str, **_: Any) -> None:
        self.panel.append((header, body))


def _pick_option(monkeypatch: pytest.MonkeyPatch, option_index: int) -> None:
    def fake_render_form(
        _services: Any, _harness: str, _title: str, _message: str, fields: list[dict]
    ) -> dict:
        return {"mode": fields[0]["options"][option_index]}

    monkeypatch.setattr(
        "brave_harness_copilot.brave_harness_copilot_mode_command.render_form",
        fake_render_form,
    )


def test_choosing_autopilot_applies_it_and_warns_about_permissions(monkeypatch: pytest.MonkeyPatch) -> None:
    _pick_option(monkeypatch, 1)
    adapter = _FakeAdapter()
    runtime = _FakeRuntime()

    CopilotModeCommand(adapter)._pick(_ImmediateApp(), runtime)

    assert adapter.chosen == [_AUTOPILOT]
    assert runtime.panel[-1][1] == f"Mode set to Autopilot. {_AUTOPILOT_NOTE}"


def test_choosing_agent_applies_it_without_the_autopilot_note(monkeypatch: pytest.MonkeyPatch) -> None:
    _pick_option(monkeypatch, 0)
    adapter = _FakeAdapter()
    runtime = _FakeRuntime()

    CopilotModeCommand(adapter)._pick(_ImmediateApp(), runtime)

    assert adapter.chosen == [_AGENT]
    assert runtime.panel[-1][1] == "Mode set to Agent."
