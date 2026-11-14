"""Check the name and summary of every CliCommand declared in src/."""

from __future__ import annotations

import ast
import re

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic

COMMAND_NAME_PATTERN = re.compile(r"[a-z][a-z0-9_-]*(:[a-z][a-z0-9_-]*)*")


class CommandDeclarationChecker:
    """Report CliCommand declarations with a bad name or no summary."""

    def check(self, trees: list[tuple[str, ast.Module]]) -> list[Diagnostic]:
        """Return diagnostics for every ``CliCommand(...)`` call with a literal problem."""
        diagnostics: list[Diagnostic] = []
        for relative, tree in trees:
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and self._is_cli_command(node):
                    diagnostics.extend(self._check_call(relative, node))
        return diagnostics

    def _check_call(self, relative: str, call: ast.Call) -> list[Diagnostic]:
        diagnostics: list[Diagnostic] = []
        name = self._argument(call, "name", 0)
        if name is None:
            diagnostics.append(
                self._error(relative, "name", "CliCommand has no name", 'Pass name="group:verb".')
            )
        elif isinstance(name, ast.Constant) and isinstance(name.value, str):
            if not COMMAND_NAME_PATTERN.fullmatch(name.value):
                diagnostics.append(
                    self._error(
                        relative,
                        "name",
                        f"command name '{name.value}' is not lowercase group:verb form",
                        "Use lowercase letters, digits, '_' or '-', and ':' to group commands, "
                        "for example 'greet:hello'.",
                    )
                )
        summary = self._argument(call, "summary", 1)
        if summary is None:
            diagnostics.append(
                self._error(
                    relative, "summary", "CliCommand has no summary", 'Pass a one-line summary="...".'
                )
            )
        elif (
            isinstance(summary, ast.Constant) and isinstance(summary.value, str) and not summary.value.strip()
        ):
            diagnostics.append(
                self._error(
                    relative,
                    "summary",
                    "CliCommand summary is empty",
                    "Write one line that describes the command.",
                )
            )
        return diagnostics

    @staticmethod
    def _argument(call: ast.Call, keyword: str, position: int) -> ast.expr | None:
        for item in call.keywords:
            if item.arg == keyword:
                return item.value
        if len(call.args) > position:
            return call.args[position]
        return None

    @staticmethod
    def _is_cli_command(call: ast.Call) -> bool:
        func = call.func
        return (isinstance(func, ast.Name) and func.id == "CliCommand") or (
            isinstance(func, ast.Attribute) and func.attr == "CliCommand"
        )

    @staticmethod
    def _error(relative: str, field: str, message: str, fix: str) -> Diagnostic:
        return Diagnostic(severity=ERROR, file=relative, field=field, message=message, fix=fix)
