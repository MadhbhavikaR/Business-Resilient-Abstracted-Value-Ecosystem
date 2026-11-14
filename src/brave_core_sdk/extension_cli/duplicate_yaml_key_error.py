"""YAML error raised when one mapping sets the same key twice."""

from __future__ import annotations

import yaml


class DuplicateYamlKeyError(yaml.YAMLError):
    """A YAML mapping repeats a key, so one value would be lost silently.

    Attributes:
        key: The repeated key as written in the file.
        line: The 1-based line of the second occurrence.
        first_line: The 1-based line of the first occurrence.

    """

    def __init__(self, key: str, line: int, first_line: int) -> None:
        """Store the repeated key and the lines where it appears."""
        super().__init__(f"duplicate key {key!r} at line {line} (first set at line {first_line})")
        self.key = key
        self.line = line
        self.first_line = first_line
