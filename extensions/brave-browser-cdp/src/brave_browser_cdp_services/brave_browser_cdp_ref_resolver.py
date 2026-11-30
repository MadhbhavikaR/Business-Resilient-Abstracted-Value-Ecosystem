"""Resolve internal ``$ref`` values in a spec document."""

from __future__ import annotations

from typing import Any

_CYCLE_PLACEHOLDER = {"type": "object", "description": "circular reference"}


class RefResolver:
    """Return a copy of a spec with every internal ``$ref`` replaced by its target."""

    def __init__(self, document: dict[str, Any]) -> None:
        """Store the spec document that holds the reference targets."""
        self._root = document

    def resolve(self) -> dict[str, Any]:
        """Return the resolved copy of the document.

        Raises:
            ValueError: A reference is external or does not resolve.
        """
        resolved = self._expand(self._root, ())
        if not isinstance(resolved, dict):
            raise ValueError("spec must be a mapping at the top level. fix: pass a valid spec")
        return resolved

    def _expand(self, node: object, stack: tuple[str, ...]) -> object:
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str):
                if not ref.startswith("#/"):
                    raise ValueError(
                        f"external $ref {ref} is not supported. fix: bundle the spec into one file"
                    )
                if ref in stack:
                    return dict(_CYCLE_PLACEHOLDER)
                return self._expand(self._lookup(ref), (*stack, ref))
            return {key: self._expand(value, stack) for key, value in node.items()}
        if isinstance(node, list):
            return [self._expand(item, stack) for item in node]
        return node

    def _lookup(self, ref: str) -> object:
        node: object = self._root
        for part in ref[2:].split("/"):
            key = part.replace("~1", "/").replace("~0", "~")
            if not isinstance(node, dict) or key not in node:
                raise ValueError(f"$ref {ref} does not resolve. fix: correct the reference in the spec")
            node = node[key]
        return node
