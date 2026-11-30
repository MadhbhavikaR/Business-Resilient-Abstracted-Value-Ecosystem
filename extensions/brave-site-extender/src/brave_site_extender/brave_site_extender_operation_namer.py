"""Name captured API calls and their path and query arguments."""

from __future__ import annotations

import re

_NON_WORD = re.compile(r"[^A-Za-z0-9]+")
_BODY_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
_VERBS = {"DELETE": "delete", "POST": "create", "PUT": "update", "PATCH": "update"}


class OperationNamer:
    """Build operation names and argument names from a captured path."""

    def name(self, method: str, path: str) -> str:
        """Return ``<group>_<verb>`` for one method and normalized path.

        The group is the last static path segment. The verb comes from the
        method. A GET that ends in ``{id}`` reads one item, and any other GET
        lists items.
        """
        segments = _segments(path)
        static = [segment for segment in segments if segment != "{id}"]
        group = _safe(static[-1]).lower() if static else "root"
        return f"{group}_{_verb(method.upper(), bool(segments) and segments[-1] == '{id}')}"

    def path_template(self, path: str) -> tuple[str, tuple[str, ...]]:
        """Return the path with named placeholders and the placeholder names.

        Each ``{id}`` takes its name from the static segment before it, for
        example ``/orders/{id}`` becomes ``/orders/{order_id}``.
        """
        names: list[str] = []
        parts: list[str] = []
        previous = "id"
        for segment in _segments(path):
            if segment == "{id}":
                name = _unique(f"{_safe(previous)}_id" if previous != "id" else "id", names)
                names.append(name)
                parts.append("{" + name + "}")
            else:
                previous = _singular(segment)
                parts.append(segment)
        return "/" + "/".join(parts), tuple(names)

    def argument_name(self, raw: str) -> str:
        """Return a CLI-safe argument name for a query key."""
        return _safe(raw) or "query"

    @staticmethod
    def has_body(method: str) -> bool:
        """True when the method may send a JSON body."""
        return method.upper() in _BODY_METHODS


def _segments(path: str) -> list[str]:
    return [segment for segment in path.split("/") if segment]


def _safe(raw: str) -> str:
    return _NON_WORD.sub("_", raw).strip("_")


def _singular(segment: str) -> str:
    if segment.endswith("s") and not segment.endswith(("ss", "us")):
        return segment[:-1]
    return segment


def _unique(name: str, taken: list[str]) -> str:
    candidate = name
    number = 2
    while candidate in taken:
        candidate = f"{name}_{number}"
        number += 1
    return candidate


def _verb(method: str, item: bool) -> str:
    if method in _VERBS:
        return _VERBS[method]
    if method == "GET":
        return "get" if item else "list"
    return method.lower()
