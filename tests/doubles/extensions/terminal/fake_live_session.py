from __future__ import annotations

from rich.text import Text


class FakeLiveSession:
    def __init__(self) -> None:
        self.is_running = True
        self.writes: list[bytes] = []
        self.stopped = False
        self.version = 0

    def snapshot(self) -> Text:
        return Text("fake-program> ")

    def write(self, data: bytes) -> None:
        self.writes.append(data)

    def resize(self, rows: int, cols: int) -> None:
        return None

    def stop(self) -> None:
        self.is_running = False
        self.stopped = True
