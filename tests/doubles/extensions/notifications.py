from __future__ import annotations


class Notifications:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str, str | None]] = []

    def push(self, severity: str, source: str, text: str, action_command: str | None = None) -> str:
        self.calls.append((severity, source, text, action_command))
        return f"n-{len(self.calls)}"
