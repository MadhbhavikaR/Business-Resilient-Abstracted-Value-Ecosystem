"""Kinds of event that a harness emits while it runs."""

from __future__ import annotations

from enum import Enum


class HarnessEventKind(str, Enum):
    """Portable event kinds. Adapters map native events onto these kinds.

    Attributes:
        TEXT_DELTA: A fragment of the answer text.
        THINKING: A fragment of the harness reasoning. Not part of the answer.
        TOOL: A tool call status line, such as a command the harness ran.
        QUESTION: The harness asks the caller a question. The caller must answer it.
        PERMISSION: The harness asks to run a tool. The text names the command.
            The caller answers ``approve`` to allow it. Any other answer denies it.
    """

    TEXT_DELTA = "text_delta"
    THINKING = "thinking"
    TOOL = "tool"
    QUESTION = "question"
    PERMISSION = "permission"
