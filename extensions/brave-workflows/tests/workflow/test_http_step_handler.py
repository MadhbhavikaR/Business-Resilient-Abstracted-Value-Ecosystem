"""Specification HTTP call handler tests."""

from __future__ import annotations

import base64
from typing import Any

import pytest

from brave_workflows.workflow.brave_workflows_http_step_handler import HttpStepHandler
from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_operation_parser import OperationParser
from brave_workflows.workflow.brave_workflows_operation_reference import OperationReference
from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class _Response:
    def __init__(
        self,
        status_code: int = 200,
        content: bytes = b'{"ok": true}',
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.content = content
        self.headers = headers or {"Content-Type": "application/json"}
        self.text = content.decode("utf-8")

    def json(self) -> Any:
        import json

        return json.loads(self.content)


class _Session:
    def __init__(self, response: _Response) -> None:
        self.response = response
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    def request(self, method: str, url: str, **kwargs: Any) -> _Response:
        self.calls.append((method, url, kwargs))
        return self.response


def _call(arguments: dict[str, Any]) -> StepCall:
    return StepCall(
        step_name="request",
        state_name="request",
        operation=OperationReference(OperationKind.HTTP),
        arguments=arguments,
    )


def test_operation_parser_accepts_standard_http_call_target() -> None:
    assert OperationParser().parse("http").kind is OperationKind.HTTP


def test_http_call_returns_deserialized_content_and_request_details() -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    result = handler.handle(
        _call(
            {
                "method": "get",
                "endpoint": "https://example.test/resource",
                "headers": {"Accept": "application/json"},
                "query": {"page": 2},
            }
        ),
        None,  # type: ignore[arg-type]
    )

    assert result == {"ok": True}
    method, url, kwargs = session.calls[0]
    assert method == "GET"
    assert url == "https://example.test/resource"
    assert kwargs["params"] == {"page": 2}
    assert kwargs["allow_redirects"] is False
    assert kwargs["timeout"] == 30.0


def test_http_call_response_mode_matches_specification_response_shape() -> None:
    handler = HttpStepHandler(session=_Session(_Response()))
    result = handler.handle(
        _call(
            {
                "method": "post",
                "endpoint": {"uri": "https://example.test/resource"},
                "body": {"name": "BRAVE"},
                "output": "response",
            }
        ),
        None,  # type: ignore[arg-type]
    )

    assert result == {
        "request": {
            "method": "POST",
            "uri": "https://example.test/resource",
            "headers": {},
        },
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "content": {"ok": True},
    }


def test_http_call_raw_mode_returns_base64_encoded_content() -> None:
    response = _Response(content=b"binary")
    handler = HttpStepHandler(session=_Session(response))

    result = handler.handle(
        _call(
            {
                "method": "get",
                "endpoint": "https://example.test/file",
                "output": "raw",
            }
        ),
        None,  # type: ignore[arg-type]
    )

    assert result == base64.b64encode(b"binary").decode("ascii")


def test_http_call_rejects_redirect_status_by_default() -> None:
    session = _Session(_Response(status_code=302, content=b""))
    handler = HttpStepHandler(session=session)

    with pytest.raises(WorkflowError, match="status 302"):
        handler.handle(
            _call({"method": "get", "endpoint": "https://example.test/redirect"}),
            None,  # type: ignore[arg-type]
        )


def test_http_call_rejects_endpoint_authentication_until_auth_port_is_wired() -> None:
    handler = HttpStepHandler(session=_Session(_Response()))

    with pytest.raises(WorkflowError, match="authentication is not configured"):
        handler.handle(
            _call(
                {
                    "method": "get",
                    "endpoint": {
                        "uri": "https://example.test/private",
                        "authentication": {"use": "private"},
                    },
                }
            ),
            None,  # type: ignore[arg-type]
        )
