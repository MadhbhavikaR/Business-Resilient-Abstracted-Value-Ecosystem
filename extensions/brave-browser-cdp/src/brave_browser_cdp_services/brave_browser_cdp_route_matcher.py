"""Match a captured API call to a spec operation."""

from __future__ import annotations

from collections.abc import Iterable

from brave_browser_cdp_services.brave_browser_cdp_operation import Operation


class RouteMatcher:
    """Match method and path. Literal segments win over ``{name}`` segments."""

    def __init__(self, operations: Iterable[Operation]) -> None:
        """Store the spec operations."""
        self._operations = tuple(operations)

    def match(self, method: str, path: str) -> Operation | None:
        """Return the most specific operation, or ``None`` when nothing matches."""
        wanted = _segments(path)
        best: Operation | None = None
        best_score = -1
        for operation in self._operations:
            if operation.method != method.upper():
                continue
            template = _segments(operation.path)
            if len(template) != len(wanted):
                continue
            score = 0
            matched = True
            for spec_segment, captured in zip(template, wanted, strict=True):
                if _is_parameter(spec_segment):
                    continue
                if spec_segment != captured:
                    matched = False
                    break
                score += 1
            if matched and score > best_score:
                best, best_score = operation, score
        return best


def _segments(path: str) -> list[str]:
    return [segment for segment in path.split("/") if segment]


def _is_parameter(segment: str) -> bool:
    return segment.startswith("{") and segment.endswith("}")
