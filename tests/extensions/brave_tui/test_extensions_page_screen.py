"""Tests for extensions page screen module."""

from types import SimpleNamespace

from tui_shell.extensions_page_screen import ExtensionsPageScreen


class _InputStub:
    def __init__(self) -> None:
        self.value = "updated value"
        self.display = True


class _TableStub:
    def __init__(self) -> None:
        self.focused = False

    def focus(self) -> None:
        self.focused = True


class TestExtensionsPageScreen:
    """Verify extensions page helper and event-guard behavior."""

    def test_sources_text_handles_empty_and_non_empty_sources(self, monkeypatch) -> None:
        screen_empty = ExtensionsPageScreen(entries=[], sources=[])
        screen_non_empty = ExtensionsPageScreen(entries=[], sources=["source-a", "source-b"])
        monkeypatch.setattr(
            "tui_shell.extensions_page_screen.screen_text",
            lambda key, default: {
                "extensions-sources-none": "Recorded sources: none",
                "extensions-sources-header": "Recorded sources:",
                "extensions-sources-item-prefix": "- ",
            }.get(key, default),
        )

        assert screen_empty._sources_text() == "Recorded sources: none"  # noqa: SLF001
        assert screen_non_empty._sources_text() == "Recorded sources:\n- source-a\n- source-b"  # noqa: SLF001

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
        screen.on_data_table_row_selected(
            SimpleNamespace(row_key=SimpleNamespace(value="unknown"))
        )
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
        screen._editing_coordinate = (0, 2)  # noqa: SLF001
        screen._editing_field = "description"  # noqa: SLF001
        def query_one(selector: str, *_args):
            if selector == "#extensions-inline-editor":
                return editor
            return table

        screen.query_one = query_one  # type: ignore[method-assign]

        screen._stop_inline_edit(commit=False)  # noqa: SLF001

        assert editor.value == ""
        assert editor.display is False
        assert screen._editing_coordinate is None  # noqa: SLF001
        assert screen._editing_field is None  # noqa: SLF001
        assert table.focused is True
