"""Check extension names and derive package and class names from them."""

from __future__ import annotations

import re

_NAME = re.compile(r"^[a-z][a-z0-9-]*$")


class ExtensionNameRule:
    """Validate an extension name and derive the Python names that follow from it."""

    @staticmethod
    def check(name: str) -> str:
        """Return the name, or raise ``ValueError`` with a fix line."""
        candidate = name.strip()
        if not _NAME.match(candidate):
            raise ValueError(
                f"name '{name}' is not valid. fix: use lowercase letters, digits, and hyphens, "
                "starting with a letter"
            )
        return candidate

    @staticmethod
    def package(name: str) -> str:
        """Return the Python package name. Hyphens become underscores."""
        return name.replace("-", "_")

    @staticmethod
    def class_prefix(name: str) -> str:
        """Return the PascalCase prefix for generated class names."""
        return "".join(part.capitalize() for part in name.split("-"))
