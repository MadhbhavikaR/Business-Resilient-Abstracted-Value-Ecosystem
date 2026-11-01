"""Workspace widget container for extension-owned surface content."""

from __future__ import annotations

import json

from rich.syntax import Syntax
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer, Vertical
from textual.message import Message
from textual.widget import Widget
from textual.widgets import Button, Collapsible, Markdown, Static, Tree

from tui_shell.command_center import CommandCenterWidget
from tui_shell.workspace_preview_renderer import WorkspacePreviewRenderer


class WorkspaceWidget(Vertical):
    """Primary visual canvas reserved for extension-managed surfaces."""

    class NextRequested(Message):
        def __init__(self, command: str) -> None:
            super().__init__()
            self.command = command

    class PreviousRequested(Message):
        def __init__(self, command: str) -> None:
            super().__init__()
            self.command = command

    class SectionActionRequested(Message):
        """Generic workspace layout action request."""

        def __init__(self, command: str) -> None:
            super().__init__()
            self.command = command

    def __init__(self, command_center: CommandCenterWidget) -> None:
        super().__init__(id="workspace")
        self._previous_command = ""
        self._next_command = ""
        self._command_center = command_center
        self._action_commands: dict[str, str] = {}
        self._action_counter = 0
        self._preview_renderer = WorkspacePreviewRenderer()

    def compose(self) -> ComposeResult:
        yield Static("WORKSPACE", id="workspace-title")
        yield ScrollableContainer(Markdown("", id="workspace-page"), id="workspace-page-scroll")
        yield ScrollableContainer(
            Vertical(id="workspace-layout-root"),
            id="workspace-layout-scroll",
        )
        with Horizontal(id="workspace-actions"):
            yield Button("Previous", id="workspace-prev", variant="default")
            yield Static("", id="workspace-actions-spacer")
            yield Button("Next", id="workspace-next", variant="primary")
        yield ScrollableContainer(Static("", id="workspace-json"), id="workspace-scroll")
        yield Tree("workspace", id="workspace-tree")
        yield self._command_center

    def on_mount(self) -> None:
        self._hide_all_content_regions()
        self._set_visible("#workspace-actions", False)

    def reset_view(self) -> None:
        self._previous_command = ""
        self._next_command = ""
        self._action_commands = {}
        self._action_counter = 0
        self.query_one("#workspace-title", Static).update("WORKSPACE")
        self.query_one("#workspace-page", Markdown).update("")
        self.query_one("#workspace-json", Static).update("")
        self._clear_layout_root()

        self._hide_all_content_regions()
        self._set_visible("#workspace-actions", False)
        self._set_visible("#workspace-prev", False)
        self._set_visible("#workspace-next", False)

        tree = self.query_one("#workspace-tree", Tree)
        tree.clear()
        tree.root.label = "workspace"

    def set_command_center_visible(self, visible: bool) -> None:
        self.query_one("#command-center", CommandCenterWidget).display = bool(visible)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id in self._action_commands:
            command = self._action_commands[event.button.id]
            if command:
                self.post_message(self.SectionActionRequested(command))
            return
        if event.button.id == "workspace-prev":
            self._post_navigation(self._previous_command, self.PreviousRequested)
            return
        if event.button.id == "workspace-next":
            self._post_navigation(self._next_command, self.NextRequested)

    def show_markdown_page(
        self,
        title: str,
        markdown: str,
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        self._set_navigation(previous_command=previous_command, next_command=next_command)
        self.query_one("#workspace-title", Static).update(str(title or "WORKSPACE"))
        self.query_one("#workspace-page", Markdown).update(str(markdown or ""))
        self._show_markdown_region()

    def show_layout_page(
        self,
        title: str,
        layout: dict[str, object],
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        self._set_navigation(previous_command=previous_command, next_command=next_command)
        self.query_one("#workspace-title", Static).update(str(title or "WORKSPACE"))
        self._clear_layout_root()
        root = self.query_one("#workspace-layout-root", Vertical)
        root.mount(self._build_layout_node(layout))
        self._show_layout_region()

    def show_json_document(
        self,
        title: str,
        payload: dict[str, object],
        tree_root: str = "attributes",
    ) -> None:
        self._set_navigation(previous_command="", next_command="")
        self.query_one("#workspace-title", Static).update(title)
        text = json.dumps(payload, indent=2, sort_keys=True)
        syntax = Syntax(text, "json", line_numbers=True, word_wrap=False)
        self.query_one("#workspace-json", Static).update(syntax)
        self._show_json_region()

        tree = self.query_one("#workspace-tree", Tree)
        tree.clear()
        tree.root.label = tree_root
        self._populate_tree(tree.root, payload)
        tree.root.expand()

    def _build_layout_node(self, node: object) -> Widget:  # noqa: C901, PLR0911, PLR0912, PLR0915
        if not isinstance(node, dict):
            return Static("Invalid layout node.")
        node_type = str(node.get("type", "markdown")).strip().lower()

        if node_type in {"container", "row", "column"}:
            direction = str(node.get("direction", "vertical")).strip().lower()
            children = node.get("children")
            child_nodes = children if isinstance(children, list) else []
            built_children = [self._build_layout_node(child) for child in child_nodes]
            container: Widget
            if direction in {"horizontal", "row"}:
                container = Horizontal(*built_children)
            else:
                container = Vertical(*built_children)
            self._apply_node_metadata(container, node)
            return container

        if node_type == "scroll":
            child = self._build_layout_node(node.get("child", {"type": "text", "value": ""}))
            widget = ScrollableContainer(child)
            self._apply_node_metadata(widget, node)
            return widget

        if node_type == "markdown":
            widget = Markdown(str(node.get("value", "")))
            self._apply_node_metadata(widget, node)
            return widget

        if node_type == "code":
            language = str(node.get("language", "text")).strip() or "text"
            code = str(node.get("value", ""))
            widget = Markdown(f"```{language}\n{code}\n```")
            self._apply_node_metadata(widget, node)
            return widget

        if node_type == "text":
            widget = Static(str(node.get("value", "")))
            self._apply_node_metadata(widget, node)
            return widget

        if node_type == "preview":
            widget = self._preview_renderer.build(node.get("field"))
            self._apply_node_metadata(widget, node)
            return widget

        if node_type == "button":
            label = str(node.get("label", "Run"))
            command = str(node.get("command", "")).strip()
            variant = str(node.get("variant", "default")).strip() or "default"
            button_id = self._new_action_id()
            widget = Button(label, id=button_id, variant=variant)
            self._apply_node_metadata(widget, node)
            if command:
                self._action_commands[widget.id or button_id] = command
            return widget

        if node_type == "collapsible":
            title = str(node.get("title", "Section"))
            collapsed = bool(node.get("collapsed", True))
            child = node.get("child")
            children = node.get("children")
            if child is not None:
                body = self._build_layout_node(child)
            elif isinstance(children, list):
                body = Vertical(*[self._build_layout_node(item) for item in children])
            else:
                body = Static("")
            widget = Collapsible(body, title=title, collapsed=collapsed)
            self._apply_node_metadata(widget, node)
            return widget

        unknown = Static(f"Unsupported layout node type: {node_type}")
        self._apply_node_metadata(unknown, node)
        return unknown

    def _apply_node_metadata(self, widget: Widget, node: dict[str, object]) -> None:
        classes = str(node.get("classes", "")).strip()
        if classes:
            widget.add_class(*classes.split())

    def _new_action_id(self) -> str:
        self._action_counter += 1
        return f"workspace-layout-action-{self._action_counter}"

    def _clear_layout_root(self) -> None:
        root = self.query_one("#workspace-layout-root", Vertical)
        for child in list(root.children):
            child.remove()
        self._action_commands = {}
        self._action_counter = 0

    def _set_navigation(self, previous_command: str, next_command: str) -> None:
        self._previous_command = str(previous_command or "").strip()
        self._next_command = str(next_command or "").strip()
        has_navigation = bool(self._previous_command or self._next_command)
        self._set_visible("#workspace-actions", has_navigation)
        self._set_visible("#workspace-prev", bool(self._previous_command))
        self._set_visible("#workspace-next", bool(self._next_command))

    def _post_navigation(self, command: str, message_type) -> None:  # noqa: ANN001
        normalized = str(command or "").strip()
        if normalized:
            self.post_message(message_type(normalized))

    def _set_visible(self, selector: str, visible: bool) -> None:
        self.query_one(selector).display = bool(visible)

    def _hide_all_content_regions(self) -> None:
        self._set_visible("#workspace-page-scroll", False)
        self._set_visible("#workspace-layout-scroll", False)
        self._set_visible("#workspace-scroll", False)
        self._set_visible("#workspace-tree", False)

    def _show_markdown_region(self) -> None:
        self._hide_all_content_regions()
        self._set_visible("#workspace-page-scroll", True)

    def _show_layout_region(self) -> None:
        self._hide_all_content_regions()
        self._set_visible("#workspace-layout-scroll", True)

    def _show_json_region(self) -> None:
        self._hide_all_content_regions()
        self._set_visible("#workspace-scroll", True)
        self._set_visible("#workspace-tree", True)

    def _populate_tree(self, node, value: object, name: str | None = None) -> None:  # noqa: ANN001
        label_prefix = f"{name}: " if name else ""
        if isinstance(value, dict):
            branch = node.add(f"{label_prefix}{{object}}")
            for key in sorted(value):
                self._populate_tree(branch, value[key], name=str(key))
            return
        if isinstance(value, list):
            branch = node.add(f"{label_prefix}[list:{len(value)}]")
            for index, item in enumerate(value):
                self._populate_tree(branch, item, name=str(index))
            return
        node.add_leaf(f"{label_prefix}{value!r}")
