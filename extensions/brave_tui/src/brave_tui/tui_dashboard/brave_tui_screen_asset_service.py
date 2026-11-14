"""Shared asset loader for TUI shell screen-local styles."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=32)
def load_screen_css(file_name: str) -> str:
    """Load one screen-local TCSS asset from tui_dashboard."""
    dashboard_path = Path(__file__).resolve().parent
    direct_path = dashboard_path / file_name
    if direct_path.exists():
        return direct_path.read_text(encoding="utf-8")

    if "/" not in file_name:
        matches = sorted(dashboard_path.rglob(file_name))
        if len(matches) == 1:
            return matches[0].read_text(encoding="utf-8")
    raise FileNotFoundError(f"TCSS asset not found in tui_dashboard: {file_name}")
