"""Reads Mermaid source from a file."""

from __future__ import annotations

from pathlib import Path

from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory


class CanvasInputReader:
    """Load Mermaid text. Errors use the INPUT category."""

    @staticmethod
    def read(path: str, encoding: str) -> str:
        """Return the Mermaid text from a file.

        Args:
            path: File to read.
            encoding: Text encoding of the file.

        Returns:
            The decoded source text.

        Raises:
            CanvasError: The file is missing, unreadable, or not decodable.

        """
        try:
            data = Path(path).read_bytes()
        except OSError as error:
            raise CanvasError(
                CanvasErrorCategory.INPUT,
                f"Cannot read {path}: {error.strerror or error}.",
                fix="Pass the path of an existing, readable Mermaid file.",
            ) from error
        try:
            return data.decode(encoding)
        except (UnicodeDecodeError, LookupError) as error:
            raise CanvasError(
                CanvasErrorCategory.INPUT,
                f"Cannot decode {path} as {encoding}.",
                fix="Save the file as UTF-8, or pass a valid --encoding name.",
            ) from error
