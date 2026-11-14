"""Interactive extensions list screen with keyboard/mouse row selection."""

from __future__ import annotations

from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.coordinate import Coordinate
from textual.events import Key
from textual.message import Message
from textual.widgets import DataTable, Input, Static
from brave_tui_sdk.bsml_screen_contract import BsmlScreenContract
from brave_tui_sdk.screen_components.breadcrump.breadcrump_screen import Breadcrumb
from brave_tui_sdk.screen_components.table.extension_list_table import ExtensionListTable
from brave_tui.tui_dashboard.workspace.components.extensions.brave_tui_extensions_controller import (
    ExtensionsScreenViewController,
)
from brave_tui.tui_dashboard.workspace.components.extensions.brave_tui_extensions_model import (
    ExtensionsScreenModel,
)
from brave_tui.tui_dashboard.workspace.components.extensions.brave_tui_extensions_service import (
    ExtensionsService,
)
from brave_tui_sdk.workspace_activity_panel import WorkspaceActivityPanel

_SCREEN_CONTRACT = BsmlScreenContract.from_screen_file(
    __file__,
    fallback_bsml_files=(Path(__file__).resolve().parents[1] / "brave_tui_activity_screens.bsml",),
)
_SCREEN_CONFIG_ID = "extensions-screen-content"


def screen_text(element_id: str, default: str = "") -> str:
    value = _SCREEN_CONTRACT.screen_text_required(element_id)
    return value if value.strip() else default


def screen_attr(attr_name: str, default: str = "") -> str:
    return _SCREEN_CONTRACT.screen_attr(_SCREEN_CONFIG_ID, attr_name, default)


class ExtensionsPageScreen(WorkspaceActivityPanel):
    """Displays installed extensions as a selectable table."""

    DEFAULT_CSS = _SCREEN_CONTRACT.required_css_text()

    class ExtensionSelected(Message):
        """Emitted when a row is selected for settings navigation."""

        def __init__(self, extension_name: str) -> None:
            super().__init__()
            self.extension_name = extension_name

    def __init__(
        self,
        entries: list[dict[str, str]],
        sources: list[str],
        *,
        dismiss_key: str | None = None,
        escape_key: str | None = None,
        cell_mode_key: str | None = None,
        editable_columns: str | None = None,
        table_cursor_type: str | None = None,
    ) -> None:
        super().__init__(id="extensions-page")
        self._controller = ExtensionsScreenViewController()
        self._service = ExtensionsService()
        self._entries = list(entries)
        self._sources = list(sources)
        self._entry_names = {row["name"] for row in self._entries}
        editable_columns_raw = editable_columns or screen_attr(
            "data-editable-columns",
            "1:version,2:description,3:entry_point",
        )
        self._editable_columns = self._service.editable_columns_setting(
            editable_columns_raw,
            element_id="extensions-editable-columns",
        )
        dismiss_key_raw = dismiss_key or screen_attr(
            "data-key-dismiss",
            "b",
        )
        self._dismiss_key = self._service.key_setting(
            dismiss_key_raw,
            element_id="extensions-key-dismiss",
        )
        escape_key_raw = escape_key or screen_attr(
            "data-key-escape",
            "escape",
        )
        self._escape_key = self._service.key_setting(
            escape_key_raw,
            element_id="extensions-key-escape",
        )
        cell_mode_key_raw = cell_mode_key or screen_attr(
            "data-key-cell-mode",
            "f2",
        )
        self._cell_mode_key = self._service.key_setting(
            cell_mode_key_raw,
            element_id="extensions-key-cell-mode",
        )
        self._table_cursor_type = (
            table_cursor_type or screen_attr("data-cursor-type", "cell")
        ).strip() or "cell"
        self._editing_coordinate: tuple[int, int] | None = None
        self._editing_field: str | None = None
        self._state = ExtensionsScreenModel(source_count=len(self._sources))

    def compose(self) -> ComposeResult:
        with Vertical(id="extensions-page-viewport"):
            with Vertical(id="extensions-page-panel"):
                yield Breadcrumb(
                    screen_text("extensions-breadcrumb-primary"),
                    screen_text("extensions-breadcrumb-secondary"),
                    widget_id="extensions-page-breadcrumb",
                )
                yield Static(
                    _SCREEN_CONTRACT.screen_text_required("extensions-title"),
                    id="extensions-page-title",
                )
                yield Static(
                    _SCREEN_CONTRACT.screen_text_required("extensions-hint"),
                    id="extensions-page-hint",
                )
                yield ExtensionListTable(id="extensions-table")
                yield Input(
                    placeholder=_SCREEN_CONTRACT.screen_text_required("extensions-inline-edit-placeholder"),
                    id="extensions-inline-editor",
                )
                yield Static(self._sources_text(), id="extensions-page-sources")

    def on_mount(self) -> None:
        table = self.query_one("#extensions-table", DataTable)
        ExtensionListTable.configure_table(
            table,
            cursor_type=self._table_cursor_type,
            columns=(
                screen_text("extensions-column-name"),
                screen_text("extensions-column-version"),
                screen_text("extensions-column-description"),
                screen_text("extensions-column-entry-point"),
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
                screen_text("extensions-empty-name"),
                screen_text("extensions-empty-value"),
                screen_text("extensions-empty-description"),
                screen_text("extensions-empty-value"),
            )

        table.focus()

    def on_key(self, event: Key) -> None:
        key = event.key.lower()
        if event.key == self._escape_key and self._editing_coordinate is not None:
            self._stop_inline_edit(commit=False)
            event.stop()
            return
        if key == self._cell_mode_key:
            self._start_inline_edit()
            event.stop()
            return
        if key == self._dismiss_key:
            if self._editing_coordinate is not None:
                self._stop_inline_edit(commit=False)
                event.stop()
                return
            self.close_panel()
            event.stop()
            return
        if key in {self._escape_key, self._dismiss_key}:
            self.close_panel()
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
        self._state = self._controller.apply_selected_extension(self._state, selected)
        self.post_message(self.ExtensionSelected(selected))

    def on_data_table_cell_selected(self, event: DataTable.CellSelected) -> None:
        row_key = getattr(event, "cell_key", None)
        if row_key is None:
            return
        selected = str(getattr(row_key.row_key, "value", row_key.row_key))
        if selected not in self._entry_names:
            return
        self._state = self._controller.apply_selected_extension(self._state, selected)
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
        self._state = self._controller.start_inline_edit(
            self._state,
            row=coordinate.row,
            column=coordinate.column,
            field=field,
        )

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
            self._service.update_entry_field(
                self._entries,
                row_name=row_name,
                field=field,
                value=editor_value,
            )
        self._editing_coordinate = None
        self._editing_field = None
        self._state = self._controller.stop_inline_edit(self._state)
        self.query_one("#extensions-table", DataTable).focus()

    def _sources_text(self) -> str:
        return self._service.sources_text(
            self._sources,
            empty_text=screen_text("extensions-sources-none", ""),
            header_text=screen_text("extensions-sources-header", ""),
            item_prefix=screen_text("extensions-sources-item-prefix", ""),
        )
