"""Create a new extension directory from the SDK templates."""

from __future__ import annotations

import re
from pathlib import Path

from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError
from brave_core_sdk.extension_cli.scaffold_plan import ScaffoldPlan
from brave_core_sdk.extension_cli.sdk_range import default_sdk_range
from brave_core_sdk.extension_cli.templates import (
    CLI_TEMPLATE,
    CONFIG_TEMPLATE,
    PYPROJECT_TEMPLATE,
    EXTENSION_TEMPLATE,
    GITIGNORE_TEMPLATE,
    HELP_README_TEMPLATE,
    MANIFEST_TEMPLATE,
    PACKAGE_INIT_TEMPLATE,
    PROJECT_README_TEMPLATE,
    SCREEN_BSML_TEMPLATE,
    SCREEN_CLI_TEMPLATE,
    SCREEN_CONTROLLER_TEMPLATE,
    SCREEN_MODEL_TEMPLATE,
    SCREEN_PACKAGE_INIT_TEMPLATE,
    SCREEN_TCSS_TEMPLATE,
    SERVICES_DEFAULT_TEMPLATE,
    SERVICES_PACKAGE_INIT_TEMPLATE,
    TEST_TEMPLATE,
)

from brave_core_sdk import SDK_VERSION

_NAME_PATTERN: re.Pattern[str] = re.compile(r"^[a-z][a-z0-9_-]*$")


class ExtensionScaffolder:
    """Write the minimal extension layout into a target directory."""

    def __init__(self, sdk_version: str = SDK_VERSION) -> None:
        """Use the installed SDK version for the default ``sdk`` range."""
        self._sdk_version: str = sdk_version

    def plan(self, name: str, version: str = "1.0.0") -> ScaffoldPlan:
        """Validate ``name`` and derive the template values."""
        if not _NAME_PATTERN.match(name):
            raise ExtensionCliError(
                message=f"invalid extension name '{name}'",
                fix=(
                    "Use lowercase letters, digits, '-' or '_', starting with a letter "
                    "(for example 'my-extension')."
                ),
            )
        package = name.replace("-", "_")
        base_class = "".join(part.capitalize() for part in name.split("-"))
        class_name = base_class if base_class.endswith("Extension") else base_class + "Extension"
        return ScaffoldPlan(
            name=name,
            version=version,
            package=package,
            class_name=class_name,
            sdk_range=default_sdk_range(self._sdk_version),
            description=f"{name} BRAVE extension.",
        )

    def scaffold(self, target: Path, name: str | None = None) -> list[Path]:
        """Create the extension in ``target`` and return every file written."""
        resolved = target.resolve()
        if resolved.exists() and any(resolved.iterdir()):
            raise ExtensionCliError(
                message=f"directory '{resolved}' is not empty",
                fix=("Choose a new directory name, or delete the existing files before running init."),
            )
        plan = self.plan(name or resolved.name.lower().replace("_", "-"))

        values = {
            "name": plan.name,
            "version": plan.version,
            "package": plan.package,
            "class_name": plan.class_name,
            "sdk_range": plan.sdk_range,
            "description": plan.description,
            "screen_package": f"{plan.package}_main_screen",
            "services_package": f"{plan.package}_services",
        }
        files: dict[str, str] = {
            "extension.yaml": MANIFEST_TEMPLATE.substitute(values),
            "config.yaml": CONFIG_TEMPLATE.substitute(values),
            "pyproject.toml": PYPROJECT_TEMPLATE.substitute(values),
            "README.md": PROJECT_README_TEMPLATE.substitute(values),
            ".gitignore": GITIGNORE_TEMPLATE.substitute(values),
            f"src/{plan.package}/__init__.py": PACKAGE_INIT_TEMPLATE.substitute(values),
            f"src/{plan.package}/{plan.package}_ext.py": EXTENSION_TEMPLATE.substitute(values),
            f"src/{plan.package}/{plan.package}_cli_commands.py": CLI_TEMPLATE.substitute(values),
            f"src/{plan.package}_main_screen/__init__.py": SCREEN_PACKAGE_INIT_TEMPLATE.substitute(values),
            (
                f"src/{plan.package}_main_screen/{plan.package}_main_screen_cli.py"
            ): SCREEN_CLI_TEMPLATE.substitute(values),
            (
                f"src/{plan.package}_main_screen/{plan.package}_main_screen_controller.py"
            ): SCREEN_CONTROLLER_TEMPLATE.substitute(values),
            (
                f"src/{plan.package}_main_screen/{plan.package}_main_screen_model.py"
            ): SCREEN_MODEL_TEMPLATE.substitute(values),
            (
                f"src/{plan.package}_main_screen/{plan.package}_main_screen.bsml"
            ): SCREEN_BSML_TEMPLATE.substitute(values),
            (
                f"src/{plan.package}_main_screen/{plan.package}_main_screen.tcss"
            ): SCREEN_TCSS_TEMPLATE.substitute(values),
            f"src/{plan.package}_services/__init__.py": SERVICES_PACKAGE_INIT_TEMPLATE.substitute(values),
            (
                f"src/{plan.package}_services/{plan.package}_default_service.py"
            ): SERVICES_DEFAULT_TEMPLATE.substitute(values),
            "tests/__init__.py": "",
            f"tests/test_{plan.package}.py": TEST_TEMPLATE.substitute(values),
            "resources/help/README.md": HELP_README_TEMPLATE.substitute(values),
        }
        written: list[Path] = []
        for relative, content in files.items():
            path = resolved / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            written.append(path)
        return written
