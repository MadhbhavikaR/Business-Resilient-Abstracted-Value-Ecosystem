"""Forbid print() in modules that declare CLI commands."""

from __future__ import annotations

import ast

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic


class HandlerPrintChecker:
    """Report print() calls in any module that declares a CliCommand."""

    def check(self, trees: list[tuple[str, ast.Module]]) -> list[Diagnostic]:
        """Return one error for each print() call in a command module."""
        diagnostics: list[Diagnostic] = []
        for relative, tree in trees:
            if not self._declares_command(tree):
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
                    diagnostics.append(
                        Diagnostic(
                            severity=ERROR,
                            file=relative,
                            field="-",
                            message=f"print() at line {node.lineno} writes output outside CliResult",
                            fix="Return the text in CliResult(text=...) from the command handler.",
                        )
                    )
        return diagnostics

    @staticmethod
    def _declares_command(tree: ast.Module) -> bool:
        return any(
            isinstance(node, ast.Call)
            and (
                (isinstance(node.func, ast.Name) and node.func.id == "CliCommand")
                or (isinstance(node.func, ast.Attribute) and node.func.attr == "CliCommand")
            )
            for node in ast.walk(tree)
        )
