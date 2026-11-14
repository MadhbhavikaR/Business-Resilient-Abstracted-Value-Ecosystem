"""Tests for feedback widget factories."""

from __future__ import annotations

from textual.widgets import ProgressBar

from brave_tui_sdk.app.feedback_widgets import FeedbackWidgetFactory
from brave_tui_sdk.parser.ui_node import UINode


def _progress_node(attrs: dict[str, str]) -> UINode:
    return UINode(tag="progress", attrs=attrs)


def test_progress_without_total_is_determinate_bar_out_of_100() -> None:
    widget = FeedbackWidgetFactory.build_progress_widget(_progress_node({"value": "40"}))

    assert isinstance(widget, ProgressBar)
    assert widget.total == 100.0
    assert widget.progress == 40.0
    assert widget.percentage == 0.4
    assert widget.show_bar is True


def test_progress_with_explicit_total_uses_it() -> None:
    widget = FeedbackWidgetFactory.build_progress_widget(_progress_node({"total": "200", "value": "50"}))

    assert widget.total == 200.0
    assert widget.percentage == 0.25


def test_progress_respects_hidden_percentage_and_eta() -> None:
    widget = FeedbackWidgetFactory.build_progress_widget(
        _progress_node({"value": "10", "show-percentage": "false", "show-eta": "off"})
    )

    assert widget.show_percentage is False
    assert widget.show_eta is False
