"""Error raised by the canvas parser, layout, renderer, and input reader."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory


class CanvasError(Exception):
    """Failure with a category, a location, and a fix line.

    Attributes:
        category: Failure category. It sets the exit status.
        message: Human-readable description of the failure.
        line: One-based source line, or None when the failure has no location.
        column: One-based source column, or None when unknown.
        fix: Suggested correction, or an empty string when none applies.

    """

    def __init__(
        self,
        category: CanvasErrorCategory,
        message: str,
        *,
        line: int | None = None,
        column: int | None = None,
        fix: str = "",
        excerpt: str = "",
    ) -> None:
        """Store the failure details and build the message text."""
        self.category = category
        self.message = message
        self.line = line
        self.column = column
        self.fix = fix
        self.excerpt = excerpt
        super().__init__(self.format())

    @property
    def exit_code(self) -> int:
        """Return the exit status for this failure."""
        return self.category.exit_code

    def format(self) -> str:
        """Return the multi-line text shown to the user."""
        location = ""
        if self.line is not None:
            location = f" at line {self.line}"
            if self.column is not None:
                location += f", column {self.column}"
        text = f"{self.category.label}: {self.message}{location}"
        if self.excerpt:
            text += f"\n  {self.excerpt}"
        if self.fix:
            text += f"\nfix: {self.fix}"
        return text
