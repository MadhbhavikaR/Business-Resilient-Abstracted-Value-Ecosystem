from __future__ import annotations

from doubles.extensions.terminal.fake_capabilities import FakeCapabilities
from doubles.extensions.terminal.test_terminal_handlers.fake_runtime import FakeRuntime


class FakeSdk:
    def __init__(self) -> None:
        self.runtime = FakeRuntime()
        self.capabilities = FakeCapabilities()
