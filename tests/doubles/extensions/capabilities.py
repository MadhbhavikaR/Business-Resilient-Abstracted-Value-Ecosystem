from __future__ import annotations

from collections.abc import Callable


class Capabilities:
    def __init__(self) -> None:
        self._handlers: dict[str, Callable[[dict[str, object]], dict[str, object]]] = {}

    def register(
        self,
        extension_id: str,
        capability: str,
        handler: Callable[[dict[str, object]], dict[str, object]],
    ) -> None:
        del extension_id
        self._handlers[capability] = handler

    def invoke(self, capability: str, payload: dict[str, object]) -> dict[str, object]:
        handler = self._handlers[capability]
        return handler(payload)
