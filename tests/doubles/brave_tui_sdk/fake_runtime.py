from collections.abc import Callable


class FakeRuntime:
    commands = None

    def register_prefix_completer(self, prefix: str, completer: Callable[..., object]) -> None:
        self.last = (prefix, completer)

    def register_input_prefix(self, prefix: str, handler: Callable[..., object]) -> None:
        self.last = (prefix, handler)
