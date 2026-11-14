from __future__ import annotations


class Commands:
    def __init__(self) -> None:
        self.registered: dict[str, dict[str, object]] = {}

    def register(
        self,
        command: str,
        description: str = "",
        handler=None,
        allow_when_locked: bool = False,
        man_page: str = "",
    ) -> None:
        self.registered[command] = {
            "description": description,
            "handler": handler,
            "allow_when_locked": allow_when_locked,
            "man_page": man_page,
        }
