"""Report every Python file under src/ that does not parse."""

from __future__ import annotations

import ast
from pathlib import Path

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic
from brave_core_sdk.extension_cli.extension_source_files import ExtensionSourceFiles


class SourceSyntaxChecker:
    """Report one error per Python file that has a syntax error."""

    def check(self, root: Path) -> list[Diagnostic]:
        """Return one error for each source file that cannot be parsed."""
        diagnostics: list[Diagnostic] = []
        for path in ExtensionSourceFiles.python_files(root):
            try:
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            except SyntaxError as exc:
                relative = path.relative_to(root).as_posix()
                diagnostics.append(
                    Diagnostic(
                        severity=ERROR,
                        file=relative,
                        field="-",
                        message=f"syntax error at line {exc.lineno}: {exc.msg}",
                        fix=f"Fix the syntax error in {relative}.",
                    )
                )
        return diagnostics
