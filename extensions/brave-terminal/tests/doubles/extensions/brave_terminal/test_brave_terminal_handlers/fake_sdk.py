from __future__ import annotations

from doubles.extensions.brave_terminal.fake_capabilities import FakeCapabilities
from doubles.extensions.brave_terminal.fake_commands import FakeCommands
from doubles.extensions.brave_terminal.test_brave_terminal_handlers.fake_runtime import FakeRuntime


class FakeSdk:
    def __init__(self) -> None:
        self.runtime = FakeRuntime()
        self.capabilities = FakeCapabilities()
        self.commands = FakeCommands()
