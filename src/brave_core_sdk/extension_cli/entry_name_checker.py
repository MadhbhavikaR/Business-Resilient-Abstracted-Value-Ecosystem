"""Check that the entry class passes the manifest name to super().__init__."""

from __future__ import annotations

import ast

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic


class EntryNameChecker:
    """Compare the name literal of the entry class with the manifest name."""

    def check(
        self,
        tree: ast.Module,
        relative: str,
        class_name: str,
        manifest_name: str,
        file_name: str,
    ) -> list[Diagnostic]:
        """Return an error when a literal name in super().__init__ differs from the manifest.

        A missing class is reported by the entry-point check. A class that
        passes no ``name`` keyword can get its name from a base class, which
        this static check cannot read. The host checks that case at load time.
        A name that is not a string literal is skipped for the same reason.
        """
        entry = next(
            (node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name),
            None,
        )
        if entry is None:
            return []
        values = self._name_arguments(entry)
        diagnostics: list[Diagnostic] = []
        for value in values:
            if not (isinstance(value, ast.Constant) and isinstance(value.value, str)):
                continue
            if value.value != manifest_name:
                diagnostics.append(
                    Diagnostic(
                        severity=ERROR,
                        file=relative,
                        field="name",
                        message=(
                            f"super().__init__ name '{value.value}' differs from "
                            f"manifest name '{manifest_name}'"
                        ),
                        fix=(
                            f'Set name="{manifest_name}" in super().__init__, '
                            f"or change name in {file_name} to '{value.value}'."
                        ),
                    )
                )
        return diagnostics

    @staticmethod
    def _name_arguments(entry: ast.ClassDef) -> list[ast.expr]:
        values: list[ast.expr] = []
        for node in ast.walk(entry):
            if not isinstance(node, ast.Call) or not EntryNameChecker._is_super_init(node):
                continue
            values.extend(keyword.value for keyword in node.keywords if keyword.arg == "name")
        return values

    @staticmethod
    def _is_super_init(node: ast.Call) -> bool:
        func = node.func
        return (
            isinstance(func, ast.Attribute)
            and func.attr == "__init__"
            and isinstance(func.value, ast.Call)
            and isinstance(func.value.func, ast.Name)
            and func.value.func.id == "super"
        )
