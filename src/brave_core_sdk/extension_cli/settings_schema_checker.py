"""Strict checks for the mandatory settings_schema block in config.yaml."""

from __future__ import annotations

import re
from re import Pattern

from brave_core_sdk.extension_cli.diagnostic import ERROR, WARNING, Diagnostic

SETTINGS_KEY = "settings_schema"

_FIX_BLOCK = (
    "Add a settings_schema block with descriptions.exact and descriptions.regex. "
    "Write 'regex: {}' when no regex is needed."
)
_SETTINGS_KEYS: frozenset[str] = frozenset({"descriptions"})
_DESCRIPTION_KEYS: frozenset[str] = frozenset({"exact", "regex"})


class SettingsSchemaChecker:
    """Require one description for every default in config.yaml, and no stale entries.

    Output order is fixed: each rule walks sorted keys, so the same file always
    produces the same diagnostics in the same order.
    """

    def check(self, document: object, file_name: str) -> list[Diagnostic]:
        """Return diagnostics for the settings_schema block of a parsed config.yaml."""
        if document is None:
            document = {}
        if not isinstance(document, dict):
            # ConfigFileChecker reports the wrong top-level type.
            return []
        if SETTINGS_KEY not in document:
            return [_error(file_name, SETTINGS_KEY, "required settings_schema block is missing", _FIX_BLOCK)]

        schema = document[SETTINGS_KEY]
        if not isinstance(schema, dict):
            return [_error(file_name, SETTINGS_KEY, "settings_schema must be a mapping", _FIX_BLOCK)]

        diagnostics: list[Diagnostic] = _unknown_keys(schema, _SETTINGS_KEYS, file_name, SETTINGS_KEY)
        descriptions = schema.get("descriptions")
        if not isinstance(descriptions, dict):
            diagnostics.append(
                _error(
                    file_name,
                    f"{SETTINGS_KEY}.descriptions",
                    "descriptions must be a mapping with exact and regex",
                    _FIX_BLOCK,
                )
            )
            return diagnostics

        diagnostics.extend(
            _unknown_keys(descriptions, _DESCRIPTION_KEYS, file_name, f"{SETTINGS_KEY}.descriptions")
        )
        exact = self._map_section(descriptions, "exact", file_name, diagnostics)
        regex = self._map_section(descriptions, "regex", file_name, diagnostics)
        diagnostics.extend(_pattern_errors(regex, file_name))
        if exact is None or regex is None:
            return diagnostics

        leaves = _leaf_keys({key: value for key, value in document.items() if key != SETTINGS_KEY})
        compiled = _compile_valid(regex)
        diagnostics.extend(_uncovered_defaults(leaves, exact, compiled, file_name))
        diagnostics.extend(_stale_exact(leaves, exact, file_name))
        diagnostics.extend(_unused_regex(leaves, compiled, file_name))
        return diagnostics

    def _map_section(
        self,
        descriptions: dict,
        section: str,
        file_name: str,
        diagnostics: list[Diagnostic],
    ) -> dict[str, str] | None:
        """Return a validated ``section`` map, or record an error and return None."""
        field = f"{SETTINGS_KEY}.descriptions.{section}"
        if section not in descriptions:
            diagnostics.append(_error(file_name, field, f"{section} map is required", _FIX_BLOCK))
            return None
        value = descriptions[section]
        if not isinstance(value, dict):
            diagnostics.append(_error(file_name, field, f"{section} must be a mapping", _FIX_BLOCK))
            return None
        result: dict[str, str] = {}
        for key in sorted(value, key=str):
            text = value[key]
            name = f"{field}.{key}"
            if not isinstance(key, str):
                diagnostics.append(_error(file_name, name, "key must be a string", _FIX_BLOCK))
                continue
            if not isinstance(text, str) or not text.strip():
                diagnostics.append(
                    _error(
                        file_name,
                        name,
                        "description must be a non-empty string",
                        f"Write a short sentence for '{key}' inside quotes.",
                    )
                )
            result[key] = text if isinstance(text, str) else ""
        return result


def _error(file_name: str, field: str, message: str, fix: str) -> Diagnostic:
    return Diagnostic(severity=ERROR, file=file_name, field=field, message=message, fix=fix)


def _unknown_keys(
    mapping: dict,
    allowed: frozenset[str],
    file_name: str,
    prefix: str,
) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    for key in sorted(mapping, key=str):
        if str(key) not in allowed:
            diagnostics.append(
                _error(
                    file_name,
                    f"{prefix}.{key}",
                    f"unknown key '{key}'",
                    f"Remove '{key}'. Allowed keys here: {', '.join(sorted(allowed))}.",
                )
            )
    return diagnostics


def _pattern_errors(regex: dict[str, str] | None, file_name: str) -> list[Diagnostic]:
    if regex is None:
        return []
    diagnostics: list[Diagnostic] = []
    for pattern in sorted(regex):
        try:
            re.compile(pattern)
        except re.error as exc:
            diagnostics.append(
                _error(
                    file_name,
                    f"{SETTINGS_KEY}.descriptions.regex.{pattern}",
                    f"regex does not compile: {exc}",
                    "Fix the regular expression, or remove the entry.",
                )
            )
    return diagnostics


def _compile_valid(regex: dict[str, str]) -> dict[str, Pattern[str]]:
    compiled: dict[str, Pattern[str]] = {}
    for pattern in sorted(regex):
        try:
            compiled[pattern] = re.compile(pattern)
        except re.error:
            continue
    return compiled


def _leaf_keys(mapping: dict, prefix: str = "") -> list[str]:
    """Flatten nested non-empty maps to dotted leaf keys, matching the TUI rule."""
    keys: list[str] = []
    for key in sorted(mapping, key=str):
        name = f"{prefix}{key}"
        value = mapping[key]
        if isinstance(value, dict) and value:
            keys.extend(_leaf_keys(value, f"{name}."))
        else:
            keys.append(name)
    return keys


def _uncovered_defaults(
    leaves: list[str],
    exact: dict[str, str],
    compiled: dict[str, Pattern[str]],
    file_name: str,
) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    for leaf in leaves:
        if leaf in exact or any(pattern.fullmatch(leaf) for pattern in compiled.values()):
            continue
        diagnostics.append(
            _error(
                file_name,
                leaf,
                "default has no description in settings_schema",
                f"Add '{leaf}' under settings_schema.descriptions.exact, or add a regex that matches it.",
            )
        )
    return diagnostics


def _stale_exact(leaves: list[str], exact: dict[str, str], file_name: str) -> list[Diagnostic]:
    leaf_set = set(leaves)
    return [
        _error(
            file_name,
            f"{SETTINGS_KEY}.descriptions.exact.{key}",
            "exact description matches no default in config.yaml",
            f"Remove '{key}' from settings_schema.descriptions.exact, "
            "or add the default value to config.yaml.",
        )
        for key in sorted(exact)
        if key not in leaf_set
    ]


def _unused_regex(
    leaves: list[str],
    compiled: dict[str, Pattern[str]],
    file_name: str,
) -> list[Diagnostic]:
    return [
        Diagnostic(
            severity=WARNING,
            file=file_name,
            field=f"{SETTINGS_KEY}.descriptions.regex.{pattern}",
            message="regex matches no default in config.yaml",
            fix="Remove the regex, or add a default that it describes. "
            "Optional families may stay unused on purpose.",
        )
        for pattern, regex in compiled.items()
        if not any(regex.fullmatch(leaf) for leaf in leaves)
    ]
