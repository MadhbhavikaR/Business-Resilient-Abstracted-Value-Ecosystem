"""Message emitted when a breadcrumb segment is clicked."""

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
        super().__init__()
        self.breadcrumb_id = breadcrumb_id
        self.index = int(index)
        self.label = label
        self.payload = payload
        self.segments = tuple(segments or ())
