"""Tests for the Markdown prompt editor and its single-line hand-off."""

from __future__ import annotations

import asyncio

from brave_tui.tui_dashboard.workspace.components.command_center.brave_tui_markdown_editor_screen import (
    MarkdownEditorScreen,
    to_single_line,
)
from doubles.extensions.brave_tui.editor_host import _EditorHost


def test_to_single_line_joins_non_empty_lines_with_spaces() -> None:
    text = "# Title\n\n  review  the file\n- item one\n"

    assert to_single_line(text) == "# Title review  the file - item one"


def test_ctrl_s_returns_text_as_single_line() -> None:
    host = _EditorHost(MarkdownEditorScreen("first line\nsecond line"))

    async def _drive() -> None:
        async with host.run_test() as pilot:
            await pilot.press("ctrl+s")
            await pilot.pause()

    asyncio.run(_drive())

    assert host.result == "first line second line"


def test_escape_cancels_with_none() -> None:
    host = _EditorHost(MarkdownEditorScreen("unchanged"))

    async def _drive() -> None:
        async with host.run_test() as pilot:
            await pilot.press("escape")
            await pilot.pause()

    asyncio.run(_drive())

    assert host.result is None
