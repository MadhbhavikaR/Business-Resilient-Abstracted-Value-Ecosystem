"""Shared helpers for popup/screen feedback and status text updates."""

from __future__ import annotations

from textual.widget import Widget
from textual.widgets import Static


class StaticTextFeedbackUpdater:
    """Updates one static text widget in a consistent way."""

    @staticmethod
    def update_static_text(owner: Widget, target_id: str, text: str) -> None:
        """Set the text of a ``Static`` widget found by id under an owner.

        Args:
            owner: Widget whose subtree is searched for the target.
            target_id: DOM id of the ``Static`` widget to update, without the
                leading ``#``.
            text: New text content. It is converted to ``str`` before use.

        Raises:
            textual.css.query.NoMatches: If no ``Static`` widget with the id
                exists under ``owner``.

        """
        owner.query_one(f"#{target_id}", Static).update(str(text))


update_static_text = StaticTextFeedbackUpdater.update_static_text
