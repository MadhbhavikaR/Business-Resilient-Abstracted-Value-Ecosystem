"""Tests for the reusable markdown screen component."""

from __future__ import annotations

import asyncio

from textual.app import App, ComposeResult
from textual.widgets import Markdown

from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.app.feedback_widgets import FeedbackWidgetFactory
from brave_tui_sdk.parser.markup_parsing_service import MarkupParsingService
from brave_tui_sdk.parser.ui_node import UINode
from brave_tui_sdk.screen_components.markdown.markdown_screen import MarkdownComponentScreen


def _markdown_node(markup: str) -> UINode:
    nodes = MarkupParsingService.parse_markup(markup, create_default_registry())
    node = next(item for item in nodes if isinstance(item, UINode))
    assert node.tag == "markdown"
    return node


async def _mounted_source(widget: Markdown) -> str:
    class _Host(App[None]):
        def compose(self) -> ComposeResult:
            yield widget

    async with _Host().run_test() as pilot:
        await pilot.pause()
        return widget.source


def test_markdown_widget_reads_text_attribute() -> None:
    widget = FeedbackWidgetFactory.build_markdown_widget(_markdown_node('<markdown text="**Bold** help" />'))

    assert isinstance(widget, Markdown)
    assert asyncio.run(_mounted_source(widget)) == "**Bold** help"


def test_markdown_widget_reads_child_text_and_keeps_inner_indentation() -> None:
    widget = FeedbackWidgetFactory.build_markdown_widget(
        _markdown_node("<markdown>\n    # Title\n\n    - one\n      - nested\n    </markdown>")
    )

    assert asyncio.run(_mounted_source(widget)) == "# Title\n\n- one\n  - nested"


def test_markdown_screen_rejects_unknown_attributes() -> None:
    errors = MarkdownComponentScreen().validate_attributes({"text": "x", "severity": "info"})

    assert errors == ["unsupported markdown attributes: severity"]


def test_markdown_screen_accepts_id_and_text() -> None:
    assert MarkdownComponentScreen().validate_attributes({"id": "help", "text": "x"}) == []
