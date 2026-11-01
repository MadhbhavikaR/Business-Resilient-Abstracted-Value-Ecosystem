"""Command entry lane for slash-command interaction."""

from __future__ import annotations

from pathlib import Path
from collections.abc import Callable
import re

from textual.app import ComposeResult
from textual.events import Click
from textual.widgets import Input, Static

from tui_shell.commands import CommandRegistry

ArgumentSuggestionProvider = Callable[[str, str], list[tuple[str, str]]]


class CommandCenterWidget(Static):
    """Owns command input and autocomplete display."""

    TITLE = "command center"

    def __init__(self, registry: CommandRegistry, suggestion_rows: int = 5) -> None:
        super().__init__(id="command-center")
        self._registry = registry
        self._locked_mode = False
        self._suggestion_rows = max(1, int(suggestion_rows))
        self._suggestion_text = ""
        self._all_suggestions: list[tuple[str, str]] = []
        self._selected_index = 0
        self._view_start = 0
        self._clickable_rows = 0
        self._suspend_input_events = False
        self._suggestions_visible = False
        # Keep one extra row so the input baseline never clips at compact sizes.
        self._collapsed_height = 6
        self._argument_providers: list[ArgumentSuggestionProvider] = [
            self._extension_install_argument_suggestions,
            self._runtime_argument_suggestions,
        ]

    def compose(self) -> ComposeResult:
        yield Static(self.TITLE, id="command-center-title")
        yield Input(placeholder="/status or ?", id="command-input")
        yield Static("", id="command-suggestions")

    def on_mount(self) -> None:
        self.hide_suggestions()
        self._sync_height()

    def set_locked_mode(self, locked_mode: bool) -> None:
        self._locked_mode = bool(locked_mode)
        self.update_completions(self.command_value)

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
            return False

        command_token, suffix = self._split_command_and_suffix(raw)
        if suffix == "":
            return True

        return bool(self._argument_suggestions(command_token, suffix))

    def _suggestions_for_query(self, query: str) -> list[tuple[str, str]]:
        command_token, suffix = self._split_command_and_suffix(query)
        if suffix != "":
            return self._argument_suggestions(command_token, suffix)

        lookup = command_token if command_token else "/"
        return self._registry.suggest(
            query=lookup,
            locked_mode=self._locked_mode,
            limit=0,
        )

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
            (str(item[0]), str(item[1]))
            for item in suggestions
            if isinstance(item, tuple) and len(item) == 2
        ]

    def _extension_install_argument_suggestions(
        self,
        command_token: str,
        suffix_text: str,
    ) -> list[tuple[str, str]]:
        if command_token != "/extension:install":  # noqa: S105 - slash command identifier.
            return []
        normalized_suffix = suffix_text.lstrip()
        if not normalized_suffix.startswith("local:"):
            return []
        path_prefix = normalized_suffix.removeprefix("local:")
        if re.search(r"\s+$", path_prefix) is not None:
            return []

        suggestions = self._local_path_suggestions(path_prefix)
        return [
            (
                f"{command_token} local:{candidate}",
                f"Local {'folder' if is_dir else 'file'}",
            )
            for candidate, is_dir in suggestions
        ]

    def _local_path_suggestions(self, path_prefix: str) -> list[tuple[str, bool]]:
        raw_prefix = (path_prefix or "").strip()
        if raw_prefix == "":
            base_dir = Path.cwd()
            name_prefix = ""
        else:
            expanded = Path(raw_prefix).expanduser()
            if raw_prefix.endswith("/"):
                base_dir = expanded
                name_prefix = ""
            else:
                base_dir = expanded.parent
                name_prefix = expanded.name

        if not base_dir.exists() or not base_dir.is_dir():
            return []

        results: list[tuple[str, bool]] = []
        try:
            entries = sorted(
                base_dir.iterdir(),
                key=lambda item: (not item.is_dir(), item.name.lower()),
            )
        except OSError:
            return []

        for entry in entries:
            if name_prefix and not entry.name.lower().startswith(name_prefix.lower()):
                continue
            display = self._display_path(entry, raw_prefix)
            is_dir = entry.is_dir()
            if is_dir:
                display = f"{display}/"
            results.append((display, is_dir))
            if len(results) >= 20:
                break
        return results

    def _display_path(self, path: Path, raw_prefix: str) -> str:
        if raw_prefix.startswith("/"):
            return str(path)
        if raw_prefix.startswith("~"):
            home = Path.home()
            try:
                rel = path.relative_to(home)
                return f"~/{rel}"
            except ValueError:
                return str(path)

        cwd = Path.cwd()
        try:
            rel = path.relative_to(cwd)
            return str(rel)
        except ValueError:
            return str(path)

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
