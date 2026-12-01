"""Regression tests for extension-scoped authentication popup styles."""

from __future__ import annotations

import re
from pathlib import Path


AUTH_SOURCE = Path(__file__).parents[1] / "src"


def test_auth_popup_stylesheets_use_brave_auth_selector_prefix() -> None:
    stylesheets = sorted(AUTH_SOURCE.glob("brave_auth_*/*.tcss"))

    assert stylesheets, "expected authentication popup stylesheets to be present"

    invalid_selectors: list[str] = []
    for stylesheet in stylesheets:
        css = stylesheet.read_text(encoding="utf-8")
        for selector_group in re.findall(r"([^{}]+)\{", css):
            for selector in selector_group.split(","):
                for token in re.findall(r"[#.][A-Za-z_][A-Za-z0-9_-]*", selector):
                    if token.startswith("#") and not token[1:].startswith("brave-auth-"):
                        invalid_selectors.append(f"{stylesheet.name}: {token}")
                    if token.startswith(".") and not token[1:].startswith("brave-auth-"):
                        invalid_selectors.append(f"{stylesheet.name}: {token}")

    assert invalid_selectors == []
