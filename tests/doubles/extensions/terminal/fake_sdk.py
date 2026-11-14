from __future__ import annotations

from doubles.extensions.terminal.fake_runtime import FakeRuntime


class FakeSdk:
    def __init__(self) -> None:
        self.runtime = FakeRuntime()
