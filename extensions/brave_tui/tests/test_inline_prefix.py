"""Mid-line prefix matching for command-center input."""

from __future__ import annotations

import pytest
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import _find_inline_prefix


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("/command !date", 9),
        ("/command !date +%H", 9),
        ("/cmd a !b !c", 7),
        ("!date", None),
        ("/command!date", None),
        ("/command !!date", None),
        ("/command", None),
    ],
)
def test_find_inline_prefix_matches_bang_after_whitespace(raw: str, expected: int | None) -> None:
    assert _find_inline_prefix(raw, "!") == expected
