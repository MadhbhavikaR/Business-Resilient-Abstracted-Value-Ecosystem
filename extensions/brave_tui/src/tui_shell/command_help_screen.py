"""Searchable markdown help popup for command center."""

from __future__ import annotations

from pathlib import Path
import webbrowser

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Key
from textual.screen import ModalScreen
from textual.widgets import Input, Markdown, Static
from brave_tui_sdk.breadcrumb_state import BreadcrumbState
from tui_breadcrumbs.breadcrumb import Breadcrumb
from tui_breadcrumbs.breadcrumb_segment_selected import BreadcrumbSegmentSelected
from tui_shell.activity_screens_contract import screen_format, screen_text
from tui_shell.screen_asset_loader import load_screen_css


class CommandHelpScreen(ModalScreen[None]):
    """Displays searchable markdown documentation."""

    DEFAULT_CSS = load_screen_css("help_screen.tcss")

    def __init__(
        self,
        title: str,
        body_markdown: str,
        base_dir: Path | None = None,
    ) -> None:
        super().__init__(id="help-popup")
        self._root_title = title.strip() or screen_text("help-root-title", "Help")
        self._title = self._root_title
        self._body_markdown = body_markdown.strip()
        self._filtered_markdown = ""
        self._base_dir = base_dir
        self._dismiss_key = self._key_setting("help-key-dismiss", "escape")
        self._back_keys = self._csv_setting("help-back-keys", "backspace,b,alt+left,ctrl+left")
        self._nav_state = BreadcrumbState(
            screen_text("help-breadcrumb-root", "Help"),
            self._root_title,
            payload=(self._title, self._body_markdown),
        )

    @property
    def body_text(self) -> str:
        return self._filtered_markdown

    def compose(self) -> ComposeResult:
        with Vertical(id="help-popup-viewport"):
            with Vertical(id="help-popup-panel"):
                yield Breadcrumb(state=self._nav_state, id="help-popup-breadcrumb")
                yield Static(self._title, id="help-popup-title")
                yield Static(
                    screen_text("help-hint", "Back: Alt+Left or Backspace | Close: Esc"),
                    id="help-popup-hint",
                )
                yield Input(
                    placeholder=screen_text("help-search-placeholder", "Search here ..."),
                    id="help-popup-search",
                )
                yield Markdown("", id="help-popup-body")

    def on_mount(self) -> None:
        self._fit_workspace_bounds()
        self.call_after_refresh(self._fit_workspace_bounds)
        self.query_one("#help-popup-search", Input).focus()
        self._render_body("")
        self._refresh_breadcrumb()

    def on_key(self, event: Key) -> None:
        key = event.key.lower()
        if key == self._dismiss_key:
            self.dismiss(None)
            event.stop()
            return
        if key in self._back_keys and self._can_navigate_back():
            self._navigate_back()
            event.stop()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "help-popup-search":
            self._render_body(event.value)

    def on_markdown_link_clicked(self, event: Markdown.LinkClicked) -> None:
        href = event.href.strip()
        if not href:
            return

        if href.startswith(("http://", "https://")):
            webbrowser.open(href)
            return

        if self._base_dir is None:
            return

        target = (self._base_dir / href).resolve()
        if not target.is_file() or target.suffix.lower() != ".md":
            return

        self._body_markdown = target.read_text(encoding="utf-8").strip()
        self._title = self._extract_title(self._body_markdown) or target.name

        self._nav_state.push(
            self._title,
            payload=(self._title, self._body_markdown),
        )

        self.query_one("#help-popup-title", Static).update(self._title)
        self.query_one("#help-popup-search", Input).value = ""
        self._render_body("")
        self._refresh_breadcrumb()

    def on_breadcrumb_segment_selected(self, event: BreadcrumbSegmentSelected) -> None:
        if event.breadcrumb_id != "help-popup-breadcrumb":
            return

        target_index = event.index
        if target_index == 0 and len(self._nav_state.segments) > 1:
            target_index = 1

        payload = event.payload
        if payload is None:
            payload = self._nav_state.jump_to(target_index)
        else:
            self._nav_state.jump_to(target_index)
        self._apply_payload(payload)
        self._refresh_breadcrumb()

    def _can_navigate_back(self) -> bool:
        return self._nav_state.can_go_back

    def _navigate_back(self) -> None:
        payload = self._nav_state.back()
        self._apply_payload(payload)
        self._refresh_breadcrumb()

    def _apply_payload(self, payload: object | None) -> None:
        if not isinstance(payload, tuple) or len(payload) != 2:
            return

        title = str(payload[0]).strip()
        markdown = str(payload[1]).strip()
        self._title = title or self._root_title
        self._body_markdown = markdown
        self.query_one("#help-popup-title", Static).update(self._title)
        self.query_one("#help-popup-search", Input).value = ""
        self._render_body("")

    def _render_body(self, query: str) -> None:
        content = self._body_markdown
        term = (query or "").strip().lower()
        if term:
            lines = [line for line in self._body_markdown.splitlines() if term in line.lower()]
            if lines:
                content = "\n".join(lines)
            else:
                content = screen_format(
                    "help-no-matches",
                    "No matches for '{query}'.",
                    query=query.strip(),
                )
        self._filtered_markdown = content
        self.query_one("#help-popup-body", Markdown).update(content)

    def _extract_title(self, markdown_text: str) -> str:
        for line in markdown_text.splitlines():
            text = line.strip()
            if text.startswith("# "):
                return text[2:].strip()
        return ""

    def _refresh_breadcrumb(self) -> None:
        self.query_one("#help-popup-breadcrumb", Breadcrumb).sync_from_state()

    def _fit_workspace_bounds(self) -> None:
        fit_modal_bounds = getattr(self.app, "_fit_workspace_modal_bounds", None)
        if callable(fit_modal_bounds):
            fit_modal_bounds(self)

    @staticmethod
    def _key_setting(element_id: str, default: str) -> str:
        return screen_text(element_id, default).strip().lower() or default

    @staticmethod
    def _csv_setting(element_id: str, default: str) -> set[str]:
        values = [item.strip().lower() for item in screen_text(element_id, default).split(",")]
        return {value for value in values if value}
