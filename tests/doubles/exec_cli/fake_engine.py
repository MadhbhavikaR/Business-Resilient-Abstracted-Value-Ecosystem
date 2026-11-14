from __future__ import annotations

from brave_core_sdk import ExtensionContract


class FakeEngine:
    def __init__(self, extensions: dict[str, ExtensionContract]) -> None:
        self.extensions = extensions
        self.stopped = False

    def stop(self) -> None:
        self.stopped = True
