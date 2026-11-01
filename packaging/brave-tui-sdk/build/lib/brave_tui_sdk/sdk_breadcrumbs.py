"""SDK namespace for breadcrumb navigation helpers."""

from __future__ import annotations

from brave_tui_sdk.breadcrumb_state import BreadcrumbState


class TuiSdkBreadcrumbs:
    """Convenience methods for building breadcrumb state."""

    def create(self, *segments: str, payload: object | None = None) -> BreadcrumbState:
        """Create breadcrumb state from one or more segments."""
        return BreadcrumbState(*segments, payload=payload)

    def push(self, state: BreadcrumbState, segment: str, payload: object | None = None) -> None:
        """Append one segment to existing breadcrumb state."""
        state.push(segment, payload=payload)

    def back(self, state: BreadcrumbState) -> object | None:
        """Move one step backward and return the active payload."""
        return state.back()

    def jump_to(self, state: BreadcrumbState, index: int) -> object | None:
        """Jump to a breadcrumb index and return that segment payload."""
        return state.jump_to(index)

    def payload_for(self, state: BreadcrumbState, index: int) -> object | None:
        """Return payload for a segment index without changing active breadcrumb."""
        return state.payload_for(index)

    def segments(self, state: BreadcrumbState) -> tuple[str, ...]:
        """Return breadcrumb labels from root to current segment."""
        return state.segments
