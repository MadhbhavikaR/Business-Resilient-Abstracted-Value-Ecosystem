"""Forbid imports of internal brave modules from extension source."""

from __future__ import annotations

from pathlib import Path

from brave_core_sdk.extension_cli.dependency_declaration_checker import DependencyDeclarationChecker
from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic
from brave_core_sdk.extension_cli.extension_source_files import ExtensionSourceFiles
from brave_core_sdk.extension_cli.source_import_scanner import SourceImportScanner

INTERNAL_PACKAGE = "brave"

# Route: foundational host extensions that may import the internal package.
# Each entry needs a reason. Any other extension must use public SDK symbols.
HOST_INTERNAL_ROUTES: dict[str, str] = {
    "brave_tui": "TUI integration with the host shell",
}


class InternalImportChecker:
    """Report imports of the internal ``brave`` package."""

    def check(self, root: Path, extension_name: str) -> list[Diagnostic]:
        """Return one error for each file that imports the internal package.

        Extensions on the host route, and only those in ``extensions/``, are not checked.
        """
        if extension_name in HOST_INTERNAL_ROUTES and DependencyDeclarationChecker.is_foundational(root):
            return []
        diagnostics: list[Diagnostic] = []
        for path in ExtensionSourceFiles.python_files(root):
            try:
                names = SourceImportScanner.top_level_imports(path)
            except SyntaxError:
                continue
            if INTERNAL_PACKAGE not in names:
                continue
            relative = path.relative_to(root).as_posix()
            diagnostics.append(
                Diagnostic(
                    severity=ERROR,
                    file=relative,
                    field="-",
                    message=f"imports the internal '{INTERNAL_PACKAGE}' package",
                    fix=(
                        "Import from brave_core_sdk, brave_core_sdk.interaction, "
                        "or brave_core_sdk.extension_cli instead."
                    ),
                )
            )
        return diagnostics
