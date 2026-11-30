from __future__ import annotations

from collections import deque

from brave_core_sdk import Output


class FakeChannel:
    def __init__(self) -> None:
        self.items: deque[Output] = deque()

    def publish(self, item: Output) -> None:
        self.items.append(item)

    def receive(self) -> Output | None:
        return self.items.popleft() if self.items else None
