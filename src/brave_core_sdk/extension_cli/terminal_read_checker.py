"""Forbid direct terminal reads in extension source files."""

from __future__ import annotations

import ast

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic


class TerminalReadChecker:
    """Report input() calls and sys.stdin use in extension source."""

    def check(self, trees: list[tuple[str, ast.Module]]) -> list[Diagnostic]:
        """Return one error for each direct terminal read."""
        diagnostics: list[Diagnostic] = []
        for relative, tree in trees:
            for node in ast.walk(tree):
                if self._is_input_call(node) or self._is_stdin(node):
                    diagnostics.append(
                        Diagnostic(
                            severity=ERROR,
                            file=relative,
                            field="-",
                            message=f"reads the terminal directly at line {node.lineno}",
                            fix=(
                                "Ask the user through InteractionService "
                                "(see docs/architecture/core-interaction.md)."
                            ),
                        )
                    )
        return diagnostics

    @staticmethod
    def _is_input_call(node: ast.AST) -> bool:
        return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "input"

    @staticmethod
    def _is_stdin(node: ast.AST) -> bool:
        return (
            isinstance(node, ast.Attribute)
            and node.attr == "stdin"
            and isinstance(node.value, ast.Name)
            and node.value.id == "sys"
        )
