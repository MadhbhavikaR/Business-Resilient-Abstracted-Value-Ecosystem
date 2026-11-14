"""Bottom panel entries render ANSI colour from command output instead of raw escape codes."""

from __future__ import annotations

import io

from rich.console import Console
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block import (
    BottomPanelBlock,
)


def _render_plain(block: BottomPanelBlock) -> str:
    console = Console(file=io.StringIO(), width=80, force_terminal=False, color_system=None)
    console.print(block.render(expanded=True))
    return console.file.getvalue()


def test_bottom_panel_block_renders_ansi_body_as_styled_text() -> None:
    block = BottomPanelBlock(
        header="> ls",
        body="\x1b[31mred-file\x1b[0m\nplain",
        footer="[exit code 0]",
    )

    rendered = _render_plain(block)

    assert "red-file" in rendered
    assert "plain" in rendered
    assert "\x1b" not in rendered
    assert "[31m" not in rendered
