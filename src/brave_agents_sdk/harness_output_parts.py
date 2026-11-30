"""Ordered output of one harness run, composed into one bottom panel body."""

from __future__ import annotations

import re

ANSWER = "answer"
THINKING = "thinking"
TOOL = "tool"
MIN_FENCE_LENGTH = 3


class HarnessOutputParts:
    """Keeps answer, thinking, and tool text apart.

    Answer text becomes markdown in the body. Thinking and tool text go to
    their own sections, so the panel can fold them.
    """

    def __init__(self) -> None:
        self._parts: list[tuple[str, str]] = []

    def add_answer(self, text: str) -> None:
        self._append(ANSWER, text)

    def add_thinking(self, text: str) -> None:
        self._append(THINKING, text)

    def add_tool(self, text: str) -> None:
        self._append(TOOL, text)

    def has_answer(self) -> bool:
        return any(kind == ANSWER for kind, _ in self._parts)

    def thinking(self) -> str:
        return "".join(text for kind, text in self._parts if kind == THINKING)

    def tools(self) -> str:
        return "".join(text for kind, text in self._parts if kind == TOOL)

    def body(self) -> str:
        """Returns the panel body. Each answer sits in a fence longer than any backtick run in it."""
        body = ""
        for kind, text in self._parts:
            if kind in (THINKING, TOOL):
                continue
            fence = "`" * max(MIN_FENCE_LENGTH, _longest_backtick_run(text) + 1)
            if body and not body.endswith("\n"):
                body += "\n"
            body += f"{fence}markdown\n{text.rstrip()}\n{fence}\n"
        return body

    def _append(self, kind: str, text: str) -> None:
        if not text:
            return
        if self._parts and self._parts[-1][0] == kind:
            self._parts[-1] = (kind, self._parts[-1][1] + text)
        else:
            self._parts.append((kind, text))


def _longest_backtick_run(text: str) -> int:
    return max((len(run) for run in re.findall(r"`+", text)), default=0)
