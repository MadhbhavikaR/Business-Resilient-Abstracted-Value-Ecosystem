import threading


class _WorkspaceApp:
    _thread_id = threading.get_ident()

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str, str]] = []
        self.layout_calls: list[tuple[str, str, int, str, str]] = []
        self.command_center_visible: bool | None = None
        self.unread_count: int = 0
        self.runtime_center: str = ""

    def render_workspace_markdown(
        self,
        title: str,
        markdown: str,
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        self.calls.append((title, markdown, next_command, previous_command))

    def render_workspace_layout(
        self,
        title: str,
        layout: dict[str, object],
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        children = layout.get("children")
        child_count = len(children) if isinstance(children, list) else 0
        self.layout_calls.append(
            (
                title,
                str(layout.get("type", "")),
                child_count,
                next_command,
                previous_command,
            )
        )

    def set_workspace_command_center_visible(self, visible: bool) -> None:
        self.command_center_visible = bool(visible)

    def set_unread_count(self, unread: int) -> None:
        self.unread_count = int(unread)

    def set_footer_runtime_center(self, text: str) -> None:
        self.runtime_center = str(text)
