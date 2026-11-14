"""Workspace command entry lane for slash-command interaction."""

from __future__ import annotations

from pathlib import Path
from collections.abc import Callable
import re

from textual.app import ComposeResult
from textual.events import Click
from textual.widgets import Input, Static

from brave_tui_sdk.bsml_screen_contract import BsmlScreenContract
from brave_tui_sdk.screen_components.text_box.text_box_model import TextBoxComponentModel
from brave_tui_sdk.screen_components.text_box.text_box_service import TextBoxComponentService
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.components.command_center.brave_tui_file_mentions import find_mentions

ArgumentSuggestionProvider = Callable[[str, str], list[tuple[str, str]]]
_AT_MENTION_PATTERN = re.compile(r"(?:^|(?<=\s))@(\S*)$")
_SCREEN_CONTRACT = BsmlScreenContract.from_screen_file(__file__)
_SCREEN_CONFIG_ID = "command-center-screen-content"


def required_screen_text(element_id: str) -> str:
    return _SCREEN_CONTRACT.screen_text_required(element_id)


def screen_attr(attr_name: str, default: str = "") -> str:
    return _SCREEN_CONTRACT.screen_attr(_SCREEN_CONFIG_ID, attr_name, default)


class CommandCenterWidget(Static):
    """Owns command input and autocomplete display."""

    DEFAULT_CSS = _SCREEN_CONTRACT.required_css_text()

    def __init__(
        self,
        registry: CommandRegistry,
        suggestion_rows: int | None = None,
        *,
        config_overrides: dict[str, str] | None = None,
    ) -> None:
        super().__init__(id="command-center")
        self._registry = registry
        self._config_overrides = dict(config_overrides or {})
        self._title = required_screen_text("command-center-title-text")
        self._text_box_service = TextBoxComponentService()
        input_placeholder = self._config_value("data-input-placeholder", "/status or ?")
        self._command_input_model = TextBoxComponentModel(
            input_id="command-input",
            name="command-input",
            placeholder=input_placeholder,
        )
        self._locked_mode = False
        self._read_only = False
        self._restore_focus = False
        configured_rows = self._int_config_value("data-suggestion-rows", "5")
        rows = configured_rows if suggestion_rows is None else int(suggestion_rows)
        self._suggestion_rows = max(1, rows)
        self._suggestion_text = ""
        self._all_suggestions: list[tuple[str, str]] = []
        self._selected_index = 0
        self._view_start = 0
        self._clickable_rows = 0
        self._suspend_input_events = False
        self._suggestions_visible = False
        # Title (1 row) plus input (3 rows). Suggestion rows are added on top.
        self._collapsed_height = 4
        self._argument_providers: list[ArgumentSuggestionProvider] = [
            self._runtime_argument_suggestions,
        ]

    def _config_value(self, attr_name: str, default: str) -> str:
        override = self._config_overrides.get(attr_name, "").strip()
        if override:
            return override
        value = screen_attr(attr_name, default).strip()
        return value if value else default

    def _int_config_value(self, attr_name: str, default: str) -> int:
        value = self._config_value(attr_name, default)
        try:
            return int(value)
        except ValueError as exc:
            raise ValueError(f"Invalid integer config value for {attr_name}: {value}") from exc

    def compose(self) -> ComposeResult:
        yield Static(self._title, id="command-center-title")
        yield self._text_box_service.build_input(self._command_input_model)
        yield Static("", id="command-suggestions")

    def on_mount(self) -> None:
        self.hide_suggestions()
        self._sync_height()

    def set_locked_mode(self, locked_mode: bool) -> None:
        self._locked_mode = bool(locked_mode)
        self.update_completions(self.command_value)

    @property
    def is_read_only(self) -> bool:
        return self._read_only

    def set_read_only(self, read_only: bool) -> None:
        """Hide the command center while a blocking command runs, and show it again after."""
        was_read_only = self._read_only
        self._read_only = bool(read_only)
        field = self.query_one("#command-input", Input)
        field.disabled = self._read_only
        if self._read_only:
            if not was_read_only:
                self._restore_focus = field.has_focus
            self.hide_suggestions()
            self.display = False
            return
        self.display = True
        self._sync_height()
        if self._restore_focus:
            self._restore_focus = False
            field.focus()

    @property
    def command_value(self) -> str:
        field = self.query_one("#command-input", Input)
        return field.value

    @property
    def suggestion_rows(self) -> int:
        return self._suggestion_rows

    @property
    def suggestion_text(self) -> str:
        return self._suggestion_text

    @property
    def selected_command(self) -> str | None:
        if not self._all_suggestions:
            return None
        return self._all_suggestions[self._selected_index][0]

    @property
    def suggestions_visible(self) -> bool:
        return self._suggestions_visible

    def clear_command(self) -> None:
        field = self.query_one("#command-input", Input)
        field.value = ""
        self.hide_suggestions()
        self.update_completions("")

    def set_command(self, text: str) -> None:
        field = self.query_one("#command-input", Input)
        self._suspend_input_events = True
        try:
            field.value = text
            field.cursor_position = len(field.value)
        finally:
            self._suspend_input_events = False
        self.update_completions(text)

    def hide_suggestions(self) -> None:
        self._suggestions_visible = False
        self._suggestion_text = ""
        self._clickable_rows = 0
        self._set_suggestions_display(False)
        self.query_one("#command-suggestions", Static).update("")
        self._sync_height()

    def move_selection(self, delta: int) -> str | None:
        if not self._suggestions_visible:
            self.reveal_suggestions()
        if not self._all_suggestions:
            return None
        last = len(self._all_suggestions) - 1
        self._selected_index = (self._selected_index + delta) % (last + 1)
        self._render_suggestion_text()
        return self.selected_command

    def commit_selected_to_input(
        self,
        trailing_space: bool = True,
        hide_after_commit: bool = False,
    ) -> str | None:
        selected = self.selected_command
        if selected is None:
            return None

        field = self.query_one("#command-input", Input)
        _current_command, suffix = self._split_command_and_suffix(field.value)

        if " " in selected:
            value = selected
            wants_trailing = trailing_space and not value.endswith("/")
            if wants_trailing and not value.endswith(" "):
                value = f"{value} "
        else:
            value = selected + suffix
            if not suffix and trailing_space:
                value = f"{selected} "

        if field.value != value:
            self._suspend_input_events = True
            try:
                field.value = value
            finally:
                self._suspend_input_events = False

        field.cursor_position = len(field.value)
        if hide_after_commit:
            self.hide_suggestions()
        return selected

    def reveal_suggestions(self) -> None:
        self._suggestions_visible = True
        self.update_completions(self.command_value)

    def arm_enter_submission(self) -> bool:
        field = self.query_one("#command-input", Input)
        command_token, _suffix = self._split_command_and_suffix(field.value)
        selected = self.selected_command

        if self._suggestions_visible and selected is not None and command_token != selected:
            self.commit_selected_to_input(trailing_space=True, hide_after_commit=True)
            return True

        return False

    def update_completions(self, query: str) -> None:
        selected_before = self.selected_command
        text = ""
        normalized = (query or "").strip()
        include_all = self._suggestions_visible and not normalized

        self._all_suggestions = []
        self._selected_index = 0
        self._view_start = 0
        self._clickable_rows = 0

        if normalized:
            self._all_suggestions = self._suggestions_for_query(query)
        elif include_all:
            self._all_suggestions = self._registry.suggest(
                query="/",
                locked_mode=self._locked_mode,
                limit=0,
            )

        if selected_before and self._all_suggestions:
            for index, (name, _description) in enumerate(self._all_suggestions):
                if name == selected_before:
                    self._selected_index = index
                    break

        if self._suggestions_visible and self._all_suggestions:
            text = self._render_lines()
        elif self._suggestions_visible and not self._all_suggestions:
            # Collapse dropdown if there are no matches for the current token.
            self._suggestions_visible = False

        self._suggestion_text = text
        self._set_suggestions_display(bool(text))
        self.query_one("#command-suggestions", Static).update(text)
        self._sync_height()

    def on_input_changed(self, event: Input.Changed) -> None:
        if self._suspend_input_events:
            return
        if event.input.id != "command-input":
            return

        trigger = self._is_suggestion_trigger(event.value)
        if trigger and not self._suggestions_visible:
            self._suggestions_visible = True
        if not trigger and self._suggestions_visible:
            self._suggestions_visible = False

        self.update_completions(event.value)

    def on_click(self, event: Click) -> None:
        if event.widget is None:
            return

        if event.widget.id == "command-input":
            if self._is_suggestion_trigger(self.command_value):
                self.reveal_suggestions()
            else:
                self.hide_suggestions()
            return

        if event.widget.id != "command-suggestions":
            return
        if not self._suggestions_visible or self._clickable_rows <= 0:
            return

        local_y = int(event.y)
        if hasattr(event.widget, "region"):
            local_y = int(event.y - event.widget.region.y)

        if local_y < 0 or local_y >= self._clickable_rows:
            return

        selected = self._view_start + local_y
        if selected >= len(self._all_suggestions):
            return

        self._selected_index = selected
        self._render_suggestion_text()
        self.commit_selected_to_input(trailing_space=True, hide_after_commit=True)

    def _render_suggestion_text(self) -> None:
        text = self._render_lines()
        self._suggestion_text = text
        self._set_suggestions_display(bool(text))
        self.query_one("#command-suggestions", Static).update(text)
        self._sync_height()

    def _render_lines(self) -> str:
        if not self._all_suggestions:
            return ""

        total = len(self._all_suggestions)
        rows = self._suggestion_rows

        if self._selected_index < self._view_start:
            self._view_start = self._selected_index
        if self._selected_index >= self._view_start + rows:
            self._view_start = self._selected_index - rows + 1

        start = max(0, min(self._view_start, max(0, total - rows)))
        end = min(total, start + rows)

        self._view_start = start
        self._clickable_rows = max(0, end - start)

        rendered: list[str] = []
        for index in range(start, end):
            name, desc = self._all_suggestions[index]
            marker = ">>" if index == self._selected_index else "  "
            rendered.append(f"{marker} {name} : {desc}")

        if total > rows:
            rendered.append(f"({self._selected_index + 1}/{total})")
        return "\n".join(rendered)

    def _is_suggestion_trigger(self, value: str) -> bool:
        raw = (value or "").lstrip()
        if not raw.startswith("/"):
            return bool(self._runtime_prefix_suggestions(raw) or self._at_mention_suggestions(value))

        command_token, suffix = self._split_command_and_suffix(raw)
        if suffix == "":
            return True

        return bool(self._argument_suggestions(command_token, suffix))

    def _suggestions_for_query(self, query: str) -> list[tuple[str, str]]:
        raw = query.lstrip()
        if not raw.startswith("/"):
            return self._runtime_prefix_suggestions(raw) or self._at_mention_suggestions(query)

        command_token, suffix = self._split_command_and_suffix(query)
        if suffix != "":
            return self._argument_suggestions(command_token, suffix)

        lookup = command_token if command_token else "/"
        return self._registry.suggest(
            query=lookup,
            locked_mode=self._locked_mode,
            limit=0,
        )

    def _at_mention_suggestions(self, query: str) -> list[tuple[str, str]]:
        """Suggests files for a trailing ``@token``. Each value replaces the whole line."""
        match = _AT_MENTION_PATTERN.search(query)
        if match is None:
            return []
        head = query[: match.start()]
        fragment = match.group(1)
        return [
            (f"{head}@{path}", "Mention file" if not is_dir else "Mention folder")
            for path, is_dir in find_mentions(Path.cwd(), fragment)
        ]

    def _runtime_prefix_suggestions(self, raw: str) -> list[tuple[str, str]]:
        if raw == "":
            return []
        try:
            app = self.app
        except Exception:
            return []
        runtime = getattr(app, "runtime", None)
        resolver = getattr(runtime, "prefix_completions", None)
        if not callable(resolver):
            return []
        return list(resolver(raw))

    def _argument_suggestions(
        self,
        command_token: str,
        suffix_text: str,
    ) -> list[tuple[str, str]]:
        combined: list[tuple[str, str]] = []
        seen: set[str] = set()
        for provider in self._argument_providers:
            for suggestion, description in provider(command_token, suffix_text):
                if suggestion in seen:
                    continue
                seen.add(suggestion)
                combined.append((suggestion, description))
        return combined

    def register_argument_provider(self, provider: ArgumentSuggestionProvider) -> None:
        if provider in self._argument_providers:
            return
        self._argument_providers.insert(0, provider)

    def _runtime_argument_suggestions(
        self,
        command_token: str,
        suffix_text: str,
    ) -> list[tuple[str, str]]:
        try:
            app = self.app
        except Exception:
            return []
        runtime = getattr(app, "runtime", None)
        resolver = getattr(runtime, "command_argument_suggestions", None)
        if not callable(resolver):
            return []
        suggestions = resolver(command_token, suffix_text)
        if not isinstance(suggestions, list):
            return []
        return [
            (str(item[0]), str(item[1])) for item in suggestions if isinstance(item, tuple) and len(item) == 2
        ]

    def _split_command_and_suffix(self, value: str) -> tuple[str, str]:
        raw = (value or "").lstrip()
        if not raw:
            return "", ""
        if " " not in raw:
            return raw, ""

        command, remainder = raw.split(" ", 1)
        if remainder:
            return command, f" {remainder}"
        if raw.endswith(" "):
            return command, " "
        return command, ""

    def _set_suggestions_display(self, visible: bool) -> None:
        suggestions = self.query_one("#command-suggestions", Static)
        suggestions.display = visible

    def _sync_height(self) -> None:
        lines = 0
        if self._suggestion_text:
            lines = self._suggestion_text.count("\n") + 1
        self.styles.height = self._collapsed_height + lines
