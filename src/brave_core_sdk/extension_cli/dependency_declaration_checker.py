"""Check that third-party imports under src/ are declared in pyproject.toml."""

from __future__ import annotations

from pathlib import Path
import sys

from packaging.utils import canonicalize_name

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic
from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError
from brave_core_sdk.extension_cli.pyproject_reader import PyprojectReader
from brave_core_sdk.extension_cli.source_import_scanner import SourceImportScanner

PYPROJECT_NAME = "pyproject.toml"

# Extension folders directly under this directory name skip the import check.
FOUNDATIONAL_PARENT_DIR = "extensions"

# The BRAVE runtime provides these imports. Extensions do not declare them.
RUNTIME_PROVIDED_IMPORTS: frozenset[str] = frozenset({"brave_core_sdk"})

# Explicit import-name to distribution-name pairs. Do not infer these from the environment.
IMPORT_DISTRIBUTION_ALIASES: dict[str, str] = {
    "PIL": "pillow",
    "bs4": "beautifulsoup4",
    "cv2": "opencv-python",
    "dateutil": "python-dateutil",
    "dotenv": "python-dotenv",
    "jwt": "pyjwt",
    "sklearn": "scikit-learn",
    "yaml": "pyyaml",
}


class DependencyDeclarationChecker:
    """Report third-party imports that pyproject.toml does not declare."""

    def check(self, root: Path) -> list[Diagnostic]:
        """Return one error per undeclared import name, plus parse errors.

        Foundational extensions under ``extensions/`` are exempt. They need no
        pyproject.toml, and the runtime provides their third-party imports.
        """
        if self.is_foundational(root):
            return []
        src = root / "src"
        if not src.is_dir():
            return []
        pyproject = root / PYPROJECT_NAME
        if not pyproject.is_file():
            return [
                Diagnostic(
                    severity=ERROR,
                    file=PYPROJECT_NAME,
                    field="-",
                    message="pyproject.toml is missing",
                    fix=(
                        "Create pyproject.toml with a [project] table. "
                        "List each third-party import in its dependencies."
                    ),
                )
            ]
        try:
            declared = PyprojectReader.declared_distributions(pyproject)
        except ExtensionCliError as exc:
            return [
                Diagnostic(
                    severity=ERROR,
                    file=PYPROJECT_NAME,
                    field="project.dependencies",
                    message=str(exc),
                    fix=exc.fix,
                )
            ]
        local = self._local_top_level_names(src)
        diagnostics: list[Diagnostic] = []
        reported: set[str] = set()
        for path in sorted(src.rglob("*.py")):
            relative = path.relative_to(root).as_posix()
            try:
                names = SourceImportScanner.top_level_imports(path)
            except SyntaxError as exc:
                diagnostics.append(
                    Diagnostic(
                        severity=ERROR,
                        file=relative,
                        field="-",
                        message=f"cannot parse file: {exc.msg} (line {exc.lineno})",
                        fix="Fix the syntax error at the line named above.",
                    )
                )
                continue
            for name in names:
                if self._is_exempt(name, local) or name in reported:
                    continue
                distribution = canonicalize_name(IMPORT_DISTRIBUTION_ALIASES.get(name, name))
                if distribution in declared:
                    continue
                reported.add(name)
                diagnostics.append(
                    Diagnostic(
                        severity=ERROR,
                        file=PYPROJECT_NAME,
                        field="project.dependencies",
                        message=(
                            f"import '{name}' in {relative} needs distribution "
                            f"'{distribution}', which is not declared"
                        ),
                        fix=(
                            f'Add "{distribution}" to [project] dependencies in '
                            "pyproject.toml, then run validate again."
                        ),
                    )
                )
        return diagnostics

    @staticmethod
    def is_foundational(root: Path) -> bool:
        """Return True when the extension folder sits directly under ``extensions/``."""
        return root.resolve().parent.name == FOUNDATIONAL_PARENT_DIR

    @staticmethod
    def _local_top_level_names(src: Path) -> frozenset[str]:
        packages = {entry.name for entry in src.iterdir() if entry.is_dir()}
        modules = {entry.stem for entry in src.iterdir() if entry.is_file() and entry.suffix == ".py"}
        return frozenset(packages | modules)

    @staticmethod
    def _is_exempt(name: str, local: frozenset[str]) -> bool:
        return name in local or name in RUNTIME_PROVIDED_IMPORTS or name in sys.stdlib_module_names
