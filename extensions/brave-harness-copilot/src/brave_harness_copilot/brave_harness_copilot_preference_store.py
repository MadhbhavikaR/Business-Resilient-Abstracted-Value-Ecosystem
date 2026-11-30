"""Reads and writes the last Copilot model and reasoning effort."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from brave_agents_sdk.harness_error import HarnessError

logger = logging.getLogger(__name__)

PREFERENCES_FILE = "copilot-preferences.json"
PREFERENCE_KEYS = ("model", "effort")


class CopilotPreferenceStore:
    """Keeps the last chosen Copilot model and reasoning effort in the BRAVE home folder."""

    def load(self) -> dict[str, str]:
        """Return the stored preferences. Return an empty dict when none are stored.

        A file that cannot be read or parsed is logged and ignored. The next save replaces it.
        """
        path = brave_home_file(PREFERENCES_FILE)
        if not path.is_file():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            logger.warning(
                "copilot preferences in %s cannot be read, using the Copilot defaults: %s. "
                "fix: delete the file or correct its JSON.",
                path,
                exc,
            )
            return {}
        if not isinstance(data, dict):
            logger.warning(
                "copilot preferences in %s must be a JSON object, using the Copilot defaults. "
                "fix: delete the file or correct its JSON.",
                path,
            )
            return {}
        return {
            key: value for key, value in data.items() if key in PREFERENCE_KEYS and isinstance(value, str)
        }

    def save(self, key: str, value: str) -> None:
        """Store one preference and keep the other stored values.

        Raises:
            HarnessError: When the preference file cannot be written.
        """
        path = brave_home_file(PREFERENCES_FILE)
        values = self.load()
        values[key] = value
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(values, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            raise HarnessError(
                f"copilot {key} changed for this TUI session but was not saved to {path}: {exc}. "
                "fix: check the folder permissions."
            ) from exc


def brave_home_file(name: str) -> Path:
    """Return the path of ``name`` in the BRAVE home folder."""
    home = os.environ.get("BRAVE_HOME") or str(Path.home() / ".brave")
    return Path(home) / name
