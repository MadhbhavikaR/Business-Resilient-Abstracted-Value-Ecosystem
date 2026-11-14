"""Tests for the key, value, and type rows in the input-form popup."""

import asyncio

from textual.widgets import Button, Input, Select

from brave_tui.tui_dashboard.workspace.components.input_form.brave_tui_input_form_key_value_rows import (
    BraveTuiInputFormKeyValueRows,
)
from brave_tui.tui_dashboard.workspace.components.input_form.brave_tui_input_form_screen import (
    InputFormPopupScreen,
)
from doubles.extensions.brave_tui.key_value_host_app import _KeyValueHostApp

_FIELD_NAME = "environment"


def _schema(initial_rows: list[dict[str, str]]) -> dict[str, object]:
    return {
        "fields": [
            {
                "name": _FIELD_NAME,
                "label": "Environment",
                "kind": "key_value",
                "required": True,
                "value": initial_rows,
            }
        ]
    }


def test_validate_rows_reports_missing_and_duplicate_keys():
    assert BraveTuiInputFormKeyValueRows.validate_rows([{"key": "A", "value": "1", "type": "text"}]) == ""
    assert (
        BraveTuiInputFormKeyValueRows.validate_rows([{"key": "", "value": "1", "type": "text"}])
        == "every row needs a key"
    )
    assert (
        BraveTuiInputFormKeyValueRows.validate_rows(
            [
                {"key": "A", "value": "1", "type": "text"},
                {"key": "A", "value": "2", "type": "password"},
            ]
        )
        == "duplicate key 'A'"
    )


def test_key_value_rows_add_mask_collect_and_validate():
    async def _run() -> None:
        screen = InputFormPopupScreen(
            schema=_schema([{"key": "API_HOST", "value": "example", "type": "text"}])
        )
        app = _KeyValueHostApp()
        async with app.run_test() as pilot:
            app.mount(screen)
            await pilot.pause()

            rows = screen.query_one(BraveTuiInputFormKeyValueRows)
            rows.query_one(f"#{rows.id}-add", Button).press()
            await pilot.pause()

            new_row = rows.query(".brave-tui-kv-row").last()
            new_row.query_one(".brave-tui-kv-key", Input).value = "DB_PASSWORD"
            new_row.query_one(".brave-tui-kv-value", Input).value = "s3cret"
            new_row.query_one(".brave-tui-kv-type", Select).value = "password"
            await pilot.pause()

            assert new_row.query_one(".brave-tui-kv-value", Input).password is True

            collected = rows.collect()
            assert collected == [
                {"key": "API_HOST", "value": "example", "type": "text"},
                {"key": "DB_PASSWORD", "value": "s3cret", "type": "password"},
            ]
            assert BraveTuiInputFormKeyValueRows.validate_rows(collected) == ""

            new_row.query_one(".brave-tui-kv-key", Input).value = "API_HOST"
            await pilot.pause()
            duplicate = rows.collect()
            assert BraveTuiInputFormKeyValueRows.validate_rows(duplicate) == ("duplicate key 'API_HOST'")

            new_row.query_one(".brave-tui-kv-remove").press()
            await pilot.pause()
            assert len(rows.query(".brave-tui-kv-row")) == 1

    asyncio.run(_run())
