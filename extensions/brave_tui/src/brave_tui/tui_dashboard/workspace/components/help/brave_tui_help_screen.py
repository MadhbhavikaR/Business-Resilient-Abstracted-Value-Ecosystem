"""Searchable markdown help popup for command center."""

from __future__ import annotations

from pathlib import Path
import webbrowser

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Key
from textual.widgets import Input, Markdown, Static
from brave_tui_sdk.bsml_screen_contract import BsmlScreenContract
from brave_tui_sdk.breadcrumb_state import BreadcrumbState
from brave_tui_sdk.screen_components.breadcrump.breadcrump_model import BreadcrumbSegmentSelected
from brave_tui_sdk.screen_components.breadcrump.breadcrump_screen import Breadcrumb
from brave_tui_sdk.workspace_activity_panel import WorkspaceActivityPanel

_SCREEN_CONTRACT = BsmlScreenContract.from_screen_file(
    __file__,
    fallback_bsml_files=(Path(__file__).resolve().parents[1] / "brave_tui_activity_screens.bsml",),
)
_SCREEN_CONFIG_ID = "help-screen-content"


def required_screen_text(element_id: str) -> str:
    return _SCREEN_CONTRACT.screen_text_required(element_id)


def required_screen_format(element_id: str, **values: str | int) -> str:
    return _SCREEN_CONTRACT.screen_format_required(element_id, **values)


def screen_attr(attr_name: str, default: str = "") -> str:
    return _SCREEN_CONTRACT.screen_attr(_SCREEN_CONFIG_ID, attr_name, default)


screen_format = required_screen_format


class CommandHelpScreen(WorkspaceActivityPanel):
    """Displays searchable markdown documentation."""

    DEFAULT_CSS = _SCREEN_CONTRACT.required_css_text()

    def __init__(
        self,
        title: str,
        body_markdown: str,
        base_dir: Path | None = None,
        *,
        config_overrides: dict[str, str] | None = None,
    ) -> None:
        super().__init__(id="help-popup")
        self._root_title = title.strip() or required_screen_text("help-root-title")
        self._title = self._root_title
        self._body_markdown = body_markdown.strip()
        self._filtered_markdown = ""
        self._base_dir = base_dir
        self._config_overrides = dict(config_overrides or {})
        self._dismiss_key = self._key_setting("data-key-dismiss", "escape")
        self._back_keys = self._csv_setting(
            "data-back-keys",
            "backspace,ctrl+h,b,alt+left,ctrl+left",
        )
        self._nav_state = BreadcrumbState(
            required_screen_text("help-breadcrumb-root"),
            self._root_title,
            payload=(self._title, self._body_markdown),
        )

    @property
    def body_text(self) -> str:
        return self._filtered_markdown

    def compose(self) -> ComposeResult:
        with Vertical(id="help-popup-viewport"):
            with Vertical(id="help-popup-panel"):
                yield Breadcrumb(state=self._nav_state, widget_id="help-popup-breadcrumb")
                yield Static(self._title, id="help-popup-title")
                yield Static(
                    required_screen_text("help-hint"),
                    id="help-popup-hint",
                )
                yield Input(
                    placeholder=required_screen_text("help-search-placeholder"),
                    id="help-popup-search",
                )
                yield Markdown("", id="help-popup-body")

    def on_mount(self) -> None:
        self.query_one("#help-popup-search", Input).focus()
        self._render_body("")
        self._refresh_breadcrumb()

    def on_key(self, event: Key) -> None:
        key = event.key.lower()
        if key == self._dismiss_key:
            self.close_panel()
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
                content = required_screen_format(
                    "help-no-matches",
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

    def _key_setting(self, attr_name: str, default: str) -> str:
        value = self._config_value(attr_name, default).strip().lower()
        if not value:
            raise ValueError(f"Empty required key setting: {attr_name}")
        return value

    def _csv_setting(self, attr_name: str, default: str) -> set[str]:
        config_value = self._config_value(attr_name, default)
        values = [item.strip().lower() for item in config_value.split(",")]
        return {value for value in values if value}

    def _config_value(self, attr_name: str, default: str) -> str:
        override = self._config_overrides.get(attr_name, "").strip()
        if override:
            return override
        value = screen_attr(attr_name, default).strip()
        return value if value else default
