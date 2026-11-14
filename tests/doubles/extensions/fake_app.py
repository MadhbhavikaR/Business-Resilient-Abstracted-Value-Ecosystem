from __future__ import annotations


class FakeApp:
    def __init__(self) -> None:
        self.footer_messages: list[str] = []

    def set_footer_message(self, text: str) -> None:
        self.footer_messages.append(text)
