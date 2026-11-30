"""Persisted list of installed extension names, shared across BRAVE components."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class ExtensionNameRegistry:
    """Store installed extension names in one JSON file. Writes are atomic."""

    def __init__(self, path: Path) -> None:
        """Bind the registry to a JSON file path. The file is created on first write."""
        self._path = path

    @property
    def path(self) -> Path:
        """File that holds the registry."""
        return self._path

    def names(self) -> tuple[str, ...]:
        """Return the installed names in sorted order. An absent file means no names."""
        if not self._path.is_file():
            return ()
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"extension name registry is not valid JSON: {self._path}. "
                "fix: delete the file and reinstall the extensions"
            ) from error
        installed = payload.get("installed") if isinstance(payload, dict) else None
        if not isinstance(installed, list) or not all(isinstance(item, str) for item in installed):
            raise RuntimeError(
                f"extension name registry has no 'installed' list of names: {self._path}. "
                "fix: delete the file and reinstall the extensions"
            )
        return tuple(sorted(set(installed)))

    def add(self, name: str) -> None:
        """Record an installed extension name. Adding a known name changes nothing."""
        checked = self._check(name)
        current = set(self.names())
        if checked in current:
            return
        self._write(current | {checked})

    def remove(self, name: str) -> None:
        """Forget an uninstalled extension name. Removing an unknown name changes nothing."""
        checked = self._check(name)
        current = set(self.names())
        if checked not in current:
            return
        self._write(current - {checked})

    def _check(self, name: str) -> str:
        if not _NAME_PATTERN.match(name or ""):
            raise ValueError(
                f"extension name '{name}' is not valid. "
                "fix: use letters, digits, '.', '_' or '-', starting with a letter or digit"
            )
        return name

    def _write(self, names: set[str]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        body = json.dumps({"installed": sorted(names)}, indent=2) + "\n"
        handle, temp_name = tempfile.mkstemp(dir=self._path.parent, prefix=".extension-names-")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(body)
            os.replace(temp_name, self._path)
        except BaseException:
            Path(temp_name).unlink(missing_ok=True)
            raise
