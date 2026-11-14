from __future__ import annotations


class FakeCapabilities:
    def __init__(self) -> None:
        self.registered: dict[str, tuple[str, object]] = {}

    def register(self, extension_id: str, capability: str, handler) -> None:
        self.registered[capability] = (extension_id, handler)
