"""Immutable resolved platform configuration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Config:
    """Resolved configuration as flat dotted keys with per-key sources.

    ``values`` maps a dotted key (for example ``"db.host"``) to its
    effective value; ``sources`` maps the same keys to the name of the
    layer that provided the winning value. Keys are never nested — use
    :meth:`as_dict` to rebuild a nested mapping for consumers that prefer
    it. Instances are immutable.
    """

    values: dict[str, Any]
    sources: dict[str, str] = field(default_factory=dict)

    def get(self, key: str, default: Any = None) -> Any:
        """Value for an exact dotted key, or ``default`` when absent."""
        return self.values.get(key, default)

    def has(self, key: str) -> bool:
        """Whether the exact dotted key is configured."""
        return key in self.values

    @property
    def keys(self) -> tuple[str, ...]:
        """All configured keys in insertion order."""
        return tuple(self.values)

    def source_of(self, key: str) -> str | None:
        """Name of the layer providing a key's value, or None if unknown."""
        return self.sources.get(key)

    def section(self, prefix: str) -> dict[str, Any]:
        """Flat sub-mapping of keys under ``prefix`` (prefix stripped).

        The prefix must be a non-empty string; unknown prefixes yield an
        empty dict. Order follows the full key order.
        """
        if not isinstance(prefix, str) or not prefix:
            raise ValueError("section prefix must be a non-empty string")
        needle = f"{prefix}."
        return {
            key[len(needle) :]: value
            for key, value in self.values.items()
            if key.startswith(needle)
        }

    def as_dict(self) -> dict[str, Any]:
        """Nested mapping rebuilt from dotted keys.

        Raises ValueError when one key is both a leaf and an intermediate
        node (for example ``"a"`` alongside ``"a.b"``).
        """
        nested: dict[str, Any] = {}
        for key, value in self.values.items():
            parts = key.split(".")
            node = nested
            for part in parts[:-1]:
                child = node.get(part)
                if child is None:
                    child = {}
                    node[part] = child
                elif not isinstance(child, dict):
                    raise ValueError(f"config keys conflict at '{part}': leaf and parent")
                node = child
            leaf = parts[-1]
            existing = node.get(leaf)
            if isinstance(existing, dict):
                raise ValueError(f"config key '{key}' conflicts with a nested key")
            node[leaf] = value
        return nested
