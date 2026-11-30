class SpyExtension:
    def __init__(self) -> None:
        self.config: dict[str, object] | None = None

    def on_initialize(self, config: dict[str, object] | None = None) -> None:
        self.config = dict(config or {})

    def provide_services(self, _context: object) -> dict[str, object]:
        return {}

    def run(self, _context: object) -> list[object]:
        return []
