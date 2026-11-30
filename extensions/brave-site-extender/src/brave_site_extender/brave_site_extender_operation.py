"""One API operation that a generated extension exposes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SiteOperation:
    """Hold the request contract of one captured API call.

    Attributes:
        name: Operation name. It forms the CLI and TUI command suffix.
        method: HTTP method in upper case.
        path_template: Captured path with ``{name}`` placeholders for path parameters.
        path_params: Argument names of the path placeholders, in path order.
        query_params: Pairs of argument name and wire query key.
        has_body: True when the captured request carried a JSON body.
        body_sample: Pretty-printed JSON sample of the captured request body.
        response_sample: Pretty-printed JSON sample of the captured response body.
        pages: Captured page paths that made this call.
        statuses: Distinct HTTP status codes seen in the capture.
    """

    name: str
    method: str
    path_template: str
    path_params: tuple[str, ...]
    query_params: tuple[tuple[str, str], ...]
    has_body: bool
    body_sample: str
    response_sample: str
    pages: tuple[str, ...]
    statuses: tuple[int, ...]
