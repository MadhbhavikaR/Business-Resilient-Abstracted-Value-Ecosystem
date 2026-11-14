"""Forbid secret-looking settings that hold a value in config.yaml."""

from __future__ import annotations

import re

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic

SETTINGS_SCHEMA_KEY = "settings_schema"
SECRET_LEAF_PATTERN = re.compile(
    r"(^|_)(password|passwd|secret|token|api_?key|private_?key)$",
    re.IGNORECASE,
)


class SecretSettingChecker:
    """Report settings whose name looks like a secret and whose default is not empty."""

    def check(self, document: object, file_name: str) -> list[Diagnostic]:
        """Return one error for each secret-looking setting with a non-empty default."""
        if not isinstance(document, dict):
            return []
        diagnostics: list[Diagnostic] = []
        for name, value in self._leaves(document):
            leaf = name.rsplit(".", 1)[-1]
            if not SECRET_LEAF_PATTERN.search(leaf) or not isinstance(value, str) or not value.strip():
                continue
            diagnostics.append(
                Diagnostic(
                    severity=ERROR,
                    file=file_name,
                    field=name,
                    message=f"secret-looking setting '{name}' holds a value in plain text",
                    fix=(
                        f"Remove the value of '{name}' from {file_name}, and store the secret "
                        "with the secrets API (see docs/architecture/core-secrets.md)."
                    ),
                )
            )
        return diagnostics

    @staticmethod
    def _leaves(mapping: dict, prefix: str = "") -> list[tuple[str, object]]:
        leaves: list[tuple[str, object]] = []
        for key, value in mapping.items():
            dotted = f"{prefix}{key}"
            if not prefix and key == SETTINGS_SCHEMA_KEY:
                continue
            if isinstance(value, dict):
                leaves.extend(SecretSettingChecker._leaves(value, f"{dotted}."))
            else:
                leaves.append((dotted, value))
        return leaves
