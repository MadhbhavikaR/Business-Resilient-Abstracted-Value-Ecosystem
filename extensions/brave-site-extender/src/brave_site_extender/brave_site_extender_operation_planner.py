"""Plan operations from the matched and unmatched calls in ``analysis.yaml``."""

from __future__ import annotations

import json

from brave_site_extender.brave_site_extender_operation import SiteOperation
from brave_site_extender.brave_site_extender_operation_namer import OperationNamer
from brave_site_extender.brave_site_extender_sample_body import SampleBody


class OperationPlanner:
    """Merge captured calls into one operation per method and path."""

    def __init__(self, namer: OperationNamer, samples: SampleBody) -> None:
        self._namer = namer
        self._samples = samples

    def plan(self, calls: list[dict]) -> list[SiteOperation]:
        """Return operations in first-seen order, with unique names."""
        grouped: dict[tuple[str, str], list[dict]] = {}
        for call in calls:
            key = (str(call["method"]).upper(), str(call["path"]))
            grouped.setdefault(key, []).append(call)

        operations: list[SiteOperation] = []
        taken: list[str] = []
        for (method, path), group in grouped.items():
            template, path_params = self._namer.path_template(path)
            name = _unique(self._namer.name(method, path), taken)
            taken.append(name)
            request_shape = _first_shape(group, "request_shape")
            has_body = request_shape is not None and self._namer.has_body(method)
            operations.append(
                SiteOperation(
                    name=name,
                    method=method,
                    path_template=template,
                    path_params=path_params,
                    query_params=_query_params(group, self._namer, path_params, has_body),
                    has_body=has_body,
                    body_sample=_dump(self._samples.from_shape(request_shape)) if has_body else "",
                    response_sample=_dump(self._samples.from_shape(_first_shape(group, "response_shape"))),
                    pages=tuple(_ordered_pages(group)),
                    statuses=tuple(sorted({int(c["status"]) for c in group if c.get("status")})),
                )
            )
        return operations


def _first_shape(group: list[dict], key: str) -> object:
    for call in group:
        if call.get(key) is not None:
            return call[key]
    return None


def _query_params(
    group: list[dict], namer: OperationNamer, path_params: tuple[str, ...], has_body: bool
) -> tuple[tuple[str, str], ...]:
    taken = set(path_params) | ({"body_json"} if has_body else set())
    pairs: list[tuple[str, str]] = []
    seen_wire: set[str] = set()
    for call in group:
        for wire in call.get("query_keys") or []:
            if wire in seen_wire:
                continue
            seen_wire.add(wire)
            arg = _unique(namer.argument_name(str(wire)), [name for name, _ in pairs] + list(taken))
            pairs.append((arg, str(wire)))
    return tuple(pairs)


def _ordered_pages(group: list[dict]) -> list[str]:
    pages: list[str] = []
    for call in group:
        page = str(call.get("page", ""))
        if page and page not in pages:
            pages.append(page)
    return pages


def _unique(name: str, taken: list[str] | set[str]) -> str:
    candidate = name
    number = 2
    while candidate in taken:
        candidate = f"{name}_{number}"
        number += 1
    return candidate


def _dump(value: object) -> str:
    if value is None:
        return ""
    return json.dumps(value, indent=2, sort_keys=True)
