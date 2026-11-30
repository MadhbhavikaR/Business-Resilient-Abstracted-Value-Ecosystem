from __future__ import annotations


class FakeRuntime:
    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []
        self.prefixes: dict[str, object] = {}
        self.inline_prefixes: dict[str, object] = {}
        self.completers: dict[str, object] = {}
        self.workers: list[tuple[str, object]] = []

    def register_input_prefix(self, prefix: str, handler: object) -> None:
        self.prefixes[prefix] = handler

    def register_inline_prefix(self, prefix: str, handler: object) -> None:
        self.inline_prefixes[prefix] = handler

    def register_prefix_completer(self, prefix: str, completer: object) -> None:
        self.completers[prefix] = completer

    def set_command_center_text(self, text: str) -> None:
        self.calls.append(("text", text))

    def set_command_center_read_only(self, read_only: bool) -> None:
        self.calls.append(("read_only", read_only))

    def append_bottom_panel(self, **block: object) -> None:
        self.calls.append(("panel", block))

    def start_live_terminal(self, session: object, on_exit: object) -> None:
        self.calls.append(("live", session))
        self.live_on_exit = on_exit

    def spawn(self, name: str, source: str, worker: object, *, persistent: bool = False) -> str:
        self.workers.append((name, worker))
        return name
