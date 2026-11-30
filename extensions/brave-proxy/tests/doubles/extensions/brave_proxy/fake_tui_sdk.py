"""Fake TUI SDK for brave-proxy tests."""

from __future__ import annotations

from doubles.extensions.brave_proxy.fake_tui_runtime import FakeTuiRuntime
from doubles.extensions.commands import Commands


class FakeTuiSdk:
    def __init__(self, runtime: FakeTuiRuntime | None = None) -> None:
        self.commands = Commands()
        self.runtime = runtime or FakeTuiRuntime()
