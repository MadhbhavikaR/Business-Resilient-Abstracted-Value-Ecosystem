class FakeApp:
    def __init__(self) -> None:
        self.sidebar_opens = 0

    def show_session_sidebar(self) -> None:
        self.sidebar_opens += 1
