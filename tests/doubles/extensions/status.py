from __future__ import annotations


class Status:
    def __init__(self) -> None:
        self.lines: list[tuple[str, str, str]] = []
        self.icons: list[tuple[str, str, str, str]] = []

    def set(
        self,
        extension_id: str,
        slot: str,
        text: str,
        priority: int = 0,
        context: str = "global",
    ) -> None:
        del priority, context
        self.lines.append((extension_id, slot, text))

    def set_icon(
        self,
        extension_id: str,
        icon_id: str,
        icon: str,
        value: str,
        tooltip: str,
        active: bool = True,
        priority: int = 0,
        context: str = "global",
    ) -> None:
        del active, priority, context
        self.icons.append((extension_id, icon_id, f"{icon} {value}", tooltip))
