class _StubCoreBridge:
    def __init__(self) -> None:
        self.registry_sources: list[str] = []

    def validate_registry_source(self, source: str) -> None:
        self.registry_sources.append(source)
