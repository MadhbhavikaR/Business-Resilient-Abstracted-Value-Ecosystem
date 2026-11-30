from __future__ import annotations

from pathlib import Path


class Context:
    def __init__(self, services: object | None = None, root: Path | None = None) -> None:
        self.services = services
        self.root = root
