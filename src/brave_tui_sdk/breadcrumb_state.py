"""Shared breadcrumb trail and navigation state contracts for TUI SDK."""

from __future__ import annotations


class BreadcrumbState:
    """Tracks breadcrumb segments and payload snapshots for navigation."""

    def __init__(self, *segments: str, payload: object | None = None) -> None:
        """Create a breadcrumb trail.

        Args:
            segments: Ordered breadcrumb labels from root to current node.
            payload: Optional payload for the current node.

        Raises:
            ValueError: If no non-empty segments are provided.

        """
        cleaned = tuple(str(segment).strip() for segment in segments if str(segment).strip())
        if not cleaned:
            raise ValueError("at least one breadcrumb segment is required")

        self._stack: list[tuple[str, object | None]] = [(segment, None) for segment in cleaned]
        self._stack[-1] = (self._stack[-1][0], payload)

    @property
    def segments(self) -> tuple[str, ...]:
        """Current breadcrumb labels from root to current node."""
        return tuple(label for label, _payload in self._stack)

    @property
    def can_go_back(self) -> bool:
        """Whether there is a previous breadcrumb node to navigate back to."""
        return len(self._stack) > 1

    @property
    def current_payload(self) -> object | None:
        """Payload for the current breadcrumb node."""
        return self._stack[-1][1]

    def payload_for(self, index: int) -> object | None:
        """Return payload for a breadcrumb index without mutating navigation state."""
        if index < 0 or index >= len(self._stack):
            raise IndexError("breadcrumb index out of range")
        return self._stack[index][1]

    def set_current_payload(self, payload: object | None) -> None:
        """Replace payload for the current breadcrumb node."""
        label, _previous = self._stack[-1]
        self._stack[-1] = (label, payload)

    def push(self, segment: str, payload: object | None = None) -> None:
        """Append a new breadcrumb segment and optional payload."""
        cleaned = str(segment).strip()
        if not cleaned:
            raise ValueError("breadcrumb segment cannot be empty")
        self._stack.append((cleaned, payload))

    def back(self) -> object | None:
        """Navigate back one segment and return the new current payload."""
        if not self.can_go_back:
            return self.current_payload
        self._stack.pop()
        return self.current_payload

    def jump_to(self, index: int) -> object | None:
        """Jump to a breadcrumb segment by index and return current payload."""
        if index < 0 or index >= len(self._stack):
            raise IndexError("breadcrumb index out of range")
        self._stack = self._stack[: index + 1]
        return self.current_payload
