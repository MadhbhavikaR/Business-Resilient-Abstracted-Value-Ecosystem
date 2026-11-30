"""Tests for schema-driven input popup parsing and field semantics."""

import asyncio
import pytest
from textual.widgets import Input, Select, Static
from brave_tui.tui_dashboard.workspace.components.input_form.brave_tui_input_form_screen import (
    InputFormPopupScreen,
)
from doubles.extensions.brave_tui.form_host_app import _FormHostApp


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

    datetime_field = screen._field_by_name["a"]
    radio_field = screen._field_by_name["b"]

    assert screen._field_kind(datetime_field) == "datetime"
    assert screen._field_kind(radio_field) == "radio"
    assert screen._option_items(radio_field) == [
        {"label": "low", "value": "low"},
        {"label": "High", "value": "high"},
    ]


def test_dropdown_is_the_only_single_choice_field_kind():
    screen = InputFormPopupScreen(
        schema={"fields": [{"name": "region", "kind": "dropdown", "options": ["eu", "us"]}]}
    )

    field = screen._field_by_name["region"]

    assert screen._field_kind(field) == "dropdown"
    builders = screen._field_builders()
    assert "dropdown" in builders
    assert "select" not in builders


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

    assert screen._layout == "accordion"
    assert len(screen._sections) == 1
    assert screen._sections[0]["id"] == "general"

    assert screen._as_bool("yes") is True
    assert screen._as_bool("no") is False
    assert screen._list_value("alpha") == ["alpha"]
    assert screen._list_value(["a", "b"]) == ["a", "b"]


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

    assert screen._validate_builtin({"ticket": "ABC-1234"}) == ""
    assert screen._validate_builtin({"ticket": "bad-value"}) == "Ticket does not match required format"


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

    assert screen._validate_builtin({"token": "abc"}) == "Token has invalid regex pattern"


def test_path_field_kind_alias_and_widget_construction(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    screen = InputFormPopupScreen(
        schema={
            "fields": [
                {"name": "target.path", "kind": "filepath", "value": ""},
            ]
        }
    )

    field = screen._field_by_name["target.path"]
    assert screen._field_kind(field) == "path"

    widgets = screen._widget_for_field(field)
    assert len(widgets) == 2
    assert isinstance(widgets[1], Select)

    widget_id = screen._field_widget_id("target.path")
    assert screen._field_name_for_widget_id(widget_id) == "target.path"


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

    query_field = screen._field_by_name["query"]
    query_widgets = screen._widget_for_field(query_field)
    assert isinstance(query_widgets[0], Input)
    assert query_widgets[0].tooltip is not None
    assert "Search query" in str(query_widgets[0].tooltip)
    assert "Enter keywords" in str(query_widgets[0].tooltip)
    assert "Warning: Uses API quota" in str(query_widgets[0].tooltip)
    assert "Tip: Try focused terms" in str(query_widgets[0].tooltip)

    target_field = screen._field_by_name["target"]
    target_widgets = screen._widget_for_field(target_field)
    assert isinstance(target_widgets[0], Input)
    assert isinstance(target_widgets[1], Select)
    assert str(target_widgets[0].tooltip) == "Select a file or folder"
    assert str(target_widgets[1].tooltip) == "Select a file or folder"


def test_path_suggestions_filter_files_and_directories(tmp_path, monkeypatch):
    (tmp_path / "demo-dir").mkdir()
    (tmp_path / "demo-file.txt").write_text("x", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    screen = InputFormPopupScreen(schema={"fields": [{"name": "target", "kind": "path"}]})

    path_suggestions = screen._path_suggestions("demo", "path")
    values = [value for _label, value in path_suggestions]
    assert "demo-dir/" in values
    assert "demo-file.txt" in values

    dir_suggestions = screen._path_suggestions("demo", "directory")
    dir_values = [value for _label, value in dir_suggestions]
    assert "demo-dir/" in dir_values
    assert "demo-file.txt" not in dir_values


def test_path_suggestions_stop_when_input_ends_with_whitespace(tmp_path, monkeypatch):
    (tmp_path / "demo-dir").mkdir()
    monkeypatch.chdir(tmp_path)

    screen = InputFormPopupScreen(schema={"fields": [{"name": "target", "kind": "path"}]})

    suggestions = screen._path_suggestions("demo-dir/ ", "path")
    assert suggestions == []


def test_tab_accepts_path_suggestion_before_submit(tmp_path, monkeypatch):
    (tmp_path / "demo-dir").mkdir()
    monkeypatch.chdir(tmp_path)

    async def _scenario() -> None:
        app = _FormHostApp()
        screen = InputFormPopupScreen(schema={"fields": [{"name": "target", "kind": "path"}]})
        async with app.run_test() as pilot:
            app.open_panel(screen, lambda value: setattr(app, "result", value))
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
            app.open_panel(screen, lambda value: setattr(app, "result", value))
            await pilot.pause()
            await pilot.click("#input-form-target")
            await pilot.press("d", "e", "m", "o", "enter")
            await pilot.pause()

            assert app.result == {"target": "demo"}

    asyncio.run(_scenario())


def test_bsml_defaults_and_overrides_drive_input_form_keys():
    defaults = InputFormPopupScreen(schema={"fields": []})
    assert defaults._dismiss_key == "escape"
    assert defaults._accept_suggestion_key == "tab"
    assert defaults._submit_key == "enter"
    assert defaults._submit_alt_key == "ctrl+enter"

    overridden = InputFormPopupScreen(
        schema={"fields": []},
        config_overrides={
            "data-key-dismiss": "q",
            "data-key-accept-suggestion": "ctrl+i",
            "data-key-submit": "f2",
            "data-key-submit-alt": "ctrl+s",
        },
    )
    assert overridden._dismiss_key == "q"
    assert overridden._accept_suggestion_key == "ctrl+i"
    assert overridden._submit_key == "f2"
    assert overridden._submit_alt_key == "ctrl+s"


def test_submit_and_cancel_stay_visible_when_fields_overflow():
    fields = [{"name": f"field_{index}", "kind": "text"} for index in range(30)]
    screen = InputFormPopupScreen(schema={"fields": fields})
    host = _FormHostApp()

    async def _run() -> None:
        async with host.run_test(size=(80, 20)) as pilot:
            host.open_panel(screen, on_done=None)
            await pilot.pause()
            screen_height = screen.size.height
            for button_id in ("#input-form-submit", "#input-form-cancel"):
                button = screen.query_one(button_id)
                assert button.region.bottom <= screen_height, button_id

    asyncio.run(_run())


def test_unknown_field_kind_raises_with_fix_line():
    with pytest.raises(ValueError, match=r"unknown kind 'selcet' for input form field 'target'") as info:
        InputFormPopupScreen(schema={"fields": [{"name": "target", "kind": "selcet"}]})
    assert "fix: set kind to one of" in str(info.value)


def test_unknown_field_kind_in_section_raises():
    schema = {"sections": [{"id": "s", "fields": [{"name": "x", "kind": "panel"}]}]}
    with pytest.raises(ValueError, match="unknown kind 'panel'"):
        InputFormPopupScreen(schema=schema)


def test_picker_kind_aliases_normalize_to_picker_kinds():
    screen = InputFormPopupScreen(schema={"fields": []})
    assert screen._field_kind({"kind": "date-picker"}) == "date"
    assert screen._field_kind({"kind": "time-picker"}) == "time"
    assert screen._field_kind({"kind": "calendar-picker"}) == "calendar"


def test_picker_kinds_mount_real_widgets_and_submit_their_values():
    from brave_tui_sdk.app.picker_widgets import CalendarPickerSelect, DatePickerInput, TimePickerInput

    schema = {
        "fields": [
            {"name": "day", "kind": "date", "value": "2026-10-27"},
            {"name": "at", "kind": "time", "value": "10:30"},
            {"name": "billing", "kind": "calendar", "value": "2026-12-15"},
        ]
    }

    async def _scenario() -> None:
        app = _FormHostApp()
        screen = InputFormPopupScreen(schema=schema)
        async with app.run_test() as pilot:
            app.open_panel(screen, lambda value: setattr(app, "result", value))
            await pilot.pause()
            assert isinstance(screen.query_one("#input-form-day"), DatePickerInput)
            assert isinstance(screen.query_one("#input-form-at"), TimePickerInput)
            assert isinstance(screen.query_one("#input-form-billing"), CalendarPickerSelect)

            await pilot.click("#input-form-submit")
            await pilot.pause()
            assert app.result == {"day": "2026-10-27", "at": "10:30", "billing": "2026-12-15"}

    asyncio.run(_scenario())


def test_countdown_shows_time_left_and_reports_time_up_at_the_deadline():
    async def _scenario():
        app = _FormHostApp()
        screen = InputFormPopupScreen(
            schema={"fields": [{"name": "answer", "kind": "text"}], "timeout_seconds": 90}
        )
        async with app.run_test() as pilot:
            app.open_panel(screen, lambda value: setattr(app, "result", value))
            await pilot.pause()
            countdown = screen.query_one("#input-form-countdown", Static)
            assert "1m 30s" in str(countdown.content)

            screen._deadline = 0.0
            screen._tick_countdown()
            await pilot.pause()
            assert "Time is up" in str(countdown.content)

    asyncio.run(_scenario())
