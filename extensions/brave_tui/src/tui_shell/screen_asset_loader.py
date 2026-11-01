"""Shared asset loader for TUI shell screen-local styles."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=32)
def load_screen_css(file_name: str) -> str:
    """Load one screen-local TCSS asset from tui_dashboard."""
    asset_path = Path(__file__).resolve().parent.parent / "tui_dashboard" / file_name
    return asset_path.read_text(encoding="utf-8")
