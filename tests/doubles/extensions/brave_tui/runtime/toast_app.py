import threading


class _ToastApp:
    _thread_id = threading.get_ident()

    def __init__(self) -> None:
        self.toasts: list[tuple[str, str, float]] = []

    def set_unread_count(self, unread: int) -> None:
        """Accept the unread badge update that the notification center sends."""

    def show_timed_toast(self, message: str, severity: str, timeout: float) -> None:
        self.toasts.append((message, severity, timeout))
