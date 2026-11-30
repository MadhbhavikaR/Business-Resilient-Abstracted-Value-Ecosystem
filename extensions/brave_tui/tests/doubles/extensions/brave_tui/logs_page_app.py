class LogsPageApp:
    def __init__(self) -> None:
        self.entries: list[dict[str, str]] = []
        self.detail_loader = None

    def open_logs_page(self, entries: list[dict[str, str]], detail_loader=None) -> None:
        self.entries = entries
        self.detail_loader = detail_loader
