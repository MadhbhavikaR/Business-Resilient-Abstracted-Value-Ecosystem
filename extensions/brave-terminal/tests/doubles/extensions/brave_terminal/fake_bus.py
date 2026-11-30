from __future__ import annotations


class FakeBus:
    def __init__(self) -> None:
        self.published: list[tuple[str, object]] = []
        self.channels: dict[str, object] = {}

    def create_channel(self, name: str) -> None:
        self.channels.setdefault(name, object())

    def publish(self, name: str, item: object) -> None:
        self.published.append((name, item))
