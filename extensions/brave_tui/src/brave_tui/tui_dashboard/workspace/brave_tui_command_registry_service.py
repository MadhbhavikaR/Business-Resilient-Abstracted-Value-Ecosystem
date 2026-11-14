"""Slash command registry with autocomplete and locked-mode filtering."""

from __future__ import annotations

from collections.abc import Callable
import math

CommandHandler = Callable[[object, list[str]], str | None]


class CommandRegistry:
    """Registers slash commands and executes them by name."""

    def __init__(self) -> None:
        self._commands: dict[str, dict[str, object]] = {}

    def register(
        self,
        command: str,
        description: str = "",
        handler: CommandHandler | None = None,
        allow_when_locked: bool = False,
        man_page: str = "",
    ) -> None:
        """Register one command with optional metadata and handler."""
        name = self._normalize(command)
        if name in self._commands:
            raise ValueError(f"command already registered: {name}")
        self._commands[name] = {
            "description": description.strip(),
            "handler": handler,
            "allow_when_locked": bool(allow_when_locked),
            "man_page": man_page.strip(),
        }

    def unregister(self, command: str) -> bool:
        """Remove one registered command if present."""
        name = self._normalize(command)
        return self._commands.pop(name, None) is not None

    def unregister_many(self, commands: list[str] | set[str] | tuple[str, ...]) -> int:
        """Remove multiple commands and return the number removed."""
        removed = 0
        for command in commands:
            if self.unregister(str(command)):
                removed += 1
        return removed

    def complete(self, query: str, locked_mode: bool = False, limit: int = 8) -> list[str]:
        """Return sorted command suggestions for tab-completion."""
        normalized = self._normalize_partial(query)
        names = self.all(locked_mode=locked_mode)

        if normalized in {"", "/"}:
            return names[: max(1, limit)]

        starts_with = [name for name in names if name.startswith(normalized)]
        contains = [name for name in names if normalized in name and name not in starts_with]
        return (starts_with + contains)[: max(1, limit)]

    def execute(
        self,
        command: str,
        app: object,
        args: list[str] | None = None,
        locked_mode: bool = False,
    ) -> str | None:
        """Execute a command handler and return its message if provided."""
        name = self._normalize(command)
        if name not in self._commands:
            raise KeyError(f"unknown command: {name}")
        if locked_mode and not self.is_allowed_in_locked_mode(name):
            raise PermissionError(f"command blocked in locked mode: {name}")
        handler = self._commands[name].get("handler")
        if handler is None:
            return None
        return handler(app, list(args or []))

    def exists(self, command: str) -> bool:
        """Return whether a command has been registered."""
        return self._normalize(command) in self._commands

    def is_allowed_in_locked_mode(self, command: str) -> bool:
        """Return whether a command is available in workflow-locked mode."""
        name = self._normalize(command)
        if name not in self._commands:
            return False
        return bool(self._commands[name].get("allow_when_locked", False))

    def describe(self, command: str) -> str:
        """Return the configured description for a command."""
        name = self._normalize(command)
        if name not in self._commands:
            raise KeyError(f"unknown command: {name}")
        return str(self._commands[name].get("description") or "")

    def man_page(self, command: str) -> str:
        """Return the configured markdown manual for a command."""
        name = self._normalize(command)
        if name not in self._commands:
            raise KeyError(f"unknown command: {name}")
        return str(self._commands[name].get("man_page") or "")

    def all(self, locked_mode: bool = False) -> list[str]:
        """Return registered commands sorted by name."""
        names = sorted(self._commands)
        if not locked_mode:
            return names
        return [name for name in names if self.is_allowed_in_locked_mode(name)]

    def describe_suggestions(
        self,
        query: str,
        locked_mode: bool = False,
        limit: int = 5,
    ) -> list[str]:
        """Return suggestion lines for command center display."""
        items = self.suggest(query=query, locked_mode=locked_mode, limit=limit)
        return [f"{name} : {description}" for name, description in items]

    def suggest(
        self,
        query: str,
        locked_mode: bool = False,
        limit: int = 5,
    ) -> list[tuple[str, str]]:
        """Return sorted command suggestions with inline descriptions."""
        candidates: list[tuple[str, str]] = [("?", "Help")]
        for name in self.all(locked_mode=locked_mode):
            description = self.describe(name) or "No description"
            candidates.append((name, description))
            if self.man_page(name):
                candidates.append((f"{name}:?", "Detailed command help"))

        filtered = self._filter_candidates(candidates, query)
        if limit <= 0:
            return filtered
        return filtered[: max(1, limit)]

    def _filter_candidates(
        self,
        candidates: list[tuple[str, str]],
        query: str,
    ) -> list[tuple[str, str]]:
        normalized = self._normalize_partial(query)
        slash_only = normalized in {"", "/"}

        if slash_only:
            filtered = [item for item in candidates if item[0] == "?" or item[0].startswith("/")]
            return sorted(filtered, key=self._suggestion_sort_key)

        scored: list[tuple[tuple[int, int, int, int], tuple[str, str]]] = []
        for item in candidates:
            score = self._candidate_score(item, normalized)
            if score is None:
                continue
            scored.append((score, item))
        scored.sort(key=lambda entry: (entry[0], entry[1][0]))
        return [item for _score, item in scored]

    def _candidate_score(
        self,
        item: tuple[str, str],
        normalized_query: str,
    ) -> tuple[int, int, int, int] | None:
        name, description = item
        if name == "?":
            return (0, 0, 0, 0) if normalized_query in {"?", "/?"} else None

        name_score = self._fuzzy_match_score(name, normalized_query)
        if name_score is not None:
            return (1, *name_score)

        desc_query = normalized_query.removeprefix("/")
        desc_score = self._fuzzy_match_score(description.lower(), desc_query.lower())
        if desc_score is not None:
            return (2, *desc_score)

        return None

    def _fuzzy_match_score(self, value: str, query: str) -> tuple[int, int, int] | None:
        if not query:
            return (0, 0, len(value))
        value_l = value.lower()
        query_l = query.lower()

        if value_l == query_l:
            return (0, 0, len(value_l))

        prefix_index = value_l.find(query_l)
        if prefix_index == 0:
            return (1, len(query_l), len(value_l))
        if prefix_index > 0:
            return (2, prefix_index, len(value_l))

        subsequence = self._subsequence_span(value_l, query_l)
        if subsequence is not None:
            span, start = subsequence
            return (3, span + start, len(value_l))

        return None

    def _subsequence_span(self, value: str, query: str) -> tuple[int, int] | None:
        if not query:
            return (0, 0)
        best_span = math.inf
        best_start = -1

        first_char = query[0]
        for start in range(len(value)):
            if value[start] != first_char:
                continue
            pos = start
            matched = 1
            while pos + 1 < len(value) and matched < len(query):
                pos += 1
                if value[pos] == query[matched]:
                    matched += 1
            if matched != len(query):
                continue
            span = pos - start
            if span < best_span:
                best_span = span
                best_start = start
        if best_start < 0:
            return None
        return (int(best_span), best_start)

    def _suggestion_sort_key(self, item: tuple[str, str]) -> tuple[int, str]:
        name = item[0]
        if name == "?":
            return (0, name)
        return (1, name)

    def _normalize(self, command: str) -> str:
        if not isinstance(command, str) or not command.strip():
            raise ValueError("command must be a non-empty string")
        normalized = command.strip()
        if normalized == "?":
            return normalized
        if not normalized.startswith("/"):
            normalized = f"/{normalized}"
        return normalized

    def _normalize_partial(self, query: str) -> str:
        raw = (query or "").strip()
        if not raw:
            return ""
        if raw == "?":
            return raw
        if raw.startswith("/"):
            return raw
        return f"/{raw}"
