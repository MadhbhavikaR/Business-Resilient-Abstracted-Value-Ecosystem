"""Check that each declared output type appears in the extension source."""

from __future__ import annotations

import ast

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic


class OutputTypesChecker:
    """Report output_types entries that no string literal in src/ contains."""

    def check(
        self, trees: list[tuple[str, ast.Module]], output_types: list[str], file_name: str
    ) -> list[Diagnostic]:
        """Return one error for each declared type that the code never names."""
        literals = {
            node.value
            for _, tree in trees
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        }
        return [
            Diagnostic(
                severity=ERROR,
                file=file_name,
                field="output_types",
                message=f"output type '{output_type}' is not used in src/",
                fix=(
                    f"Publish '{output_type}' from the code, or remove it from output_types in {file_name}."
                ),
            )
            for output_type in output_types
            if output_type not in literals
        ]
