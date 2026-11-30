from __future__ import annotations

from doubles.extensions.brave_terminal.fake_channel import FakeChannel


class FakeBus:
    def __init__(self) -> None:
        self.channels: dict[str, FakeChannel] = {}

    def create_channel(self, name: str) -> None:
        self.channels.setdefault(name, FakeChannel())

    def get_channel(self, name: str) -> FakeChannel:
        return self.channels[name]

    def publish(self, name: str, item: object) -> None:
        self.channels[name].publish(item)
