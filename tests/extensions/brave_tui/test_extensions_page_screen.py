"""Tests for extensions page screen module."""

from types import SimpleNamespace

from brave_tui.tui_dashboard.workspace.components.extensions.brave_tui_extensions_screen import (
    ExtensionsPageScreen,
)
from doubles.extensions.brave_tui.table_stub import _TableStub
from doubles.extensions.brave_tui.test_extensions_page_screen.input_stub import _InputStub


class TestExtensionsPageScreen:
    """Verify extensions page helper and event-guard behavior."""

    def test_sources_text_handles_empty_and_non_empty_sources(self, monkeypatch) -> None:
        screen_empty = ExtensionsPageScreen(entries=[], sources=[])
        screen_non_empty = ExtensionsPageScreen(entries=[], sources=["source-a", "source-b"])
        monkeypatch.setattr(
            "brave_tui.tui_dashboard.workspace.components.extensions.brave_tui_extensions_screen.screen_text",
            lambda key, default: {
                "extensions-sources-none": "Recorded sources: none",
                "extensions-sources-header": "Recorded sources:",
                "extensions-sources-item-prefix": "- ",
            }.get(key, default),
        )

        assert screen_empty._sources_text() == "Recorded sources: none"
        assert screen_non_empty._sources_text() == "Recorded sources:\n- source-a\n- source-b"

    def test_selection_handlers_post_message_only_for_known_entries(self) -> None:
        screen = ExtensionsPageScreen(
            entries=[
                {
                    "name": "auth",
                    "version": "1.0",
                    "description": "Auth provider",
                    "entry_point": "auth:Ext",
                }
            ],
            sources=[],
        )
        posted: list[str] = []
        screen.post_message = lambda message: posted.append(message.extension_name)  # type: ignore[method-assign]

        screen.on_data_table_row_selected(SimpleNamespace(row_key=SimpleNamespace(value="auth")))
        screen.on_data_table_row_selected(SimpleNamespace(row_key=SimpleNamespace(value="unknown")))
        screen.on_data_table_cell_selected(
            SimpleNamespace(cell_key=SimpleNamespace(row_key=SimpleNamespace(value="auth")))
        )
        screen.on_data_table_cell_selected(
            SimpleNamespace(cell_key=SimpleNamespace(row_key=SimpleNamespace(value="unknown")))
        )

        assert posted == ["auth", "auth"]

    def test_stop_inline_edit_resets_editor_state_without_commit(self) -> None:
        screen = ExtensionsPageScreen(
            entries=[
                {
                    "name": "auth",
                    "version": "1.0",
                    "description": "Auth provider",
                    "entry_point": "auth:Ext",
                }
            ],
            sources=[],
        )
        editor = _InputStub()
        table = _TableStub()
        screen._editing_coordinate = (0, 2)
        screen._editing_field = "description"

        def query_one(selector: str, *_args):
            if selector == "#extensions-inline-editor":
                return editor
            return table

        screen.query_one = query_one  # type: ignore[method-assign]

        screen._stop_inline_edit(commit=False)

        assert editor.value == ""
        assert editor.display is False
        assert screen._editing_coordinate is None
        assert screen._editing_field is None
        assert table.focused is True

    def test_screen_attribute_defaults_are_loaded_from_bsml(self) -> None:
        screen = ExtensionsPageScreen(entries=[], sources=[])

        assert screen._dismiss_key == "b"
        assert screen._escape_key == "escape"
        assert screen._cell_mode_key == "f2"
        assert screen._table_cursor_type == "cell"
        assert screen._editable_columns == {1: "version", 2: "description", 3: "entry_point"}

    def test_screen_python_overrides_remain_optional(self) -> None:
        screen = ExtensionsPageScreen(
            entries=[],
            sources=[],
            dismiss_key="x",
            escape_key="esc",
            cell_mode_key="m",
            editable_columns="1:version",
            table_cursor_type="row",
        )

        assert screen._dismiss_key == "x"
        assert screen._escape_key == "esc"
        assert screen._cell_mode_key == "m"
        assert screen._table_cursor_type == "row"
        assert screen._editable_columns == {1: "version"}
