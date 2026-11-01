"""Explicit allowlist of supported markup components."""

from __future__ import annotations

import re

from brave_tui_sdk.registry.component_spec import ComponentSpec

_TAG_RE = re.compile(r"^[a-z][a-z0-9-]*$")


class ComponentRegistry:
    """Map markup tag names to immutable component specifications."""

    def __init__(self, specs: tuple[ComponentSpec, ...] = ()) -> None:
        self._specs: dict[str, ComponentSpec] = {}
        for spec in specs:
            self.register(spec)

    def register(self, spec: ComponentSpec, *, replace: bool = False) -> None:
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
        return self._specs.get(tag.lower())

    def require(self, tag: str) -> ComponentSpec:
        spec = self.get(tag)
        if spec is None:
            raise ValueError(f"Unsupported element <{tag}>.")
        return spec

    def copy(self) -> "ComponentRegistry":
        return ComponentRegistry(tuple(self._specs.values()))

    def tags(self) -> tuple[str, ...]:
        return tuple(sorted(self._specs))
