"""Build the list of operations from a resolved spec document."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from brave_browser_cdp_services.brave_browser_cdp_operation import Operation

_HTTP_METHODS = ("get", "put", "post", "delete", "patch", "head", "options")


class OpenApiIndex:
    """List the operations of an OpenAPI 3.x or Swagger 2.0 document."""

    def __init__(self, document: dict[str, Any]) -> None:
        """Store the resolved spec document."""
        self._document = document

    def operations(self) -> tuple[Operation, ...]:
        """Return every operation with its full path.

        Raises:
            ValueError: The spec has no ``paths`` mapping.
        """
        paths = self._document.get("paths")
        if not isinstance(paths, dict):
            raise ValueError("spec has no paths mapping. fix: pass a spec that lists its endpoints")
        base = self._base_path()
        operations: list[Operation] = []
        for template, item in paths.items():
            if not isinstance(item, dict):
                continue
            for method in _HTTP_METHODS:
                operation = item.get(method)
                if not isinstance(operation, dict):
                    continue
                operations.append(
                    Operation(
                        method=method.upper(),
                        path=_join(base, str(template)),
                        operation_id=str(operation.get("operationId", "")),
                        summary=str(operation.get("summary", "")),
                        response_fields=_response_fields(operation),
                    )
                )
        return tuple(operations)

    def _base_path(self) -> str:
        if "swagger" in self._document:
            return str(self._document.get("basePath") or "")
        servers = self._document.get("servers")
        if isinstance(servers, list) and servers and isinstance(servers[0], dict):
            return urlparse(str(servers[0].get("url", ""))).path
        return ""


def _join(base: str, template: str) -> str:
    joined = base.rstrip("/") + template
    if len(joined) > 1:
        joined = joined.rstrip("/")
    return joined or "/"


def _response_fields(operation: dict[str, Any]) -> tuple[str, ...]:
    responses = operation.get("responses")
    if not isinstance(responses, dict):
        return ()
    success = sorted((str(key), value) for key, value in responses.items() if str(key).startswith("2"))
    if not success:
        return ()
    response = success[0][1]
    if not isinstance(response, dict):
        return ()
    schema = _json_schema(response)
    if schema.get("type") == "array" and isinstance(schema.get("items"), dict):
        schema = schema["items"]
    properties = schema.get("properties")
    if not isinstance(properties, dict):
        return ()
    return tuple(sorted(str(name) for name in properties))


def _json_schema(response: dict[str, Any]) -> dict[str, Any]:
    if isinstance(response.get("schema"), dict):
        return response["schema"]
    content = response.get("content")
    if isinstance(content, dict):
        media = content.get("application/json")
        if isinstance(media, dict) and isinstance(media.get("schema"), dict):
            return media["schema"]
    return {}
