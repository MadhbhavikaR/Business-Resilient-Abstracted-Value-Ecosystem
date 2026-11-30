from collections.abc import Callable


class _OverlayApp:
    def __init__(self) -> None:
        self.notification_overlay_lines: list[str] = []
        self.footer_message = ""
        self.unread = 0
        self.runtime_center = ""
        self.page_entries: list[dict[str, object]] = []
        self.on_toggle_read = None
        self.on_action_requested = None

    def set_footer_message(self, text: str) -> None:
        self.footer_message = text

    def set_unread_count(self, unread: int) -> None:
        self.unread = unread

    def set_footer_runtime_center(self, text: str) -> None:
        self.runtime_center = text

    _thread_id = -1

    def call_from_thread(self, callback: Callable[..., object], *args: object, **kwargs: object) -> object:
        return callback(*args, **kwargs)

    def open_notifications_page(
        self,
        entries: list[dict[str, object]],
        on_toggle_read=None,
        on_action_requested=None,
    ) -> None:
        self.page_entries = list(entries)
        self.on_toggle_read = on_toggle_read
        self.on_action_requested = on_action_requested
