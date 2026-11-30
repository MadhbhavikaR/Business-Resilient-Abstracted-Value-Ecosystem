"""Run output keeps answer text as markdown and styled text apart."""

from __future__ import annotations

from brave_agents_sdk.harness_output_parts import HarnessOutputParts
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_output_segments import split_segments


def test_answer_becomes_markdown_fence_in_body() -> None:
    parts = HarnessOutputParts()
    parts.add_answer("**bold** text")

    assert split_segments(parts.body())[0].kind == "markdown"
    assert "**bold** text" in parts.body()


def test_tool_text_stays_out_of_the_markdown_body() -> None:
    parts = HarnessOutputParts()
    parts.add_answer("first")
    parts.add_tool("[tool] read\n")
    parts.add_answer("second")

    kinds = [segment.kind for segment in split_segments(parts.body())]

    assert kinds == ["markdown", "markdown"]
    assert parts.tools() == "[tool] read\n"
    assert "[tool]" not in parts.body()


def test_answer_with_code_fence_keeps_the_inner_fence_as_content() -> None:
    parts = HarnessOutputParts()
    parts.add_answer("Use:\n```python\nprint(1)\n```\ndone")

    segments = split_segments(parts.body())

    assert [segment.kind for segment in segments] == ["markdown"]
    assert "```python" in segments[0].content
