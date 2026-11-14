"""Read the [project] dependencies declared in an extension's pyproject.toml."""

from __future__ import annotations

from pathlib import Path
import tomllib

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name

from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError


class PyprojectReader:
    """Return the dependencies listed in ``[project] dependencies``."""

    @classmethod
    def declared_distributions(cls, path: Path) -> frozenset[str]:
        """Parse ``path`` and return the canonical names of its declared dependencies."""
        names: set[str] = set()
        for entry in cls.declared_requirements(path):
            names.add(canonicalize_name(Requirement(entry).name))
        return frozenset(names)

    @staticmethod
    def declared_requirements(path: Path) -> tuple[str, ...]:
        """Parse ``path`` and return its ``[project] dependencies`` entries unchanged."""
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            raise ExtensionCliError(
                message=f"{path.name} is not valid TOML: {exc}",
                fix="Fix the TOML syntax at the line named above, then run validate again.",
            ) from exc
        project = data.get("project")
        if not isinstance(project, dict):
            raise ExtensionCliError(
                message=f"{path.name} has no [project] table",
                fix=("Add a [project] table with name, version, and dependencies = [] to pyproject.toml."),
            )
        dependencies = project.get("dependencies", [])
        if not isinstance(dependencies, list) or not all(isinstance(item, str) for item in dependencies):
            raise ExtensionCliError(
                message="[project] dependencies must be a list of strings",
                fix='Use a list such as dependencies = ["openpyxl>=3.1"] in pyproject.toml.',
            )
        for entry in dependencies:
            try:
                Requirement(entry)
            except InvalidRequirement as exc:
                raise ExtensionCliError(
                    message=f"invalid dependency '{entry}': {exc}",
                    fix=(
                        "Write each entry as a package name with an optional version, "
                        'for example "openpyxl>=3.1".'
                    ),
                ) from exc
        return tuple(dependencies)
