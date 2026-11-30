"""Workspace widget container for extension-owned surface content."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable

from rich.syntax import Syntax
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.widget import Widget
from textual.widgets import Button, Collapsible, Markdown, Rule, Static, Tree
from textual.widgets.tree import TreeNode

from brave_tui_sdk.app.bsml_widget import BsmlWidget
from brave_tui_sdk.parser.markup_error import MarkupError
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_defaults_service import WorkspaceDefaultsService
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_scroll_container import WorkspaceScrollContainer
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block import (
    BottomPanelBlock,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_live_terminal_session import (
    LiveTerminalSession,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_workspace_bottom_panel import (
    WorkspaceBottomPanel,
)
from brave_tui.tui_dashboard.workspace.components.command_center.brave_tui_command_center_screen import (
    CommandCenterWidget,
)
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_preview_service import WorkspacePreviewRenderer
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_markdown_actions_service import (
    COMMAND_LINK_PREFIX,
    FORM_LINK_PREFIX,
    WorkspaceMarkdownActionsService,
)

_CONTENT_REGION_SELECTORS: tuple[str, ...] = (
    "#workspace-page-scroll",
    "#workspace-layout-scroll",
    "#workspace-scroll",
    "#workspace-tree",
)


def _form_value_args(value: object) -> list[str]:
    """Return one command argument for a form value, so field positions stay aligned."""
    if isinstance(value, bool):
        return ["true" if value else "false"]
    if isinstance(value, list):
        return [",".join(str(item) for item in value)]
    return ["" if value is None else str(value)]


class WorkspaceWidget(Vertical):
    """Primary visual canvas reserved for extension-managed surfaces."""

    _page_loaded: bool = False
    _title_text: str = ""
    _title_before_activity: str | None = None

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
        self._markdown_actions = WorkspaceMarkdownActionsService()
        self._defaults = WorkspaceDefaultsService()
        self._bottom_panel = WorkspaceBottomPanel()
        self._suspended_region: tuple[str, ...] | None = None
        self._activity_lock = asyncio.Lock()
        self._layout_builders: dict[str, Callable[[dict[str, object]], Widget]] = {
            "container": self._layout_container,
            "row": self._layout_container,
            "column": self._layout_container,
            "scroll": self._layout_scroll,
            "markdown": self._layout_markdown,
            "code": self._layout_code,
            "text": self._layout_text,
            "preview": self._layout_preview,
            "bsml": self._layout_bsml,
            "button": self._layout_button,
            "collapsible": self._layout_collapsible,
        }

    def compose(self) -> ComposeResult:
        yield Static(
            self._defaults.title_default(),
            id="workspace-title",
        )
        yield WorkspaceScrollContainer(
            Markdown("", id="workspace-page", open_links=False),
            id="workspace-page-scroll",
        )
        yield WorkspaceScrollContainer(
            Vertical(id="workspace-layout-root"),
            id="workspace-layout-scroll",
        )
        with Horizontal(id="workspace-actions"):
            yield Button(
                self._defaults.nav_previous_label(),
                id="workspace-prev",
                variant="default",
            )
            yield Static("", id="workspace-actions-spacer")
            yield Button(self._defaults.nav_next_label(), id="workspace-next", variant="primary")
        yield WorkspaceScrollContainer(Static("", id="workspace-json"), id="workspace-scroll")
        yield Tree(self._defaults.tree_root_default(), id="workspace-tree")
        yield Vertical(id="workspace-activity")
        yield self._bottom_panel
        yield Rule(id="workspace-command-rule")
        yield self._command_center

    def show_bottom_panel(self, title: str, text: str) -> None:
        self._bottom_panel.append_text(title, text)

    def append_bottom_panel(self, block: BottomPanelBlock) -> None:
        self._bottom_panel.append_block(block)

    def replace_last_bottom_panel(self, block: BottomPanelBlock) -> None:
        self._bottom_panel.replace_last_block(block)

    def snapshot_bottom_panel(self) -> list[dict[str, object]]:
        return self._bottom_panel.snapshot_blocks()

    def load_bottom_panel(self, blocks: list[dict[str, object]]) -> None:
        self._bottom_panel.load_blocks(blocks)

    def start_live_terminal(self, session: LiveTerminalSession, on_exit: Callable[[], None]) -> None:
        self._bottom_panel.start_live(session, on_exit)

    def live_terminal_active(self) -> bool:
        return self._bottom_panel.live_active

    def toggle_bottom_panel_expanded(self) -> None:
        self._bottom_panel.toggle_expanded()

    def newest_bottom_panel_text(self) -> str | None:
        return self._bottom_panel.newest_block_text()

    def hide_bottom_panel(self) -> None:
        self._bottom_panel.hide_panel()

    def show_activity(self, panel: Widget, title: str | None = None) -> None:
        self._restore_title()
        if title is not None:
            self._title_before_activity = self._title_text
            self._set_title(title)
        if not self.activity_open:
            self._suspended_region = self._visible_content_regions()
        self._hide_content_regions()
        self._set_visible("#workspace-activity", True)
        self._sync_navigation_visibility()
        self.run_worker(self._swap_activity(panel), exit_on_error=False)

    def hide_activity(self) -> None:
        self._restore_title()
        self._set_visible("#workspace-activity", False)
        for selector in self._suspended_region or ():
            self._set_visible(selector, True)
        self._suspended_region = None
        self._sync_navigation_visibility()
        self.run_worker(self._swap_activity(None), exit_on_error=False)

    def _set_title(self, text: object) -> None:
        self._title_text = str(text)
        self.query_one("#workspace-title", Static).update(self._title_text)

    def _set_page_title(self, text: object) -> None:
        # A page replaces the title, so a closing activity must not restore an older one.
        self._title_before_activity = None
        self._set_title(text)

    def _restore_title(self) -> None:
        if self._title_before_activity is None:
            return
        self._set_title(self._title_before_activity)
        self._title_before_activity = None

    async def _swap_activity(self, panel: Widget | None) -> None:
        """Replace the activity content in order; the lock keeps reopen sequences FIFO."""
        async with self._activity_lock:
            host = self.query_one("#workspace-activity", Vertical)
            await host.remove_children()
            if panel is not None:
                await host.mount(panel)
                host.app.call_after_refresh(self._focus_activity, panel)

    @staticmethod
    def _focus_activity(panel: Widget) -> None:
        """Focus inside the panel when its own on_mount did not; keys must reach it."""
        focused = panel.screen.focused
        if focused is not None and panel in focused.ancestors_with_self:
            return
        target = next(
            (child for child in panel.query("*") if child.can_focus and child.focusable),
            panel if panel.can_focus else None,
        )
        if target is not None:
            target.focus()

    @property
    def activity_open(self) -> bool:
        return bool(self.query_one("#workspace-activity", Vertical).display)

    @property
    def page_loaded(self) -> bool:
        return self._page_loaded

    def set_bottom_panel_suspended(self, reason: str, suspended: bool) -> None:
        self._bottom_panel.set_suspended(reason, suspended)

    def on_mount(self) -> None:
        self._title_text = self._defaults.title_default()
        self._hide_all_content_regions()
        self._set_visible("#workspace-actions", False)

    def reset_view(self) -> None:
        self._page_loaded = False
        self._previous_command = ""
        self._next_command = ""
        self._action_commands = {}
        self._action_counter = 0
        self._set_title(self._defaults.title_default())
        self._title_before_activity = None
        self.query_one("#workspace-page", Markdown).update("")
        self.query_one("#workspace-json", Static).update("")
        self._clear_layout_root()

        self._hide_all_content_regions()
        self._set_visible("#workspace-actions", False)
        self._set_visible("#workspace-prev", False)
        self._set_visible("#workspace-next", False)

        tree = self.query_one("#workspace-tree", Tree)
        tree.clear()
        tree.root.label = self._defaults.tree_root_default()

    def set_command_center_visible(self, visible: bool) -> None:
        self.query_one("#command-center", CommandCenterWidget).display = bool(visible)
        self.query_one("#workspace-command-rule", Rule).display = bool(visible)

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
        markdown_text = self._markdown_actions.prepare(str(markdown or ""))
        self._page_loaded = True
        self._set_navigation(previous_command=previous_command, next_command=next_command)
        self._set_page_title(str(title or self._defaults.title_default()))
        self.query_one("#workspace-page", Markdown).update(markdown_text)
        self._show_markdown_region()

    def on_markdown_link_clicked(self, event: Markdown.LinkClicked) -> None:
        href = event.href.strip()
        if href.startswith(FORM_LINK_PREFIX):
            event.stop()
            self._open_markdown_form(self._markdown_actions.form(href))
            return
        if href.startswith(COMMAND_LINK_PREFIX):
            event.stop()
            self.app.execute_command(self._markdown_actions.command_line(href), clear_after=False)

    def _open_markdown_form(self, schema: dict[str, object]) -> None:
        self.app.open_input_form_popup(
            schema=schema,
            on_done=lambda values: self._submit_markdown_form(schema, values),
        )

    def _submit_markdown_form(self, schema: dict[str, object], values: object) -> None:
        if not isinstance(values, dict):
            return
        args: list[str] = []
        for field in schema["fields"]:
            value = values.get(str(field.get("name") or "").strip())
            args.extend(_form_value_args(value))
        self.app.run_command_with_args(str(schema["command"]).strip(), args)

    def show_layout_page(
        self,
        title: str,
        layout: dict[str, object],
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        self._page_loaded = True
        self._set_navigation(previous_command=previous_command, next_command=next_command)
        self._set_page_title(str(title or self._defaults.title_default()))
        self._clear_layout_root()
        root = self.query_one("#workspace-layout-root", Vertical)
        root.mount(self._build_layout_node(layout))
        self._show_layout_region()

    def show_json_document(
        self,
        title: str,
        payload: dict[str, object],
        tree_root: str = "",
    ) -> None:
        self._page_loaded = True
        self._set_navigation(previous_command="", next_command="")
        self._set_page_title(title)
        text = json.dumps(payload, indent=2, sort_keys=True)
        syntax = Syntax(text, "json", line_numbers=True, word_wrap=False)
        self.query_one("#workspace-json", Static).update(syntax)
        self._show_json_region()

        tree = self.query_one("#workspace-tree", Tree)
        tree.clear()
        tree.root.label = tree_root or self._defaults.tree_json_root_default()
        self._populate_tree(tree.root, payload)
        tree.root.expand()

    def _build_layout_node(self, node: object) -> Widget:
        if not isinstance(node, dict):
            return Static(self._defaults.layout_node_invalid())
        node_type = str(node.get("type", "markdown")).strip().lower()
        builder = self._layout_builders.get(node_type)
        widget: Widget
        if builder is None:
            widget = Static(self._defaults.layout_node_unsupported(node_type=node_type))
        else:
            widget = builder(node)
        self._apply_node_metadata(widget, node)
        return widget

    def _layout_container(self, node: dict[str, object]) -> Widget:
        direction = str(node.get("direction", "vertical")).strip().lower()
        children = node.get("children")
        child_nodes = children if isinstance(children, list) else []
        built_children = [self._build_layout_node(child) for child in child_nodes]
        if direction in {"horizontal", "row"}:
            return Horizontal(*built_children)
        return Vertical(*built_children)

    def _layout_scroll(self, node: dict[str, object]) -> Widget:
        child = self._build_layout_node(node.get("child", {"type": "text", "value": ""}))
        return WorkspaceScrollContainer(child)

    def _layout_markdown(self, node: dict[str, object]) -> Widget:
        return Markdown(str(node.get("value", "")))

    def _layout_code(self, node: dict[str, object]) -> Widget:
        language = str(node.get("language", "text")).strip() or "text"
        code = str(node.get("value", ""))
        return Markdown(f"```{language}\n{code}\n```")

    def _layout_text(self, node: dict[str, object]) -> Widget:
        return Static(str(node.get("value", "")))

    def _layout_preview(self, node: dict[str, object]) -> Widget:
        return self._preview_renderer.build(node.get("field"))

    def _layout_bsml(self, node: dict[str, object]) -> Widget:
        handlers = node.get("event_handlers")
        return self._build_bsml_node(
            str(node.get("value", "")),
            handlers if isinstance(handlers, dict) else None,
        )

    def _layout_button(self, node: dict[str, object]) -> Widget:
        label = str(node.get("label", self._defaults.layout_button_default()))
        command = str(node.get("command", "")).strip()
        variant = str(node.get("variant", "default")).strip() or "default"
        button_id = self._new_action_id()
        widget = Button(label, id=button_id, variant=variant)
        if command:
            self._action_commands[widget.id or button_id] = command
        return widget

    def _layout_collapsible(self, node: dict[str, object]) -> Widget:
        title = str(node.get("title", self._defaults.layout_collapsible_default()))
        collapsed = bool(node.get("collapsed", True))
        child = node.get("child")
        children = node.get("children")
        if child is not None:
            body: Widget = self._build_layout_node(child)
        elif isinstance(children, list):
            body = Vertical(*[self._build_layout_node(item) for item in children])
        else:
            body = Static("")
        return Collapsible(body, title=title, collapsed=collapsed)

    def _build_bsml_node(
        self,
        markup: str,
        event_handlers: dict[str, object] | None = None,
    ) -> Widget:
        try:
            widget = BsmlWidget(markup)
        except MarkupError as exc:
            return Static(self._defaults.layout_bsml_invalid(error=str(exc)))
        widget.styles.height = "auto"
        if event_handlers:
            widget.event_handlers.update(event_handlers)
        return widget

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
        self._set_visible("#workspace-prev", bool(self._previous_command))
        self._set_visible("#workspace-next", bool(self._next_command))
        self._sync_navigation_visibility()

    def _sync_navigation_visibility(self) -> None:
        # The activity panel covers the page, so Prev/Next stay hidden while it is open.
        has_navigation = bool(self._previous_command or self._next_command)
        self._set_visible("#workspace-actions", has_navigation and not self.activity_open)

    def _post_navigation(self, command: str, message_type: type[Message]) -> None:
        normalized = str(command or "").strip()
        if normalized:
            self.post_message(message_type(normalized))

    def _set_visible(self, selector: str, visible: bool) -> None:
        self.query_one(selector).display = bool(visible)

    def _hide_content_regions(self) -> None:
        for selector in _CONTENT_REGION_SELECTORS:
            self._set_visible(selector, False)

    def _hide_all_content_regions(self) -> None:
        self._hide_content_regions()
        self._set_visible("#workspace-activity", False)
        self._suspended_region = None

    def _visible_content_regions(self) -> tuple[str, ...]:
        return tuple(selector for selector in _CONTENT_REGION_SELECTORS if self.query_one(selector).display)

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

    def _populate_tree(self, node: TreeNode[object], value: object, name: str | None = None) -> None:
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
