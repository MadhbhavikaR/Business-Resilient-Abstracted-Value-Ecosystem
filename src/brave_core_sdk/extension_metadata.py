"""Extension metadata normalization helpers for SDK contracts."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class ExtensionMetadata:
    """Immutable normalized extension metadata payload."""

    name: str
    version: str
    capabilities: frozenset[str]
    input_types: tuple[str, ...]
    output_types: tuple[str, ...]
    prerequisites: tuple[str, ...]

    @classmethod
    def from_inputs(
        cls,
        *,
        name: str,
        version: str,
        capabilities: Iterable[str],
        input_types: Iterable[str],
        output_types: Iterable[str],
        prerequisites: Iterable[str],
    ) -> "ExtensionMetadata":
        """Build metadata from iterables, normalising each collection to a tuple or frozenset.

        Args:
            name: Extension name.
            version: Extension version string.
            capabilities: Capabilities the extension provides.
            input_types: Bus input type names the extension accepts.
            output_types: Bus output type names the extension publishes.
            prerequisites: Capabilities required before the extension starts.

        Returns:
            An immutable ``ExtensionMetadata`` instance.

        """
        cls._validate_non_empty_text(name, "name")
        cls._validate_non_empty_text(version, "version")
        return cls(
            name=name,
            version=version,
            capabilities=frozenset(capabilities),
            input_types=tuple(input_types),
            output_types=tuple(output_types),
            prerequisites=tuple(prerequisites),
        )

    @staticmethod
    def _validate_non_empty_text(value: object, field_name: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must be a non-empty string")
