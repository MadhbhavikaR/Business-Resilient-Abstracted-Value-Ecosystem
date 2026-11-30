"""Argument parser for slash commands that accept optional ``name=value`` tokens."""

from __future__ import annotations

import shlex


def parse_name_value_arguments(
    raw_args: list[str] | str,
    allowed_names: tuple[str, ...],
) -> dict[str, str]:
    """Parse optional name=value arguments.

    Args:
        raw_args: Token list from slash command input, or raw text.
        allowed_names: Accepted argument names.

    Returns:
        Parsed key-value arguments.

    Raises:
        ValueError: One or more tokens are invalid.
    """

    tokens = _tokenize(raw_args)
    allowed = set(allowed_names)
    parsed: dict[str, str] = {}
    for token in tokens:
        if "=" not in token:
            raise ValueError(f"invalid token '{token}'. fix: use name=value tokens only")
        name, value = token.split("=", 1)
        normalized_name = name.strip()
        if normalized_name == "":
            raise ValueError(f"invalid token '{token}'. fix: set a name before '='")
        if normalized_name not in allowed:
            expected = ", ".join(sorted(allowed))
            raise ValueError(f"unknown input '{normalized_name}'. fix: use one of: {expected}")
        if normalized_name in parsed:
            raise ValueError(f"input '{normalized_name}' is repeated. fix: pass it once")
        normalized_value = value.strip()
        if normalized_value == "":
            raise ValueError(f"input '{normalized_name}' is empty. fix: set a value after '='")
        parsed[normalized_name] = normalized_value
    return parsed


def _tokenize(raw_args: list[str] | str) -> tuple[str, ...]:
    """Return tokenized arguments from list or shell string input."""

    if isinstance(raw_args, str):
        try:
            return tuple(shlex.split(raw_args))
        except ValueError as error:
            raise ValueError(
                f"invalid command arguments: {error}. fix: close quotes and use name=value tokens"
            ) from error
    return tuple(str(token) for token in raw_args)
