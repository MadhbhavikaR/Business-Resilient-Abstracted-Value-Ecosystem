"""Fuzzy file search for ``@`` mentions in the command center."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

MENTION_CHAR = "@"
MAX_RESULTS = 20
MAX_DEPTH = 4
MAX_SCANNED = 5000
SKIPPED_DIRS = frozenset({"node_modules", "__pycache__", "venv", "dist", "build"})
SUBSTRING_RANK_LIMIT = 1000


def find_mentions(root: Path, query: str, limit: int = MAX_RESULTS) -> list[tuple[str, bool]]:
    """Returns ``(relative_path, is_dir)`` pairs that match ``query``, best match first.

    A match is a substring match, or a fuzzy match where the query characters
    appear in order. Hidden folders and common build folders are skipped.
    Hidden files appear only when the query starts with ``.``.
    """
    ranked: list[tuple[int, int, str, bool]] = []
    for relative, is_dir in _walk(root, allow_hidden_files=query.startswith(".")):
        score = fuzzy_score(relative, query)
        if score is not None:
            ranked.append((score, len(relative), relative, is_dir))
    ranked.sort()
    return [
        (f"{relative}/" if is_dir else relative, is_dir)
        for _score, _length, relative, is_dir in ranked[:limit]
    ]


def fuzzy_score(candidate: str, query: str) -> int | None:
    """Returns a lower-is-better rank, or ``None`` when the query does not match."""
    if query == "":
        return len(candidate)
    lowered = candidate.lower()
    needle = query.lower()
    position = lowered.find(needle)
    if position >= 0:
        return position
    gaps = 0
    cursor = -1
    for char in needle:
        found = lowered.find(char, cursor + 1)
        if found < 0:
            return None
        gaps += found - cursor - 1
        cursor = found
    return SUBSTRING_RANK_LIMIT + gaps


def _walk(root: Path, *, allow_hidden_files: bool) -> Iterator[tuple[str, bool]]:
    scanned = 0
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        depth = len(current.relative_to(root).parts)
        dirnames[:] = [] if depth >= MAX_DEPTH else [name for name in dirnames if _keeps_dir(name)]
        for name in dirnames:
            yield _relative(current / name, root), True
        for name in filenames:
            if name.startswith(".") and not allow_hidden_files:
                continue
            yield _relative(current / name, root), False
        scanned += len(dirnames) + len(filenames)
        if scanned >= MAX_SCANNED:
            return


def _keeps_dir(name: str) -> bool:
    return not name.startswith(".") and name not in SKIPPED_DIRS


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()
