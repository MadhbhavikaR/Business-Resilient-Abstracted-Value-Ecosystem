"""User-home location for BRAVE per-user data (config and secrets)."""

from __future__ import annotations

import os
from pathlib import Path

BRAVE_HOME_ENV = "BRAVE_HOME"


class BraveHomeResolver:
    """Resolve BRAVE user-home storage directory."""

    def __call__(self, environ: dict[str, str] | None = None) -> Path:
        env = os.environ if environ is None else environ
        raw = (env or {}).get(BRAVE_HOME_ENV)
        return Path(raw).expanduser() if raw else Path.home() / ".brave"


brave_home = BraveHomeResolver()
