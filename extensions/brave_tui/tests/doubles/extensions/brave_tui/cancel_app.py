class CancelApp:
    def __init__(self) -> None:
        self.locked_mode = True
        self.workspace_cleared = False

    def clear_workspace(self) -> None:
        self.workspace_cleared = True

    def set_locked_mode(self, locked_mode: bool) -> None:
        self.locked_mode = bool(locked_mode)
