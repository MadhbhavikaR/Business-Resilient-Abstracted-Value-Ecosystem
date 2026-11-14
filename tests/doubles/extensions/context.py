from __future__ import annotations


class Context:
    def __init__(self, services: object | None = None) -> None:
        self.services = services
