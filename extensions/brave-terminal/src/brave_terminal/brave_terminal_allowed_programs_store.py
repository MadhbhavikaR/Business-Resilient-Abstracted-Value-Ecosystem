"""Persisted list of program names that users allowed for ``!!`` with ``/terminal:allow``."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]*$")


class TerminalAllowedProgramsStore:
    """Store allowed program names in one JSON file. Writes are atomic."""

    def __init__(self, path: Path) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        return self._path

    def names(self) -> tuple[str, ...]:
        """Return the allowed names in sorted order. An absent file means no names."""
        if not self._path.is_file():
            return ()
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"allowed programs file is not valid JSON: {self._path}. "
                "fix: delete the file and allow the programs again"
            ) from error
        allowed = payload.get("allowed") if isinstance(payload, dict) else None
        if not isinstance(allowed, list) or not all(isinstance(item, str) for item in allowed):
            raise RuntimeError(
                f"allowed programs file has no 'allowed' list of names: {self._path}. "
                "fix: delete the file and allow the programs again"
            )
        return tuple(sorted(set(allowed)))

    def add(self, name: str) -> None:
        """Allow a program name. Adding a known name changes nothing."""
        checked = self._check(name)
        current = set(self.names())
        if checked not in current:
            self._write(current | {checked})

    def remove(self, name: str) -> bool:
        """Forget a program name. Return False when the name was not stored."""
        checked = self._check(name)
        current = set(self.names())
        if checked not in current:
            return False
        self._write(current - {checked})
        return True

    def _check(self, name: str) -> str:
        if not _NAME_PATTERN.match(name or ""):
            raise ValueError(
                f"program name '{name}' is not valid. fix: pass the program name only, for example copilot"
            )
        return name.lower()

    def _write(self, names: set[str]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        body = json.dumps({"allowed": sorted(names)}, indent=2) + "\n"
        handle, temp_name = tempfile.mkstemp(dir=self._path.parent, prefix=".terminal-allowed-")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(body)
            os.replace(temp_name, self._path)
        except BaseException:
            Path(temp_name).unlink(missing_ok=True)
            raise
