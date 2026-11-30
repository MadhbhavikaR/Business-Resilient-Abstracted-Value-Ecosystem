"""Locate the socket that BRAVE commands use to control the running TUI."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

_DEFAULT_HOME_ROOT = "~/.brave/tui"


class TuiControlSocketPath:
    """Resolve the control socket path from the TUI settings."""

    @staticmethod
    def from_config(config: Mapping[str, object]) -> Path:
        """Return ``<brave home>/run/tui-control.sock``.

        Args:
            config: The ``extensions.brave_tui`` settings section.

        Returns:
            The socket path. The brave home is the parent of ``home_root``.

        """
        home_root = Path(str(config.get("home_root") or _DEFAULT_HOME_ROOT)).expanduser()
        return home_root.parent / "run" / "tui-control.sock"
