"""Tests for brave: command links and brave-form blocks in workspace markdown."""

from __future__ import annotations

import asyncio

import pytest
from textual.widgets import Markdown

from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_widget import WorkspaceWidget
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_markdown_actions_service import (
    WorkspaceMarkdownActionsService,
)
from brave_tui.tui_events.brave_tui_event_bus import EventBus

_FORM_BLOCK = """Intro

```brave-form
{
  "title": "Create note",
  "command": "note-create",
  "fields": [{"name": "title", "label": "Title", "kind": "text"}]
}
```
"""


def test_prepare_replaces_form_block_with_link_and_keeps_schema() -> None:
    actions = WorkspaceMarkdownActionsService()

    rendered = actions.prepare(_FORM_BLOCK)

    assert "```brave-form" not in rendered
    assert "[Create note](brave-form:1)" in rendered
    assert actions.form("brave-form:1")["command"] == "note-create"


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("{not json", "is not valid JSON"),
        ('{"fields": [{"name": "a"}]}', "has no 'command'"),
        ('{"command": "x", "fields": []}', "has no 'fields'"),
    ],
)
def test_prepare_rejects_invalid_form_block(body: str, message: str) -> None:
    markdown = f"```brave-form\n{body}\n```"

    with pytest.raises(ValueError, match=message):
        WorkspaceMarkdownActionsService().prepare(markdown)


def test_command_line_decodes_url_encoded_command() -> None:
    assert WorkspaceMarkdownActionsService.command_line("brave:/status%20--verbose") == "/status --verbose"


def test_command_line_rejects_empty_link() -> None:
    with pytest.raises(ValueError, match="empty brave command link"):
        WorkspaceMarkdownActionsService.command_line("brave:")


def test_clicking_command_link_runs_registered_command() -> None:
    calls: list[list[str]] = []
    registry = CommandRegistry()
    registry.register("probe", handler=lambda _app, args: calls.append(list(args)))

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            workspace = app.query_one("#workspace", WorkspaceWidget)
            workspace.show_markdown_page("Links", "[Run](brave:/probe%20one%20two)")
            await pilot.pause()
            page = app.query_one("#workspace-page", Markdown)
            page.post_message(Markdown.LinkClicked(page, "brave:/probe%20one%20two"))
            await pilot.pause()

    asyncio.run(_scenario())

    assert calls == [["one", "two"]]


def test_submitting_form_runs_command_with_one_argument_per_field() -> None:
    calls: list[list[str]] = []
    registry = CommandRegistry()
    registry.register("note-create", handler=lambda _app, args: calls.append(list(args)))
    schema = {
        "command": "note-create",
        "fields": [{"name": "title"}, {"name": "pinned"}, {"name": "tags"}, {"name": "body"}],
    }

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            workspace = app.query_one("#workspace", WorkspaceWidget)
            workspace._submit_markdown_form(
                schema,
                {"title": "Hello world", "pinned": True, "tags": ["a", "b"], "body": None},
            )
            await pilot.pause()

    asyncio.run(_scenario())

    assert calls == [["Hello world", "true", "a,b", ""]]
