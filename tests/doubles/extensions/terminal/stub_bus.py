from __future__ import annotations


class StubBus:
    def create_channel(self, name: str) -> None:
        return None

    def get_channel(self, name: str) -> object:
        return None

    def publish(self, name: str, item: object) -> None:
        return None
