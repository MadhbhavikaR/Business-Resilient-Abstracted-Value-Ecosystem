"""Framed message block whose colour follows its severity."""

from __future__ import annotations

from textual.widgets import Static


class FeedbackMessageWidget(Static):
    """Render a framed message. The ``-severity-<name>`` class sets the colour."""

    DEFAULT_CSS = """
    FeedbackMessageWidget {
        width: 1fr;
        height: auto;
        padding: 0 1;
        border: round $primary;
        color: $primary;
        text-style: bold;
    }
    FeedbackMessageWidget.-severity-info {
        border: round $primary;
        color: $primary;
    }
    FeedbackMessageWidget.-severity-success {
        border: round $success;
        color: $success;
    }
    FeedbackMessageWidget.-severity-warning {
        border: round $warning;
        color: $warning;
    }
    FeedbackMessageWidget.-severity-error {
        border: round $error;
        color: $error;
    }
    """
