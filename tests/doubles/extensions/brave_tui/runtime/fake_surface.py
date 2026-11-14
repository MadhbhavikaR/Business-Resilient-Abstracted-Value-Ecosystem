class FakeSurface:
    def __init__(self) -> None:
        self.blocks: list[dict[str, object]] = []
        self.messages: list[str] = []
        self.locked = False
        self.command_busy = False
        self.screens: list[str | None] = []

    def snapshot_bottom_panel(self) -> list[dict[str, object]]:
        return list(self.blocks)

    def load_bottom_panel(self, blocks: list[dict[str, object]]) -> None:
        self.blocks = list(blocks)

    def notify(self, message: str) -> None:
        self.messages.append(message)

    def set_workflow_locked(self, locked: bool) -> None:
        self.locked = bool(locked)

    def command_running(self) -> bool:
        return self.command_busy

    def restore_screen(self, name: str | None) -> None:
        self.screens.append(name)
