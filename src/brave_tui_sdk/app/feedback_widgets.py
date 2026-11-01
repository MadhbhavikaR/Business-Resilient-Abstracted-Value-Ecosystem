"""Feedback and visualization widgets for markup rendering."""

from __future__ import annotations

import json

from textual.widgets import LoadingIndicator, Log, ProgressBar, Sparkline, Static

from brave_tui_sdk.parser.ui_node import UINode


class FeedbackWidgetFactory:
    """Builds feedback and visualization widgets from markup nodes."""

    _FALSEY = {"0", "false", "off"}
    _TRUTHY = {"1", "true", "yes", "on"}

    @classmethod
    def build_progress_widget(cls, node: UINode) -> ProgressBar:
        """Build a native progress bar from markup attributes."""
        total_raw = node.attrs.get("total", "").strip()
        total = float(total_raw) if total_raw else None
        widget = ProgressBar(
            total=total,
            show_percentage=not cls._is_falsey(node.attrs.get("show-percentage")),
            show_eta=not cls._is_falsey(node.attrs.get("show-eta")),
        )
        value_raw = node.attrs.get("value", "").strip()
        if value_raw:
            widget.update(progress=float(value_raw))
        return widget

    @staticmethod
    def build_spinner_widget(node: UINode) -> LoadingIndicator:
        """Build a native loading spinner."""
        del node
        return LoadingIndicator()

    @classmethod
    def build_badge_widget(cls, node: UINode) -> Static:
        """Build a compact status badge."""
        return Static(cls._node_text(node))

    @classmethod
    def build_alert_widget(cls, node: UINode) -> Static:
        """Build an alert block."""
        return Static(cls._node_text(node))

    @classmethod
    def build_log_viewer_widget(cls, node: UINode) -> Log:
        """Build a read-only log view from child lines."""
        widget = Log(
            highlight=cls._is_truthy(node.attrs.get("highlight")),
            auto_scroll=not cls._is_falsey(node.attrs.get("auto-scroll")),
        )
        for child in node.children:
            if isinstance(child, UINode):
                if child.tag != "line":
                    continue
                text = "".join(part for part in child.children if isinstance(part, str)).strip()
                widget.write_line(text)
            else:
                text = child.strip()
                if text:
                    widget.write_line(text)
        return widget

    @staticmethod
    def build_sparkline_widget(node: UINode) -> Sparkline:
        """Build a sparkline from JSON/CSV numeric inputs."""
        data_attr = node.attrs.get("data", "").strip()
        values: list[float] = []
        if data_attr:
            try:
                parsed = json.loads(data_attr)
                if isinstance(parsed, list):
                    values = [float(item) for item in parsed]
            except Exception:  # noqa: BLE001
                tokens = [token.strip() for token in data_attr.split(",") if token.strip()]
                values = [float(token) for token in tokens]
        return Sparkline(data=values)

    @staticmethod
    def _node_text(node: UINode) -> str:
        return (
            node.attrs.get("text", "").strip()
            or "".join(part for part in node.children if isinstance(part, str)).strip()
        )

    @classmethod
    def _is_falsey(cls, value: str | None) -> bool:
        return (value or "").strip().lower() in cls._FALSEY

    @classmethod
    def _is_truthy(cls, value: str | None) -> bool:
        return (value or "").strip().lower() in cls._TRUTHY


build_progress_widget = FeedbackWidgetFactory.build_progress_widget
build_spinner_widget = FeedbackWidgetFactory.build_spinner_widget
build_badge_widget = FeedbackWidgetFactory.build_badge_widget
build_alert_widget = FeedbackWidgetFactory.build_alert_widget
build_log_viewer_widget = FeedbackWidgetFactory.build_log_viewer_widget
build_sparkline_widget = FeedbackWidgetFactory.build_sparkline_widget
