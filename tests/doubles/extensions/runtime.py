from __future__ import annotations


class Runtime:
    def __init__(self) -> None:
        self.popup_calls: list[dict[str, object]] = []
        self.workspace_page_calls: list[dict[str, str]] = []
        self.workspace_screen_calls: list[dict[str, object]] = []

    def open_input_form_popup(self, **kwargs) -> None:
        self.popup_calls.append(dict(kwargs))

    def open_workspace_screen(self, **kwargs) -> None:
        self.workspace_screen_calls.append(dict(kwargs))

    def show_workspace_markdown_page(
        self,
        title: str,
        markdown: str,
        next_command: str = "",
        previous_command: str = "",
        owner: str | None = None,
    ) -> None:
        self.workspace_page_calls.append(
            {
                "title": title,
                "markdown": markdown,
                "next_command": next_command,
                "previous_command": previous_command,
            }
        )

    def show_workspace_layout_page(
        self,
        title: str,
        layout: dict[str, object],
        next_command: str = "",
        previous_command: str = "",
        owner: str | None = None,
    ) -> None:
        markdown_blocks: list[str] = []

        def collect(node: object) -> None:
            if not isinstance(node, dict):
                return
            node_type = str(node.get("type", "")).strip().lower()
            if node_type in {"markdown", "text", "code"}:
                markdown_blocks.append(str(node.get("value", "")))
            child = node.get("child")
            if isinstance(child, dict):
                collect(child)
            children = node.get("children")
            if isinstance(children, list):
                for item in children:
                    collect(item)

        collect(layout)
        self.workspace_page_calls.append(
            {
                "title": title,
                "markdown": "\n\n".join(markdown_blocks),
                "layout": layout,
                "next_command": next_command,
                "previous_command": previous_command,
            }
        )
