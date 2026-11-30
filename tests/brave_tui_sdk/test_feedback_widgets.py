"""Tests for feedback widget factories."""

from __future__ import annotations

from textual.widgets import ProgressBar

from brave_tui_sdk.app.feedback_widgets import FeedbackWidgetFactory
from brave_tui_sdk.parser.ui_node import UINode
import pytest


def _progress_node(attrs: dict[str, str]) -> UINode:
    return UINode(tag="progress", attrs=attrs)


def _alert_node(attrs: dict[str, str]) -> UINode:
    return UINode(tag="alert", attrs=attrs, children=["Sync delayed"])


def test_alert_defaults_to_info_severity() -> None:
    widget = FeedbackWidgetFactory.build_alert_widget(_alert_node({}))

    assert widget.has_class("-severity-info")


def test_alert_applies_severity_class() -> None:
    widget = FeedbackWidgetFactory.build_alert_widget(_alert_node({"severity": "Warning"}))

    assert widget.has_class("-severity-warning")
    assert not widget.has_class("-severity-info")


def test_alert_rejects_unknown_severity() -> None:
    with pytest.raises(ValueError, match="severity 'loud' is invalid"):
        FeedbackWidgetFactory.build_alert_widget(_alert_node({"severity": "loud"}))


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
