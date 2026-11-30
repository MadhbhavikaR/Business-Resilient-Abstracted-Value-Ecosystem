from collections.abc import Callable


class CallFromThreadApp:
    _thread_id = -1

    def __init__(self) -> None:
        self.messages: list[str] = []

    def call_from_thread(self, callback: Callable[..., object], *args: object, **kwargs: object) -> object:
        return callback(*args, **kwargs)

    def set_footer_message(self, text: str) -> None:
        self.messages.append(str(text))
