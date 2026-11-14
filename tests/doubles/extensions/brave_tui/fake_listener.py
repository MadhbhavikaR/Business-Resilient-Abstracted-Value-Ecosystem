from doubles.extensions.brave_tui.empty_then_default_source import _EmptyThenDefaultSource


class _FakeListener:
    def __init__(self, source: _EmptyThenDefaultSource) -> None:
        self._source = source

    def attach(self, _surface: object) -> None:
        self._source.add_default()

    def autosave(self) -> None:
        return None
