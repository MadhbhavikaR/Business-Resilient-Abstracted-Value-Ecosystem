"""Whitelist and blacklist of extension names that decide which extensions are proxied."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

WHITELIST = "whitelist"
BLACKLIST = "blacklist"
LIST_NAMES = (WHITELIST, BLACKLIST)


class BraveProxyLists:
    """Keep the two extension lists in one JSON file. A new name starts in the blacklist."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._cache: tuple[tuple[int, int], dict[str, tuple[str, ...]]] | None = None

    @property
    def path(self) -> Path:
        """File that holds the lists."""
        return self._path

    def whitelist(self) -> tuple[str, ...]:
        """Return the names whose requests are proxied."""
        return self._load()[WHITELIST]

    def blacklist(self) -> tuple[str, ...]:
        """Return the names whose requests are not proxied."""
        return self._load()[BLACKLIST]

    def is_whitelisted(self, extension: str) -> bool:
        """Return True when the extension is on the whitelist."""
        return extension in self._load()[WHITELIST]

    def reconcile(self, installed: tuple[str, ...]) -> None:
        """Drop uninstalled names and add new installed names to the blacklist. Write only on change."""
        current = self._load()
        known = set(installed)
        whitelist = tuple(name for name in current[WHITELIST] if name in known)
        blacklist = [name for name in current[BLACKLIST] if name in known and name not in whitelist]
        listed = set(whitelist) | set(blacklist)
        blacklist.extend(sorted(name for name in known if name not in listed))
        updated = {WHITELIST: whitelist, BLACKLIST: tuple(blacklist)}
        if updated != current:
            self._write(updated)

    def move(self, extension: str, target: str) -> None:
        """Move a listed extension to the target list. The other list loses the name."""
        if target not in LIST_NAMES:
            raise ValueError(f"brave-proxy list '{target}' is not valid. fix: use whitelist or blacklist")
        current = self._load()
        if extension not in current[WHITELIST] and extension not in current[BLACKLIST]:
            raise ValueError(
                f"extension '{extension}' is not in a brave-proxy list. "
                "fix: install the extension so it is listed"
            )
        updated = {}
        for name in LIST_NAMES:
            kept = tuple(item for item in current[name] if item != extension)
            updated[name] = kept + ((extension,) if name == target else ())
        self._write(updated)

    def _load(self) -> dict[str, tuple[str, ...]]:
        if not self._path.is_file():
            self._cache = None
            return {WHITELIST: (), BLACKLIST: ()}
        stat = self._path.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
        if self._cache is not None and self._cache[0] == stamp:
            return self._cache[1]
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"brave-proxy lists file is not valid JSON: {self._path}. "
                "fix: delete the file and restart BRAVE"
            ) from error
        if not isinstance(payload, dict):
            raise RuntimeError(f"brave-proxy lists file must hold an object: {self._path}. fix: delete it")
        loaded: dict[str, tuple[str, ...]] = {}
        for name in LIST_NAMES:
            values = payload.get(name, [])
            if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
                raise RuntimeError(
                    f"brave-proxy list '{name}' must be a list of names: {self._path}. fix: delete the file"
                )
            loaded[name] = tuple(values)
        self._cache = (stamp, loaded)
        return loaded

    def _write(self, lists: dict[str, tuple[str, ...]]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        body = json.dumps({name: list(lists[name]) for name in LIST_NAMES}, indent=2) + "\n"
        handle, temp_name = tempfile.mkstemp(dir=self._path.parent, prefix=".extension-lists-")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(body)
            os.replace(temp_name, self._path)
        except BaseException:
            Path(temp_name).unlink(missing_ok=True)
            raise
        self._cache = None
