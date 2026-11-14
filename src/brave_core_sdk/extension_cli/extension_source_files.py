"""Locate and parse the Python files under src/ of one extension."""

from __future__ import annotations

import ast
from pathlib import Path


class ExtensionSourceFiles:
    """List the Python source files of an extension and parse them."""

    @staticmethod
    def python_files(root: Path) -> list[Path]:
        """Return every ``.py`` file under ``src/``, sorted, without bytecode caches."""
        src = root / "src"
        if not src.is_dir():
            return []
        return sorted(path for path in src.rglob("*.py") if "__pycache__" not in path.parts)

    @staticmethod
    def trees(root: Path) -> list[tuple[str, ast.Module]]:
        """Return ``(relative path, syntax tree)`` for each file that parses.

        Files with a syntax error are left out here. ``SourceSyntaxChecker``
        reports them, so no problem is hidden.
        """
        parsed: list[tuple[str, ast.Module]] = []
        for path in ExtensionSourceFiles.python_files(root):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            except SyntaxError:
                continue
            parsed.append((path.relative_to(root).as_posix(), tree))
        return parsed
