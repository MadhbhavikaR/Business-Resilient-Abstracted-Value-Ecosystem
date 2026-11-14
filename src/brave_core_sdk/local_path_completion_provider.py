"""Completion provider that suggests local files and folders for a ``local:`` argument."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

from brave_core_sdk.completion_item import CompletionItem

_TRAILING_WHITESPACE = re.compile(r"\s+$")
_MAX_SUGGESTIONS = 20


@dataclass(frozen=True)
class LocalPathCompletionProvider:
    """Suggest local paths for an argument that starts with ``local:``.

    Attributes:
        command_token: Slash form of the command, for example ``/extension:install``.

    """

    command_token: str
    scheme: str = "local"

    def complete(self, command_token: str, suffix_text: str) -> tuple[CompletionItem, ...]:
        """Return local path completions when the command token matches."""
        if command_token != self.command_token:
            return ()
        normalized = suffix_text.lstrip()
        prefix_token = f"{self.scheme}:"
        if not normalized.startswith(prefix_token):
            return ()
        path_prefix = normalized.removeprefix(prefix_token)
        if _TRAILING_WHITESPACE.search(path_prefix) is not None:
            return ()
        return tuple(
            CompletionItem(
                value=f"{prefix_token}{display}",
                description=f"Local {'folder' if is_dir else 'file'}",
            )
            for display, is_dir in self._suggestions(path_prefix)
        )

    def _suggestions(self, path_prefix: str) -> list[tuple[str, bool]]:
        raw_prefix = (path_prefix or "").strip()
        if raw_prefix == "":
            base_dir = Path.cwd()
            name_prefix = ""
        else:
            expanded = Path(raw_prefix).expanduser()
            if raw_prefix.endswith("/"):
                base_dir = expanded
                name_prefix = ""
            else:
                base_dir = expanded.parent
                name_prefix = expanded.name

        if not base_dir.exists() or not base_dir.is_dir():
            return []

        try:
            entries = sorted(
                base_dir.iterdir(),
                key=lambda item: (not item.is_dir(), item.name.lower()),
            )
        except OSError:
            return []

        results: list[tuple[str, bool]] = []
        for entry in entries:
            if name_prefix and not entry.name.lower().startswith(name_prefix.lower()):
                continue
            display = self._display_path(entry, raw_prefix)
            is_dir = entry.is_dir()
            if is_dir:
                display = f"{display}/"
            results.append((display, is_dir))
            if len(results) >= _MAX_SUGGESTIONS:
                break
        return results

    @staticmethod
    def _display_path(path: Path, raw_prefix: str) -> str:
        if raw_prefix.startswith("/"):
            return str(path)
        if raw_prefix.startswith("~"):
            try:
                return f"~/{path.relative_to(Path.home())}"
            except ValueError:
                return str(path)
        try:
            return str(path.relative_to(Path.cwd()))
        except ValueError:
            return str(path)
