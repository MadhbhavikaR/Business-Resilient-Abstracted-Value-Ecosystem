class _Surface:
    def __init__(self) -> None:
        self.blocks: list[dict[str, object]] = []

    def snapshot_bottom_panel(self) -> list[dict[str, object]]:
        return list(self.blocks)

    def load_bottom_panel(self, blocks: list[dict[str, object]]) -> None:
        self.blocks = list(blocks)

    def notify(self, message: str) -> None:
        return None

    def set_workflow_locked(self, locked: bool) -> None:
        return None

    def command_running(self) -> bool:
        return False

    def restore_screen(self, name: str | None) -> None:
        return None
