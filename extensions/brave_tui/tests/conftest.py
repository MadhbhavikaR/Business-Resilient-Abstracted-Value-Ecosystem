from __future__ import annotations

from pathlib import Path

import pytest
from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime

_EXTENSION_HELP_DIR = Path(__file__).resolve().parents[1] / "resources" / "help"


@pytest.fixture(autouse=True)
def _tui_help_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give each runtime the help folder that the engine context provides in production."""
    monkeypatch.setattr(TuiRuntime, "_help_dir", lambda _self: _EXTENSION_HELP_DIR)
