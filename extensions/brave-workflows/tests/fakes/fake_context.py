from pathlib import Path


class FakeContext:
    def __init__(self, services: dict[str, object], root: Path | None = None) -> None:
        self.services = services
        self.root = root
