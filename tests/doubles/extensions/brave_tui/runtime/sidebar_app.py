class _SidebarApp:
    def __init__(self) -> None:
        self.opened = 0

    def show_session_sidebar(self) -> None:
        self.opened += 1
