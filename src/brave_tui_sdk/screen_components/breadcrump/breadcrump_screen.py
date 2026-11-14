"""Shared breadcrumb navigation display for page screens."""

from __future__ import annotations

from textual.events import Click
from textual.widgets import Static

from brave_tui_sdk.breadcrumb_state import BreadcrumbState
from brave_tui_sdk.screen_components.breadcrump.breadcrump_model import BreadcrumbSegmentSelected


class Breadcrumb(Static):
    """Displays a ' > '-joined trail of navigation segments."""

    SEPARATOR = " > "

    def __init__(
        self,
        *segments: str,
        state: BreadcrumbState | None = None,
        expand: bool = False,
        shrink: bool = False,
        name: str | None = None,
        widget_id: str | None = None,
        classes: str | None = None,
    ) -> None:
        """Create a breadcrumb widget from segments or a bound state.

        Args:
            *segments: Initial navigation labels. Ignored blank labels are
                dropped. Must not be combined with ``state``.
            state: Optional breadcrumb state to bind. When given, the trail is
                read from the state and ``segments`` must be empty.
            expand: Whether the widget expands to fill available width.
            shrink: Whether the widget shrinks to fit its container.
            name: Optional widget name.
            widget_id: Optional widget DOM identifier.
            classes: Optional space-separated CSS class names.

        Raises:
            ValueError: If both ``segments`` and ``state`` are provided.

        """
        super().__init__(
            "",
            expand=expand,
            shrink=shrink,
            markup=False,
            name=name,
            id=widget_id,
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
        """Return the current navigation labels.

        Returns:
            Tuple of the non-blank segment labels currently displayed.

        """
        return self._segments

    def set_segments(self, *segments: str) -> None:
        """Replace the displayed trail with the given segments.

        Blank segments are removed. Any bound state is unbound.

        Args:
            *segments: Navigation labels, in display order.

        """
        self._segments = tuple(str(segment).strip() for segment in segments if str(segment).strip())
        self._segment_bounds = self._compute_segment_bounds(self._segments)
        self.update(self.SEPARATOR.join(str(segment) for segment in self._segments))
        self._state = None

    def bind_state(self, state: BreadcrumbState) -> None:
        """Bind the breadcrumb to a state object and render its trail.

        Args:
            state: Breadcrumb state that supplies the segments and payloads.

        """
        self._state = state
        self.sync_from_state()

    def sync_from_state(self) -> None:
        """Refresh the displayed trail from the bound state.

        Does nothing when no state is bound.
        """
        if self._state is None:
            return
        self._segments = tuple(self._state.segments)
        self._segment_bounds = self._compute_segment_bounds(self._segments)
        self.update(self.SEPARATOR.join(self._segments))

    def on_click(self, event: Click) -> None:
        """Post a segment-selected message for the clicked segment.

        Clicks outside any segment are ignored. The click position is checked
        against both the widget and the region offset to find the segment.

        Args:
            event: Mouse click event delivered by Textual.

        """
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
