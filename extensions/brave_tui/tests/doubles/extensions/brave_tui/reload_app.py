class ReloadApp:
    def __init__(self) -> None:
        self.footer_messages: list[str] = []
        self.runtime_centers: list[str] = []
        self.locked_mode = False
        self.exit_called = False

    def set_footer_message(self, message: str) -> None:
        self.footer_messages.append(message)

    def set_footer_runtime_center(self, text: str) -> None:
        self.runtime_centers.append(text)

    def set_footer_contributions(self, _contributions: object) -> None:
        return

    def set_footer_icons(self, _icons: object) -> None:
        return

    def exit(self) -> None:
        self.exit_called = True
