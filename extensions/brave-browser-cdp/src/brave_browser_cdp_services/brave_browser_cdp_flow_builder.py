"""Combine a capture with spec operations into one flow model."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from brave_browser_cdp_services.brave_browser_cdp_operation import Operation
from brave_browser_cdp_services.brave_browser_cdp_route_matcher import RouteMatcher


class FlowBuilder:
    """Build the flow model. Without operations, every API call is unmatched."""

    def build(self, capture: dict[str, Any], operations: Iterable[Operation]) -> dict[str, Any]:
        """Return the model with pages, transitions, matched calls, and unmatched calls."""
        matcher = RouteMatcher(operations)
        calls_by_page: dict[str, list[dict[str, Any]]] = {}
        matched: list[dict[str, Any]] = []
        unmatched: list[dict[str, Any]] = []
        for call in capture.get("api_calls", []):
            page = str(call.get("page", "/"))
            operation = matcher.match(str(call.get("method", "GET")), str(call.get("path", "/")))
            if operation is None:
                unmatched.append(_call_summary(call))
                continue
            entry = {
                **_call_summary(call),
                "operation_id": operation.operation_id,
                "spec_path": operation.path,
                "summary": operation.summary,
                "response_fields": list(operation.response_fields),
            }
            matched.append(entry)
            calls_by_page.setdefault(page, []).append(entry)
        pages = [self._page(page, calls_by_page.get(page["path"], [])) for page in capture.get("pages", [])]
        return {
            "start_path": capture.get("start_path", "/"),
            "pages": pages,
            "transitions": [dict(item) for item in capture.get("transitions", [])],
            "matched_calls": matched,
            "unmatched_calls": unmatched,
        }

    @staticmethod
    def _page(page: dict[str, Any], calls: list[dict[str, Any]]) -> dict[str, Any]:
        elements = page.get("elements", [])
        return {
            "path": page["path"],
            "title": page.get("title", ""),
            "screenshot": page.get("screenshot", ""),
            "fields": [element for element in elements if element.get("kind") == "field"],
            "actions": [element for element in elements if element.get("kind") in ("action", "form")],
            "links": [element for element in elements if element.get("kind") == "link"],
            "api_calls": calls,
        }


def _call_summary(call: dict[str, Any]) -> dict[str, Any]:
    return {
        "page": call.get("page", "/"),
        "method": call.get("method", "GET"),
        "path": call.get("path", "/"),
        "status": call.get("status"),
        "query_keys": list(call.get("query_keys", [])),
        "request_shape": call.get("request_shape"),
        "response_shape": call.get("response_shape"),
    }
