"""Interactive extensions list screen with keyboard/mouse row selection."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.coordinate import Coordinate
from textual.events import Key
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import DataTable, Input, Static
from tui_breadcrumbs.breadcrumb import Breadcrumb
from tui_components.tables import ExtensionListTable
from tui_shell.activity_screens_contract import screen_text
from tui_shell.screen_asset_loader import load_screen_css


class ExtensionsPageScreen(ModalScreen[None]):
    """Displays installed extensions as a selectable table."""

    BINDINGS = [("f2", "start_inline_edit", "Edit cell")]

    DEFAULT_CSS = load_screen_css("extensions_page_screen.tcss")

    class ExtensionSelected(Message):
        """Emitted when a row is selected for settings navigation."""

        def __init__(self, extension_name: str) -> None:
            super().__init__()
            self.extension_name = extension_name

    def __init__(
        self,
        entries: list[dict[str, str]],
        sources: list[str],
    ) -> None:
        super().__init__(id="extensions-page")
        self._entries = list(entries)
        self._sources = list(sources)
        self._entry_names = {row["name"] for row in self._entries}
        self._editable_columns = self._editable_columns_setting(
            "extensions-editable-columns",
            "1:version,2:description,3:entry_point",
        )
        self._dismiss_key = self._key_setting("extensions-key-dismiss", "b")
        self._editing_coordinate: tuple[int, int] | None = None
        self._editing_field: str | None = None

    def compose(self) -> ComposeResult:
        with Vertical(id="extensions-page-viewport"):
            with Vertical(id="extensions-page-panel"):
                yield Breadcrumb(
                    screen_text("extensions-breadcrumb-primary", "Extensions"),
                    screen_text("extensions-breadcrumb-secondary", "Installed"),
                    id="extensions-page-breadcrumb",
                )
                yield Static(
                    screen_text("extensions-title", "Installed Extensions"),
                    id="extensions-page-title",
                )
                yield Static(
                    screen_text(
                        "extensions-hint",
                        "Use arrows + Enter, or click a row to open settings. "
                        "Press F2 to edit the selected cell. Esc/B returns.",
                    ),
                    id="extensions-page-hint",
                )
                yield ExtensionListTable(id="extensions-table")
                yield Input(
                    placeholder=screen_text(
                        "extensions-inline-edit-placeholder",
                        "Edit value and press Enter",
                    ),
                    id="extensions-inline-editor",
                )
                yield Static(self._sources_text(), id="extensions-page-sources")

    def on_mount(self) -> None:
        self._fit_workspace_bounds()
        self.call_after_refresh(self._fit_workspace_bounds)
        table = self.query_one("#extensions-table", DataTable)
        ExtensionListTable.configure_table(
            table,
            cursor_type="cell",
            columns=(
                screen_text("extensions-column-name", "Name"),
                screen_text("extensions-column-version", "Version"),
                screen_text("extensions-column-description", "Description"),
                screen_text("extensions-column-entry-point", "Entry Point"),
            ),
        )

        if self._entries:
            for row in self._entries:
                table.add_row(
                    row["name"],
                    row["version"],
                    row.get("description", ""),
                    row["entry_point"],
                    key=row["name"],
                )
        else:
            table.add_row(
                screen_text("extensions-empty-name", "(none)"),
                screen_text("extensions-empty-value", "-"),
                screen_text("extensions-empty-description", "No loaded extensions discovered."),
                screen_text("extensions-empty-value", "-"),
            )

        table.focus()

    def _fit_workspace_bounds(self) -> None:
        fit_modal_bounds = getattr(self.app, "_fit_workspace_modal_bounds", None)
        if callable(fit_modal_bounds):
            fit_modal_bounds(self)

    def on_key(self, event: Key) -> None:
        if event.key == "escape" and self._editing_coordinate is not None:
            self._stop_inline_edit(commit=False)
            event.stop()
            return
        if event.key.lower() == self._dismiss_key:
            if self._editing_coordinate is not None:
                self._stop_inline_edit(commit=False)
                event.stop()
                return
            self.dismiss(None)
            event.stop()
            return
        if event.key.lower() in {"escape", self._dismiss_key}:
            self.dismiss(None)
            event.stop()

    def action_start_inline_edit(self) -> None:
        self._start_inline_edit()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "extensions-inline-editor":
            return
        self._stop_inline_edit(commit=True)
        event.stop()

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        row_key = getattr(event, "row_key", None)
        if row_key is None:
            return
        selected = str(getattr(row_key, "value", row_key))
        if selected not in self._entry_names:
            return
        self.post_message(self.ExtensionSelected(selected))

    def on_data_table_cell_selected(self, event: DataTable.CellSelected) -> None:
        row_key = getattr(event, "cell_key", None)
        if row_key is None:
            return
        selected = str(getattr(row_key.row_key, "value", row_key.row_key))
        if selected not in self._entry_names:
            return
        self.post_message(self.ExtensionSelected(selected))

    def _start_inline_edit(self) -> None:
        table = self.query_one("#extensions-table", DataTable)
        coordinate = table.cursor_coordinate
        cell_key = table.coordinate_to_cell_key(coordinate)
        row_name = str(getattr(cell_key.row_key, "value", cell_key.row_key))
        field = self._editable_columns.get(coordinate.column)
        if row_name not in self._entry_names or field is None:
            return

        current_value = str(table.get_cell_at(coordinate))
        editor = self.query_one("#extensions-inline-editor", Input)
        editor.value = current_value
        editor.display = True
        editor.focus()
        editor.cursor_position = len(editor.value)
        self._editing_coordinate = (coordinate.row, coordinate.column)
        self._editing_field = field

    def _stop_inline_edit(self, commit: bool) -> None:
        coordinate = self._editing_coordinate
        field = self._editing_field
        editor = self.query_one("#extensions-inline-editor", Input)
        editor_value = editor.value
        editor.value = ""
        editor.display = False

        if commit and coordinate is not None and field is not None:
            table = self.query_one("#extensions-table", DataTable)
            row, column = coordinate
            target = Coordinate(row, column)
            table.update_cell_at(target, editor_value, update_width=True)
            row_key = table.coordinate_to_cell_key(target).row_key
            row_name = str(getattr(row_key, "value", row_key))
            for entry in self._entries:
                if entry.get("name") == row_name:
                    entry[field] = editor_value
                    break
        self._editing_coordinate = None
        self._editing_field = None
        self.query_one("#extensions-table", DataTable).focus()

    def _sources_text(self) -> str:
        if not self._sources:
            return screen_text("extensions-sources-none", "Recorded sources: none")
        lines = [screen_text("extensions-sources-title", "Recorded sources:")]
        prefix = screen_text("extensions-sources-item-prefix", "- ")
        lines.extend(f"{prefix}{source}" for source in self._sources)
        return "\n".join(lines)

    @staticmethod
    def _key_setting(element_id: str, default: str) -> str:
        return screen_text(element_id, default).strip().lower() or default

    @staticmethod
    def _editable_columns_setting(element_id: str, default: str) -> dict[int, str]:
        mapping: dict[int, str] = {}
        raw = screen_text(element_id, default)
        for token in raw.split(","):
            item = token.strip()
            if not item or ":" not in item:
                continue
            key_text, value = item.split(":", 1)
            value_name = value.strip()
            if not value_name:
                continue
            try:
                column_index = int(key_text.strip())
            except ValueError:
                continue
            mapping[column_index] = value_name
        if mapping:
            return mapping
        return {1: "version", 2: "description", 3: "entry_point"}
