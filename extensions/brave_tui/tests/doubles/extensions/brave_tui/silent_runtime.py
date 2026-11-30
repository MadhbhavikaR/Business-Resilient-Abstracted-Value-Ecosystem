from collections.abc import Callable


class _SilentRuntime:
    def open_input_form_popup(self, schema: dict[str, object], on_done: Callable[[object], None]) -> None:
        return None

    def close_input_form_popup(self) -> None:
        self.closed = True
