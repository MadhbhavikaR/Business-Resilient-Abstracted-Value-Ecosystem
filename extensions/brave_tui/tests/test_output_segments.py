"""Bottom panel output protocol: fenced blocks render as Markdown or syntax-highlighted code."""

from __future__ import annotations

import io

from rich.console import Console
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block import (
    BottomPanelBlock,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_output_segments import (
    OutputSegment,
    render_body,
    split_segments,
)


def _render(block: BottomPanelBlock) -> str:
    console = Console(file=io.StringIO(), width=80, force_terminal=False, color_system=None)
    console.print(block.render(expanded=True))
    return console.file.getvalue()


def _render_body(body: str) -> str:
    console = Console(file=io.StringIO(), width=80, force_terminal=False, color_system=None)
    for renderable in render_body(body):
        console.print(renderable)
    return console.file.getvalue()


def test_plain_output_is_one_text_segment() -> None:
    assert split_segments("one\ntwo") == [OutputSegment(kind="text", content="one\ntwo")]


def test_markdown_fence_becomes_markdown_segment_between_text() -> None:
    body = "before\n```markdown\n# Title\n```\nafter"

    assert split_segments(body) == [
        OutputSegment(kind="text", content="before"),
        OutputSegment(kind="markdown", content="# Title"),
        OutputSegment(kind="text", content="after"),
    ]


def test_md_alias_is_markdown() -> None:
    assert split_segments("```md\nx\n```")[0].kind == "markdown"


def test_other_tag_becomes_code_segment_with_language() -> None:
    assert split_segments("```python\nprint(1)\n```") == [
        OutputSegment(kind="code", content="print(1)", language="python")
    ]


def test_untagged_and_shell_fences_stay_text() -> None:
    for tag in ("", "ansi", "sh", "bash"):
        segments = split_segments(f"```{tag}\n\x1b[31mred\x1b[0m\n```")
        assert [segment.kind for segment in segments] == ["text"]


def test_unclosed_fence_is_plain_text() -> None:
    body = "```markdown\n# never closed"

    assert split_segments(body) == [OutputSegment(kind="text", content=body)]


def test_longer_fence_holds_shorter_fences_as_content() -> None:
    body = "````markdown\n```python\nx = 1\n```\n````"

    assert split_segments(body) == [
        OutputSegment(kind="markdown", content="```python\nx = 1\n```"),
    ]


def test_markdown_fence_renders_formatted_not_raw_markers() -> None:
    rendered = _render_body("```markdown\n# Heading\n\n**bold** text\n```")

    assert "Heading" in rendered
    assert "# Heading" not in rendered
    assert "**bold**" not in rendered


def test_code_fence_renders_source_text() -> None:
    rendered = _render_body("```python\nvalue = 42\n```")

    assert "value = 42" in rendered
    assert "```" not in rendered


def test_block_renders_markdown_body_inside_panel() -> None:
    block = BottomPanelBlock(
        header="> show",
        body="```markdown\n- item one\n```",
        footer="[exit code 0]",
    )

    rendered = _render(block)

    assert "item one" in rendered
    assert "- item one" not in rendered
