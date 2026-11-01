"""User-home location for BRAVE per-user data (config and secrets)."""

from __future__ import annotations

import os
from pathlib import Path

BRAVE_HOME_ENV = "BRAVE_HOME"


def brave_home(environ: dict[str, str] | None = None) -> Path:
    """Directory holding ``~/.brave`` per-user data.

    Resolves the ``$BRAVE_HOME`` override first (default environ is
    ``os.environ``), falling back to ``<user home>/.brave``. The directory
    itself is created by consumers that write into it, not here.
    """
    env = os.environ if environ is None else environ
    raw = (env or {}).get(BRAVE_HOME_ENV)
    return Path(raw).expanduser() if raw else Path.home() / ".brave"
