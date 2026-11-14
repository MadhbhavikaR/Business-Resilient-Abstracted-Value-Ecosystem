class ExtensionsPageApp:
    def __init__(self) -> None:
        self.entries: list[dict[str, str]] | None = None
        self.sources: list[str] | None = None

    def open_extensions_page(self, entries: list[dict[str, str]], sources: list[str]) -> None:
        self.entries = entries
        self.sources = sources
