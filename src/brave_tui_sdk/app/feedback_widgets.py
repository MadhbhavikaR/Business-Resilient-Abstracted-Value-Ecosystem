"""Feedback and visualization widgets for markup rendering."""

from __future__ import annotations

import json
import textwrap

from textual.widgets import LoadingIndicator, Log, Markdown, ProgressBar, Sparkline, Static

from brave_tui_sdk.app.feedback_message_widget import FeedbackMessageWidget
from brave_tui_sdk.parser.ui_node import UINode


class FeedbackWidgetFactory:
    """Builds feedback and visualization widgets from markup nodes."""

    _FALSEY = {"0", "false", "off"}
    _TRUTHY = {"1", "true", "yes", "on"}
    _SEVERITIES = frozenset({"info", "success", "warning", "error"})
    _SEVERITY_ALIASES = {"warn": "warning"}
    _DEFAULT_SEVERITY = "info"
    # Without an explicit total, value is read as a percentage of 100.
    _DEFAULT_PROGRESS_TOTAL = 100.0

    @classmethod
    def build_progress_widget(cls, node: UINode) -> ProgressBar:
        """Build a native progress bar from markup attributes."""
        total_raw = node.attrs.get("total", "").strip()
        total = float(total_raw) if total_raw else cls._DEFAULT_PROGRESS_TOTAL
        widget = ProgressBar(
            total=total,
            show_bar=True,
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
    def build_alert_widget(cls, node: UINode) -> FeedbackMessageWidget:
        """Build a framed alert block coloured by its ``severity`` attribute.

        Raises:
            ValueError: If ``severity`` is not one of info, success, warning, or error.

        """
        severity = node.attrs.get("severity", cls._DEFAULT_SEVERITY).strip().lower()
        severity = cls._SEVERITY_ALIASES.get(severity, severity)
        if severity not in cls._SEVERITIES:
            allowed = ", ".join(sorted(cls._SEVERITIES | set(cls._SEVERITY_ALIASES)))
            raise ValueError(f"<{node.tag}> severity {severity!r} is invalid. Use one of: {allowed}.")
        widget = FeedbackMessageWidget(cls._node_text(node))
        widget.add_class(f"-severity-{severity}")
        return widget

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
            except (TypeError, ValueError):
                tokens = [token.strip() for token in data_attr.split(",") if token.strip()]
                values = [float(token) for token in tokens]
        return Sparkline(data=values)

    @classmethod
    def build_markdown_widget(cls, node: UINode) -> Markdown:
        """Build a markdown view from the ``text`` attribute or child text.

        Child text is dedented so indented markup source renders as Markdown.
        """
        text_attr = node.attrs.get("text")
        if text_attr is not None:
            source = text_attr
        else:
            source = textwrap.dedent("".join(part for part in node.children if isinstance(part, str)))
        return Markdown(source.strip())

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
build_markdown_widget = FeedbackWidgetFactory.build_markdown_widget
