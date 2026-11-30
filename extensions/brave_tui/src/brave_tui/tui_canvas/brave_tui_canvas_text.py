"""Text sanitizing and terminal cell measurement for canvas labels."""

from __future__ import annotations

import re
import unicodedata

from rich.cells import cell_len

_BREAK_TAG = re.compile(r"<\s*br\s*/?\s*>", re.IGNORECASE)
_HTML_TAG = re.compile(r"<[^>]*>")


class CanvasText:
    """Helpers that clean label text and measure it in terminal cells.

    The class holds no state. Its methods are static.
    """

    @staticmethod
    def sanitize(text: str) -> str:
        """Return label text that is safe to draw.

        ``<br>`` tags become line breaks. Other HTML tags are removed. Control
        characters, including ESC, are removed. Tabs become spaces.

        Args:
            text: Raw label text from the Mermaid source or the API.

        """
        text = _BREAK_TAG.sub("\n", text)
        text = _HTML_TAG.sub("", text)
        text = text.replace("\t", " ")
        kept: list[str] = []
        for char in text:
            if char == "\n":
                kept.append(char)
            elif unicodedata.category(char).startswith("C"):
                continue
            else:
                kept.append(char)
        lines = [line.strip() for line in "".join(kept).split("\n")]
        return "\n".join(line for line in lines if line)

    @staticmethod
    def width(text: str) -> int:
        """Return the number of terminal cells that ``text`` occupies.

        East Asian wide characters count as two cells.

        Args:
            text: Text to measure. It must not contain line breaks.

        """
        return cell_len(text)

    @staticmethod
    def truncate(text: str, max_cells: int) -> str:
        """Return ``text`` cut to at most ``max_cells`` cells, ending with an ellipsis.

        Args:
            text: Text to cut.
            max_cells: Largest allowed width. It must be at least 1.

        Raises:
            ValueError: ``max_cells`` is below 1.

        """
        if max_cells < 1:
            raise ValueError("max_cells must be at least 1. fix: pass a width of 1 or more.")
        if cell_len(text) <= max_cells:
            return text
        kept = ""
        for char in text:
            if cell_len(kept + char) + 1 > max_cells:
                break
            kept += char
        return kept + "…"

    @staticmethod
    def wrap(text: str, max_cells: int) -> list[str]:
        """Split text into lines of at most ``max_cells`` cells each.

        Words stay whole when they fit. Longer words are cut.

        Args:
            text: Text to wrap. Existing line breaks are kept.
            max_cells: Largest allowed line width. It must be at least 1.

        Raises:
            ValueError: ``max_cells`` is below 1.

        """
        if max_cells < 1:
            raise ValueError("max_cells must be at least 1. fix: pass a width of 1 or more.")
        out: list[str] = []
        for paragraph in text.split("\n"):
            current = ""
            for word in paragraph.split(" "):
                while cell_len(word) > max_cells:
                    if current:
                        out.append(current)
                        current = ""
                    head = CanvasText._take(word, max_cells)
                    out.append(head)
                    word = word[len(head) :]
                candidate = word if not current else f"{current} {word}"
                if cell_len(candidate) <= max_cells:
                    current = candidate
                else:
                    out.append(current)
                    current = word
            out.append(current)
        return out

    @staticmethod
    def _take(word: str, max_cells: int) -> str:
        """Return the longest prefix of ``word`` that fits in ``max_cells``."""
        head = ""
        for char in word:
            if cell_len(head + char) > max_cells:
                break
            head += char
        return head or word[:1]
