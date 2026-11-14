from __future__ import annotations


class FakeRuntime:
    def __init__(self) -> None:
        self.blocks: list[dict[str, object]] = []

    def append_bottom_panel(self, **block: object) -> None:
        self.blocks.append(block)
