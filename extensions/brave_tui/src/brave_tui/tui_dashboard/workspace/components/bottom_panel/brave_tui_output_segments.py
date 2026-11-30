"""Splits bottom panel output into terminal text and fenced blocks for rich rendering.

Output without fences renders as ANSI text. A fenced block with the
``markdown`` or ``md`` tag renders as Markdown. A fenced block with any other
tag renders with syntax highlighting. A fence with no tag, or with a shell tag
such as ``ansi`` or ``sh``, renders as ANSI text. An unclosed fence is text.
A fence is three or more backticks. A closing fence is at least as long as the
opening fence, so a longer fence can hold shorter fences as content.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from rich.console import Group, RenderableType
from rich.markdown import Markdown
from rich.syntax import Syntax
from rich.text import Text

FENCE = "```"
MIN_FENCE_LENGTH = len(FENCE)
MARKDOWN_TAGS = frozenset({"markdown", "md"})
ANSI_TAGS = frozenset({"", "ansi", "text", "txt", "shell", "sh", "bash", "console", "terminal"})
SYNTAX_THEME = "ansi_dark"

SegmentKind = Literal["text", "markdown", "code"]


@dataclass(frozen=True)
class OutputSegment:
    """One piece of output. ``language`` is set only for ``code`` segments."""

    kind: SegmentKind
    content: str
    language: str = ""


def split_segments(body: str) -> list[OutputSegment]:
    """Returns the body as ordered segments. Fences are removed from the content."""
    segments: list[OutputSegment] = []
    pending: list[str] = []
    lines = body.splitlines()
    index = 0
    while index < len(lines):
        length = _opening_length(lines[index])
        close = _closing_fence(lines, index, length) if length else None
        if close is None:
            pending.append(lines[index])
            index += 1
            continue
        _flush_text(segments, pending)
        tag = lines[index].strip()[length:].strip().lower()
        segments.append(_fenced_segment(tag, "\n".join(lines[index + 1 : close])))
        index = close + 1
    _flush_text(segments, pending)
    return segments


def render_body(body: str) -> list[RenderableType]:
    """Returns Rich renderables for the body, in order."""
    return [_render(segment) for segment in split_segments(body)]


def _opening_length(line: str) -> int:
    """Returns the fence length when ``line`` opens a fence, otherwise 0."""
    stripped = line.strip()
    length = len(stripped) - len(stripped.lstrip("`"))
    return length if length >= MIN_FENCE_LENGTH else 0


def _closing_fence(lines: list[str], opening: int, length: int) -> int | None:
    for index in range(opening + 1, len(lines)):
        stripped = lines[index].strip()
        if len(stripped) >= length and stripped == "`" * len(stripped):
            return index
    return None


def _flush_text(segments: list[OutputSegment], pending: list[str]) -> None:
    if pending:
        segments.append(OutputSegment(kind="text", content="\n".join(pending)))
        pending.clear()


def _fenced_segment(tag: str, content: str) -> OutputSegment:
    if tag in MARKDOWN_TAGS:
        return OutputSegment(kind="markdown", content=content)
    if tag in ANSI_TAGS:
        return OutputSegment(kind="text", content=content)
    return OutputSegment(kind="code", content=content, language=tag)


def _render(segment: OutputSegment) -> RenderableType:
    if segment.kind == "markdown":
        return Markdown(segment.content)
    if segment.kind == "code":
        return Syntax(
            segment.content,
            segment.language,
            theme=SYNTAX_THEME,
            word_wrap=True,
            background_color="default",
        )
    return Group(*(Text.from_ansi(line) for line in segment.content.splitlines()))
