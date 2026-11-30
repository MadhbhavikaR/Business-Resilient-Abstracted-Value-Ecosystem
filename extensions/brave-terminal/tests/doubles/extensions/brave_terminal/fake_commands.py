from __future__ import annotations


class FakeCommands:
    def __init__(self) -> None:
        self.registered: list[str] = []

    def register(self, command: str, **_kwargs: object) -> None:
        self.registered.append(command)
