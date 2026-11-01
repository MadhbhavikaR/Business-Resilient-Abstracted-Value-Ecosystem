"""Utilities for predictable single-line shell text composition."""

from __future__ import annotations


class TextLayoutComposer:
    """Builds width-bounded left/center/right status lines."""

    @staticmethod
    def trim_for_width(value: str, width: int) -> str:
        """Trim text to width using ASCII ellipsis fallback when needed."""
        if width <= 0:
            return ""
        text = " ".join(str(value).strip().split())
        if len(text) <= width:
            return text
        if width <= 3:
            return text[:width]
        return f"{text[: width - 3]}..."

    @classmethod
    def compose_triplet(cls, left: str, center: str, right: str, width: int) -> str:
        """Compose a left/center/right aligned line without overlap."""
        if width <= 0:
            return ""

        left_part = cls.trim_for_width(left, width)
        right_part = cls.trim_for_width(right, width)
        center_part = cls.trim_for_width(center, width)

        while len(left_part) + len(right_part) + 2 > width:
            if len(right_part) >= len(left_part):
                right_part = cls.trim_for_width(right_part, max(0, len(right_part) - 1))
            else:
                left_part = cls.trim_for_width(left_part, max(0, len(left_part) - 1))

        canvas = [" "] * width

        for index, char in enumerate(left_part):
            canvas[index] = char

        right_start = width - len(right_part)
        for offset, char in enumerate(right_part):
            canvas[right_start + offset] = char

        center_start = max(len(left_part) + 1, (width - len(center_part)) // 2)
        center_end_limit = right_start - 1
        if center_start + len(center_part) - 1 > center_end_limit:
            center_start = max(
                len(left_part) + 1,
                center_end_limit - len(center_part) + 1,
            )

        center_fits = (
            center_start >= len(left_part) + 1
            and center_start + len(center_part) - 1 <= center_end_limit
        )
        if center_fits:
            for offset, char in enumerate(center_part):
                canvas[center_start + offset] = char

        return "".join(canvas)


trim_for_width = TextLayoutComposer.trim_for_width
compose_triplet = TextLayoutComposer.compose_triplet
