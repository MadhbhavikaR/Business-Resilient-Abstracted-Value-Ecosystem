"""Tab completion for ``!`` shell input: command names on the first word, paths after it."""

from __future__ import annotations

import os
from pathlib import Path

from brave_terminal.brave_terminal_shell_session import ShellSession

SHELL_BUILTINS = ("cd", "exit", "export", "unset")
MAX_SUGGESTIONS = 50


class ShellCompleter:
    """Suggests completions for the text typed after ``!``.

    Each suggestion is the full text after ``!``, so the caller can replace the input.
    """

    def __init__(self, session: ShellSession) -> None:
        self._session = session

    def complete(self, text: str) -> list[tuple[str, str]]:
        stripped = text.lstrip()
        word = stripped.rpartition(" ")[2]
        head = stripped[: len(stripped) - len(word)]
        if head.strip() == "":
            candidates = self._command_candidates(word)
        else:
            candidates = self._path_candidates(word)
        return [(head + name, description) for name, description in candidates[:MAX_SUGGESTIONS]]

    def _command_candidates(self, word: str) -> list[tuple[str, str]]:
        found: dict[str, str] = {name: "builtin" for name in SHELL_BUILTINS if name.startswith(word)}
        for directory in self._path_directories():
            for name in _executables_in(directory, word):
                found.setdefault(name, "command")
        return sorted(found.items())

    def _path_candidates(self, word: str) -> list[tuple[str, str]]:
        dir_part, slash, name_part = word.rpartition("/")
        dir_prefix = dir_part + slash
        if slash and not dir_part:
            scan_dir = Path("/")
        else:
            scan_dir = Path(self._session.cwd) / os.path.expanduser(dir_part or ".")
        try:
            entries = list(os.scandir(scan_dir))
        except OSError:
            return []
        results: list[tuple[str, str]] = []
        for entry in entries:
            if not entry.name.startswith(name_part):
                continue
            if entry.name.startswith(".") and not name_part.startswith("."):
                continue
            is_dir = _is_directory(entry)
            suffix = "/" if is_dir else ""
            results.append((f"{dir_prefix}{entry.name}{suffix}", "dir" if is_dir else "file"))
        return sorted(results)

    def _path_directories(self) -> list[str]:
        env = self._session.env
        raw = env.get("PATH") if env is not None else None
        if raw is None:
            raw = os.environ.get("PATH", "")
        return [part for part in raw.split(os.pathsep) if part]


def _executables_in(directory: str, prefix: str) -> list[str]:
    try:
        entries = list(os.scandir(directory))
    except OSError:
        return []
    names: list[str] = []
    for entry in entries:
        if not entry.name.startswith(prefix):
            continue
        try:
            executable = entry.is_file() and os.access(entry.path, os.X_OK)
        except OSError:
            continue
        if executable:
            names.append(entry.name)
    return names


def _is_directory(entry: os.DirEntry[str]) -> bool:
    try:
        return entry.is_dir()
    except OSError:
        return False
