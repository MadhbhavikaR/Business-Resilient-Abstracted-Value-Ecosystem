"""Message that a diagram canvas posts when the user picks a region."""

from __future__ import annotations

from textual.message import Message


class DiagramCanvasNodeChanged(Message):
    """Region picked by a click or by a key.

    Attributes:
        key: Key of the region that the user picked.
        activated: True when the user activated it. False when the user only selected it.

    """

    def __init__(self, key: str, activated: bool = False) -> None:
        """Store the picked region.

        Args:
            key: Key of the picked region.
            activated: True when the user activated the region.

        """
        super().__init__()
        self.key = key
        self.activated = activated
