"""Shared breadcrumb navigation display for TUI page screens."""

from __future__ import annotations

from textual.events import Click
from textual.widgets import Static

from brave_tui_sdk.breadcrumb_state import BreadcrumbState
from tui_breadcrumbs.breadcrumb_segment_selected import BreadcrumbSegmentSelected


class Breadcrumb(Static):
    """Displays a ' > '-joined trail of navigation segments.

    Args:
        *segments: Navigation labels rendered left to right.
        expand: Expand content if required to fill container.
        shrink: Shrink content if required to fit the container.
        name: Widget name for class-based queries.
        id: Unique widget identifier used by CSS selectors and queries.
        classes: Space separated list of style classes.
    """

    SEPARATOR = " > "

    def __init__(
        self,
        *segments: str,
        state: BreadcrumbState | None = None,
        expand: bool = False,
        shrink: bool = False,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(
            "",
            expand=expand,
            shrink=shrink,
            markup=False,
            name=name,
            id=id,
            classes=classes,
        )
        self._segments: tuple[str, ...] = ()
        self._segment_bounds: list[tuple[int, int]] = []
        self._state: BreadcrumbState | None = None
        if state is not None:
            if segments:
                raise ValueError("Provide either segments or state, not both.")
            self.bind_state(state)
        else:
            self.set_segments(*segments)

    @property
    def segments(self) -> tuple[str, ...]:
        """The navigation labels currently displayed."""
        return self._segments

    def set_segments(self, *segments: str) -> None:
        """Replace the displayed trail with the given segments."""
        self._segments = tuple(str(segment).strip() for segment in segments if str(segment).strip())
        self._segment_bounds = self._compute_segment_bounds(self._segments)
        self.update(self.SEPARATOR.join(str(segment) for segment in self._segments))
        self._state = None

    def bind_state(self, state: BreadcrumbState) -> None:
        """Bind SDK breadcrumb state and render its active segments."""
        self._state = state
        self.sync_from_state()

    def sync_from_state(self) -> None:
        """Refresh the rendered trail from currently bound breadcrumb state."""
        if self._state is None:
            return
        self._segments = tuple(self._state.segments)
        self._segment_bounds = self._compute_segment_bounds(self._segments)
        self.update(self.SEPARATOR.join(self._segments))

    def on_click(self, event: Click) -> None:
        if not self._segments:
            return

        x_candidates = [int(event.x)]
        if hasattr(self, "region"):
            x_candidates.append(int(event.x - self.region.x))

        index = None
        for local_x in x_candidates:
            index = self._segment_index_for_x(local_x)
            if index is not None:
                break
        if index is None:
            return

        label = self._segments[index]
        payload = None
        if self._state is not None:
            try:
                payload = self._state.payload_for(index)
            except IndexError:
                payload = None
        self.post_message(
            BreadcrumbSegmentSelected(
                self.id,
                index,
                label,
                payload=payload,
                segments=self._segments,
            )
        )

    def _compute_segment_bounds(self, segments: tuple[str, ...]) -> list[tuple[int, int]]:
        bounds: list[tuple[int, int]] = []
        cursor = 0
        for index, segment in enumerate(segments):
            text = str(segment)
            start = cursor
            end = start + len(text)
            bounds.append((start, end))
            cursor = end
            if index < len(segments) - 1:
                cursor += len(self.SEPARATOR)
        return bounds

    def _segment_index_for_x(self, local_x: int) -> int | None:
        for index, (start, end) in enumerate(self._segment_bounds):
            if start <= local_x < end:
                return index
        return None
