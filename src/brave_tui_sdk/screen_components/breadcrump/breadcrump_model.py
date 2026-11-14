"""Message contract for breadcrumb segment selection."""

from __future__ import annotations

from textual.message import Message


class BreadcrumbSegmentSelected(Message):
    """Carries clicked breadcrumb segment identity and index."""

    bubble = True

    def __init__(
        self,
        breadcrumb_id: str | None,
        index: int,
        label: str,
        *,
        payload: object | None = None,
        segments: tuple[str, ...] | None = None,
    ) -> None:
        """Initialize the segment-selection message.

        Args:
            breadcrumb_id: Identifier of the breadcrumb that posted the message,
                or ``None`` when the breadcrumb has no id.
            index: Zero-based position of the clicked segment.
            label: Text of the clicked segment.
            payload: Optional application data bound to the segment through the
                breadcrumb state. Defaults to ``None``.
            segments: Full trail of segment labels at the time of the click.
                Defaults to an empty tuple.

        """
        super().__init__()
        self.breadcrumb_id = breadcrumb_id
        self.index = int(index)
        self.label = label
        self.payload = payload
        self.segments = tuple(segments or ())
