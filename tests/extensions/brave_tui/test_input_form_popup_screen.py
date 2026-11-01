"""Tests for schema-driven input popup parsing and field semantics."""

import asyncio
from textual.app import App
from textual.widgets import Input, Select
from tui_shell.input_form_popup_screen import InputFormPopupScreen


class _FormHostApp(App[None]):
    def __init__(self) -> None:
        super().__init__()
        self.result: dict[str, object] | None = None


def test_field_kind_and_option_normalization_cover_new_control_types():
    screen = InputFormPopupScreen(
        schema={
            "fields": [
                {"name": "a", "kind": "datetime-local"},
                {
                    "name": "b",
                    "kind": "radio",
                    "options": ["low", {"label": "High", "value": "high"}],
                },
            ]
        }
    )

    datetime_field = screen._field_by_name["a"]  # noqa: SLF001 - contract-level unit test
    radio_field = screen._field_by_name["b"]  # noqa: SLF001 - contract-level unit test

    assert screen._field_kind(datetime_field) == "datetime"  # noqa: SLF001
    assert screen._field_kind(radio_field) == "radio"  # noqa: SLF001
    assert screen._option_items(radio_field) == [  # noqa: SLF001
        {"label": "low", "value": "low"},
        {"label": "High", "value": "high"},
    ]


def test_sections_and_boolean_list_parsing_support_tabs_accordion_and_multiselect():
    screen = InputFormPopupScreen(
        schema={
            "layout": "accordion",
            "sections": [
                {
                    "id": "general",
                    "label": "General",
                    "collapsed": False,
                    "fields": [
                        {"name": "enabled", "kind": "checkbox", "value": "yes"},
                        {
                            "name": "tags",
                            "kind": "multiselect",
                            "value": "alpha",
                        },
                    ],
                }
            ],
        }
    )

    assert screen._layout == "accordion"  # noqa: SLF001
    assert len(screen._sections) == 1  # noqa: SLF001
    assert screen._sections[0]["id"] == "general"  # noqa: SLF001

    assert screen._as_bool("yes") is True  # noqa: SLF001
    assert screen._as_bool("no") is False  # noqa: SLF001
    assert screen._list_value("alpha") == ["alpha"]  # noqa: SLF001
    assert screen._list_value(["a", "b"]) == ["a", "b"]  # noqa: SLF001


def test_builtin_validation_supports_regex_patterns():
    screen = InputFormPopupScreen(
        schema={
            "fields": [
                {
                    "name": "ticket",
                    "label": "Ticket",
                    "kind": "text",
                    "regex": r"^[A-Z]{3}-\d{4}$",
                    "required": True,
                }
            ]
        }
    )

    assert screen._validate_builtin({"ticket": "ABC-1234"}) == ""  # noqa: SLF001
    assert (  # noqa: SLF001
        screen._validate_builtin({"ticket": "bad-value"}) == "Ticket does not match required format"
    )


def test_builtin_validation_reports_invalid_regex_configuration():
    screen = InputFormPopupScreen(
        schema={
            "fields": [
                {
                    "name": "token",
                    "label": "Token",
                    "kind": "text",
                    "regex": "[",
                }
            ]
        }
    )

    assert (  # noqa: SLF001
        screen._validate_builtin({"token": "abc"}) == "Token has invalid regex pattern"
    )


def test_path_field_kind_alias_and_widget_construction(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    screen = InputFormPopupScreen(
        schema={
            "fields": [
                {"name": "target.path", "kind": "filepath", "value": ""},
            ]
        }
    )

    field = screen._field_by_name["target.path"]  # noqa: SLF001 - contract-level unit test
    assert screen._field_kind(field) == "path"  # noqa: SLF001

    widgets = screen._widget_for_field(field)  # noqa: SLF001
    assert len(widgets) == 2
    assert isinstance(widgets[1], Select)

    widget_id = screen._field_widget_id("target.path")  # noqa: SLF001
    assert screen._field_name_for_widget_id(widget_id) == "target.path"  # noqa: SLF001


def test_field_metadata_is_projected_into_widget_tooltips():
    screen = InputFormPopupScreen(
        schema={
            "fields": [
                {
                    "name": "query",
                    "kind": "text",
                    "title": "Search query",
                    "tooltip": "Enter keywords",
                    "warning": "Uses API quota",
                    "suggestion": "Try focused terms",
                },
                {
                    "name": "target",
                    "kind": "path",
                    "tooltip": "Select a file or folder",
                },
            ]
        }
    )

    query_field = screen._field_by_name["query"]  # noqa: SLF001
    query_widgets = screen._widget_for_field(query_field)  # noqa: SLF001
    assert isinstance(query_widgets[0], Input)
    assert query_widgets[0].tooltip is not None
    assert "Search query" in str(query_widgets[0].tooltip)
    assert "Enter keywords" in str(query_widgets[0].tooltip)
    assert "Warning: Uses API quota" in str(query_widgets[0].tooltip)
    assert "Tip: Try focused terms" in str(query_widgets[0].tooltip)

    target_field = screen._field_by_name["target"]  # noqa: SLF001
    target_widgets = screen._widget_for_field(target_field)  # noqa: SLF001
    assert isinstance(target_widgets[0], Input)
    assert isinstance(target_widgets[1], Select)
    assert str(target_widgets[0].tooltip) == "Select a file or folder"
    assert str(target_widgets[1].tooltip) == "Select a file or folder"


def test_path_suggestions_filter_files_and_directories(tmp_path, monkeypatch):
    (tmp_path / "demo-dir").mkdir()
    (tmp_path / "demo-file.txt").write_text("x", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    screen = InputFormPopupScreen(schema={"fields": [{"name": "target", "kind": "path"}]})

    path_suggestions = screen._path_suggestions("demo", "path")  # noqa: SLF001
    values = [value for _label, value in path_suggestions]
    assert "demo-dir/" in values
    assert "demo-file.txt" in values

    dir_suggestions = screen._path_suggestions("demo", "directory")  # noqa: SLF001
    dir_values = [value for _label, value in dir_suggestions]
    assert "demo-dir/" in dir_values
    assert "demo-file.txt" not in dir_values


def test_path_suggestions_stop_when_input_ends_with_whitespace(tmp_path, monkeypatch):
    (tmp_path / "demo-dir").mkdir()
    monkeypatch.chdir(tmp_path)

    screen = InputFormPopupScreen(schema={"fields": [{"name": "target", "kind": "path"}]})

    suggestions = screen._path_suggestions("demo-dir/ ", "path")  # noqa: SLF001
    assert suggestions == []


def test_tab_accepts_path_suggestion_before_submit(tmp_path, monkeypatch):
    (tmp_path / "demo-dir").mkdir()
    monkeypatch.chdir(tmp_path)

    async def _scenario() -> None:
        app = _FormHostApp()
        screen = InputFormPopupScreen(schema={"fields": [{"name": "target", "kind": "path"}]})
        async with app.run_test() as pilot:
            app.push_screen(screen, lambda value: setattr(app, "result", value))
            await pilot.pause()
            await pilot.click("#input-form-target")
            await pilot.press("d", "e", "m", "o")
            await pilot.pause()

            await pilot.press("tab")
            await pilot.pause()
            field = screen.query_one("#input-form-target", Input)
            assert field.value == "demo-dir/"
            assert field.cursor_position == len(field.value)

            await pilot.press("enter")
            await pilot.pause()
            assert app.result == {"target": "demo-dir/"}

    asyncio.run(_scenario())


def test_enter_submits_typed_value_without_autocomplete(tmp_path, monkeypatch):
    (tmp_path / "demo-dir").mkdir()
    monkeypatch.chdir(tmp_path)

    async def _scenario() -> None:
        app = _FormHostApp()
        screen = InputFormPopupScreen(schema={"fields": [{"name": "target", "kind": "path"}]})
        async with app.run_test() as pilot:
            app.push_screen(screen, lambda value: setattr(app, "result", value))
            await pilot.pause()
            await pilot.click("#input-form-target")
            await pilot.press("d", "e", "m", "o", "enter")
            await pilot.pause()

            assert app.result == {"target": "demo"}

    asyncio.run(_scenario())
