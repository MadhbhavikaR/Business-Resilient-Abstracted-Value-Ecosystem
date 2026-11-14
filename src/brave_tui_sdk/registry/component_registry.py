"""Explicit allowlist of supported markup components."""

from __future__ import annotations

import re

from brave_tui_sdk.registry.component_spec import ComponentSpec

_TAG_RE = re.compile(r"^[a-z][a-z0-9-]*$")


class ComponentRegistry:
    """Map markup tag names to immutable component specifications."""

    def __init__(self, specs: tuple[ComponentSpec, ...] = ()) -> None:
        """Create a registry and register the given component specifications.

        Args:
            specs: Component specifications to register in order. Defaults to none.

        Raises:
            TypeError: If a spec is not a ``ComponentSpec`` or its factory is not callable.
            ValueError: If a spec has an invalid tag or a duplicate tag.

        """
        self._specs: dict[str, ComponentSpec] = {}
        for spec in specs:
            self.register(spec)

    def register(self, spec: ComponentSpec, *, replace: bool = False) -> None:
        """Add a component specification to the registry.

        Args:
            spec: Component specification to add. Its tag must be lowercase, start
                with a letter, and contain only letters, digits, or hyphens.
            replace: If True, overwrite an existing spec with the same tag.

        Raises:
            TypeError: If ``spec`` is not a ``ComponentSpec`` or its factory is not callable.
            ValueError: If the tag is invalid or already registered and ``replace`` is False.

        """
        if not isinstance(spec, ComponentSpec):
            raise TypeError("spec must be a ComponentSpec")
        if not _TAG_RE.fullmatch(spec.tag):
            raise ValueError(f"Invalid component tag {spec.tag!r}.")
        if not callable(spec.factory):
            raise TypeError("component factory must be callable")
        if spec.tag in self._specs and not replace:
            raise ValueError(f"Component {spec.tag!r} is already registered.")
        self._specs[spec.tag] = spec

    def get(self, tag: str) -> ComponentSpec | None:
        """Look up a component specification by tag name.

        Args:
            tag: Tag name. Matching is case-insensitive.

        Returns:
            The matching ``ComponentSpec``, or None if the tag is not registered.

        """
        return self._specs.get(tag.lower())

    def require(self, tag: str) -> ComponentSpec:
        """Look up a component specification and fail if it is missing.

        Args:
            tag: Tag name. Matching is case-insensitive.

        Returns:
            The matching ``ComponentSpec``.

        Raises:
            ValueError: If the tag is not registered.

        """
        spec = self.get(tag)
        if spec is None:
            raise ValueError(f"Unsupported element <{tag}>.")
        return spec

    def copy(self) -> "ComponentRegistry":
        """Create a new registry that holds the same component specifications.

        Returns:
            A new ``ComponentRegistry`` independent of this one.

        """
        return ComponentRegistry(tuple(self._specs.values()))

    def tags(self) -> tuple[str, ...]:
        """List the registered tag names.

        Returns:
            Alphabetically sorted tuple of registered tag names.

        """
        return tuple(sorted(self._specs))
