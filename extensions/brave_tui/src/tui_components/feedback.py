"""Shared helpers for popup/screen feedback and status text updates."""

from __future__ import annotations

from textual.widget import Widget
from textual.widgets import Static


class StaticTextFeedbackUpdater:
    """Updates one static text widget in a consistent way."""

    @staticmethod
    def update_static_text(owner: Widget, target_id: str, text: str) -> None:
        """Update one ``Static`` widget by id using consistent string coercion."""
        owner.query_one(f"#{target_id}", Static).update(str(text))


update_static_text = StaticTextFeedbackUpdater.update_static_text
