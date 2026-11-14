"""List the top-level modules that a Python source file imports."""

from __future__ import annotations

import ast
from pathlib import Path


class SourceImportScanner:
    """Collect absolute top-level import names from one Python file."""

    @staticmethod
    def top_level_imports(path: Path) -> list[str]:
        """Return the first name segment of each absolute import in ``path``.

        Raises:
            SyntaxError: When the file cannot be parsed.

        """
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        names: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.extend(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names.append(node.module.split(".")[0])
        return names
