"""Text sanitizing and terminal cell measurement for canvas labels."""

from __future__ import annotations

import re
import unicodedata

from rich.cells import cell_len

_BREAK_TAG = re.compile(r"<\s*br\s*/?\s*>", re.IGNORECASE)
_HTML_TAG = re.compile(r"<[^>]*>")
_ANSI_ESCAPE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\\\))")
_SENSITIVE_ASSIGNMENT = re.compile(
    r"""(?i)\b(password|passphrase|secret|token|api[_-]?key|credential)\b(\s*[:=]\s*)(?:"[^"]*"|'[^']*'|[^\s,;]+)"""
)
_IDENTIFIER_SEPARATORS = frozenset("._/:-")


class CanvasText:
    """Helpers that clean label text and measure it in terminal cells.

    The class holds no state. Its methods are static.
    """

    @staticmethod
    def sanitize(text: str) -> str:
        """Return label text that is safe to draw.

        ``<br>`` tags become line breaks. Other HTML tags are removed. Control
        characters, including ESC, are removed. Tabs become spaces. Keep the
        zero-width joiner so joined emoji retain their terminal presentation.
        """
        text = _ANSI_ESCAPE.sub("", text)
        text = _BREAK_TAG.sub("\n", text)
        text = _HTML_TAG.sub("", text)
        text = _SENSITIVE_ASSIGNMENT.sub(r"\1\2[redacted]", text)
        text = text.replace("\t", " ")
        kept: list[str] = []
        for char in text:
            if char == "\n" or char == "\u200d":
                kept.append(char)
            elif unicodedata.category(char).startswith("C"):
                continue
            else:
                kept.append(char)
        lines = [line.strip() for line in "".join(kept).split("\n")]
        return "\n".join(line for line in lines if line)

    @staticmethod
    def width(text: str) -> int:
        """Return the number of terminal cells that ``text`` occupies."""
        return cell_len(text)

    @staticmethod
    def truncate(text: str, max_cells: int) -> str:
        """Cut text to at most ``max_cells`` cells, ending with an ellipsis."""
        if max_cells < 1:
            raise ValueError("max_cells must be at least 1. fix: pass a width of 1 or more.")
        if cell_len(text) <= max_cells:
            return text
        kept = ""
        for cluster in CanvasText._clusters(text):
            if cell_len(kept + cluster) + 1 > max_cells:
                break
            kept += cluster
        return kept + "…"

    @staticmethod
    def wrap(text: str, max_cells: int) -> list[str]:
        """Wrap at words, identifier boundaries, then terminal-cell boundaries.

        Existing line breaks stay in place. Long identifiers prefer breaks after
        punctuation and at camelCase/acronym boundaries before hard splitting.
        """
        if max_cells < 1:
            raise ValueError("max_cells must be at least 1. fix: pass a width of 1 or more.")
        out: list[str] = []
        for paragraph in text.split("\n"):
            current = ""
            for word in paragraph.split(" "):
                pieces = CanvasText._split_long_word(word, max_cells)
                if len(pieces) > 1:
                    if current:
                        out.append(current)
                        current = ""
                    out.extend(pieces[:-1])
                    word = pieces[-1]
                candidate = word if not current else f"{current} {word}"
                if cell_len(candidate) <= max_cells:
                    current = candidate
                else:
                    if current:
                        out.append(current)
                    current = word
            out.append(current)
        return out

    @staticmethod
    def _split_long_word(word: str, max_cells: int) -> list[str]:
        """Split a long token at useful identifier boundaries where possible."""
        clusters = CanvasText._clusters(word)
        if cell_len(word) <= max_cells:
            return [word]
        boundaries: set[int] = set()
        for index, cluster in enumerate(clusters):
            if cluster[-1] in _IDENTIFIER_SEPARATORS:
                boundaries.add(index + 1)
            if index + 1 >= len(clusters):
                continue
            current = cluster[-1]
            following = clusters[index + 1][0]
            if following.isupper() and (current.islower() or current.isdigit()):
                boundaries.add(index + 1)
            elif (
                current.isupper()
                and following.isupper()
                and index + 2 < len(clusters)
                and clusters[index + 2][0].islower()
            ):
                boundaries.add(index + 1)

        pieces: list[str] = []
        start = 0
        while start < len(clusters):
            end = start
            while end < len(clusters) and cell_len("".join(clusters[start : end + 1])) <= max_cells:
                end += 1
            if end == start:
                end += 1
            preferred = [point for point in boundaries if start < point <= end]
            stop = max(preferred) if preferred else end
            pieces.append("".join(clusters[start:stop]))
            start = stop
        return pieces

    @staticmethod
    def _clusters(text: str) -> list[str]:
        """Group combining marks and joined emoji into indivisible text units."""
        clusters: list[str] = []
        current = ""
        join_next = False
        regional_count = 0
        for char in text:
            code = ord(char)
            is_regional = 0x1F1E6 <= code <= 0x1F1FF
            is_modifier = 0x1F3FB <= code <= 0x1F3FF
            is_variation = 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF
            if not current:
                current = char
            elif (
                unicodedata.combining(char)
                or is_variation
                or is_modifier
                or char == "\u200d"
                or join_next
                or (is_regional and regional_count == 1)
            ):
                current += char
            else:
                clusters.append(current)
                current = char
            join_next = char == "\u200d"
            regional_count = regional_count + 1 if is_regional else 0
        if current:
            clusters.append(current)
        return clusters
