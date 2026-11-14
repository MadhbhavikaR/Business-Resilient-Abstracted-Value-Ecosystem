from collections.abc import Callable


class _AnsweringRuntime:
    def __init__(self, values: dict[str, object] | None) -> None:
        self._values = values
        self.schemas: list[dict[str, object]] = []

    def open_input_form_popup(self, schema: dict[str, object], on_done: Callable[[object], None]) -> None:
        self.schemas.append(schema)
        on_done(self._values)
