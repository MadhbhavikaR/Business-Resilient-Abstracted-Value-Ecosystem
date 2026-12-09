"""Specification HTTP call handler tests."""

from __future__ import annotations

import base64
from types import SimpleNamespace
from typing import Any

import pytest
import requests

from brave_workflows.kernel.brave_workflows_cancel_token import CancelToken
from brave_workflows.workflow.brave_workflows_http_step_handler import HttpStepHandler
from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_operation_parser import OperationParser
from brave_workflows.workflow.brave_workflows_operation_reference import OperationReference
from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_workflow_cancelled_error import WorkflowCancelledError
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError
from brave_workflows.workflow.brave_workflows_workflow_timeout_error import WorkflowTimeoutError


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


def _call(arguments: dict[str, Any], deadline_monotonic: float | None = None) -> StepCall:
    return StepCall(
        step_name="request",
        state_name="request",
        operation=OperationReference(OperationKind.HTTP),
        arguments=arguments,
        deadline_monotonic=deadline_monotonic,
    )


def _environment(
    token: CancelToken | None = None,
    *,
    authentications: dict[str, Any] | None = None,
    secrets: dict[str, Any] | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        cancel_token=token or CancelToken(),
        authentications=authentications or {},
        secrets=secrets or {},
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


def test_http_call_bounds_request_timeout_by_remaining_task_deadline(monkeypatch) -> None:
    import brave_workflows.workflow.brave_workflows_http_step_handler as module

    monkeypatch.setattr(module.time, "monotonic", lambda: 10.0)
    session = _Session(_Response())
    handler = HttpStepHandler(session=session, timeout_seconds=30.0)

    handler.handle(
        _call({"method": "get", "endpoint": "https://example.test/status"}, deadline_monotonic=12.5),
        _environment(),
    )

    assert session.calls[0][2]["timeout"] == 2.5


def test_http_call_rejects_expired_deadline_before_dispatch(monkeypatch) -> None:
    import brave_workflows.workflow.brave_workflows_http_step_handler as module

    monkeypatch.setattr(module.time, "monotonic", lambda: 20.0)
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    with pytest.raises(WorkflowTimeoutError, match="exceeded its timeout"):
        handler.handle(
            _call({"method": "get", "endpoint": "https://example.test/status"}, deadline_monotonic=20.0),
            _environment(),
        )

    assert session.calls == []


def test_http_call_rejects_cancelled_run_before_dispatch() -> None:
    token = CancelToken()
    token.cancel()
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    with pytest.raises(WorkflowCancelledError):
        handler.handle(
            _call({"method": "get", "endpoint": "https://example.test/status"}),
            _environment(token),
        )

    assert session.calls == []


def test_http_call_maps_socket_timeout_to_communication_problem_details() -> None:
    class _TimeoutSession:
        def request(self, method: str, url: str, **kwargs: Any) -> _Response:
            raise requests.Timeout("read timed out")

    handler = HttpStepHandler(session=_TimeoutSession())  # type: ignore[arg-type]

    with pytest.raises(WorkflowError) as raised:
        handler.handle(
            _call({"method": "get", "endpoint": "https://example.test/status"}),
            _environment(),
        )

    assert raised.value.type == "https://open-workflow-specification.org/spec/1.0.0/errors/communication"
    assert raised.value.status == 504


@pytest.mark.parametrize("deadline", [True, float("nan"), float("inf"), "12.0"])
def test_http_call_rejects_malformed_deadline_before_dispatch(deadline) -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    with pytest.raises(WorkflowError, match="invalid monotonic deadline"):
        handler.handle(
            _call({"method": "get", "endpoint": "https://example.test/status"}, deadline_monotonic=deadline),
            _environment(),
        )

    assert session.calls == []


def test_http_call_applies_inline_basic_authentication_without_exposing_credentials() -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    handler.handle(
        _call(
            {
                "method": "get",
                "endpoint": {
                    "uri": "https://example.test/private",
                    "authentication": {"basic": {"username": "svc", "password": "top-secret"}},
                },
            }
        ),
        _environment(),
    )

    auth = session.calls[0][2]["auth"]
    assert auth.username == "svc"
    assert auth.password == "top-secret"
    assert "top-secret" not in repr(session.calls[0][2].get("headers", {}))


def test_http_call_applies_bearer_authentication_header() -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    handler.handle(
        _call(
            {
                "method": "get",
                "endpoint": {
                    "uri": "https://example.test/private",
                    "authentication": {"bearer": {"token": "opaque-token"}},
                },
            }
        ),
        _environment(),
    )

    assert session.calls[0][2]["headers"]["Authorization"] == "Bearer opaque-token"


def test_http_call_resolves_reusable_authentication_policy() -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    handler.handle(
        _call(
            {
                "method": "get",
                "endpoint": {"uri": "https://example.test/private", "authentication": {"use": "service"}},
            }
        ),
        _environment(authentications={"service": {"bearer": {"token": "shared-token"}}}),
    )

    assert session.calls[0][2]["headers"]["Authorization"] == "Bearer shared-token"


def test_http_call_resolves_basic_credentials_from_host_secret() -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    handler.handle(
        _call(
            {
                "method": "get",
                "endpoint": {
                    "uri": "https://example.test/private",
                    "authentication": {"basic": {"use": "service-login"}},
                },
            }
        ),
        _environment(secrets={"service-login": {"username": "svc", "password": "secret-from-host"}}),
    )

    assert session.calls[0][2]["auth"].username == "svc"
    assert session.calls[0][2]["auth"].password == "secret-from-host"


@pytest.mark.parametrize(
    "policy",
    [
        {"use": "missing"},
        {"basic": {"username": "svc"}},
        {"basic": {"username": "svc", "password": "x"}, "bearer": {"token": "x"}},
        {"oauth2": {"authority": "https://identity.example.test"}},
    ],
)
def test_http_call_fails_closed_for_unavailable_or_unsupported_authentication(policy) -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    with pytest.raises(WorkflowError):
        handler.handle(
            _call(
                {
                    "method": "get",
                    "endpoint": {
                        "uri": "https://example.test/private",
                        "authentication": policy,
                    },
                }
            ),
            _environment(),
        )

    assert session.calls == []


def test_http_call_rejects_ambiguous_authorization_header_with_auth_policy() -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    with pytest.raises(WorkflowError, match="cannot combine endpoint authentication"):
        handler.handle(
            _call(
                {
                    "method": "get",
                    "endpoint": {
                        "uri": "https://example.test/private",
                        "authentication": {"bearer": {"token": "token"}},
                    },
                    "headers": {"authorization": "Basic conflicting"},
                }
            ),
            _environment(),
        )

    assert session.calls == []


def test_http_call_redacts_bearer_token_from_response_request_projection() -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    result = handler.handle(
        _call(
            {
                "method": "get",
                "endpoint": {
                    "uri": "https://example.test/private",
                    "authentication": {"bearer": {"token": "do-not-leak"}},
                },
                "output": "response",
            }
        ),
        _environment(),
    )

    assert session.calls[0][2]["headers"]["Authorization"] == "Bearer do-not-leak"
    assert result["request"]["headers"]["Authorization"] == "[REDACTED]"
    assert "do-not-leak" not in repr(result)


def test_http_call_applies_digest_authentication() -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    handler.handle(
        _call(
            {
                "method": "get",
                "endpoint": {
                    "uri": "https://example.test/private",
                    "authentication": {"digest": {"username": "svc", "password": "digest-secret"}},
                },
            }
        ),
        _environment(),
    )

    auth = session.calls[0][2]["auth"]
    assert isinstance(auth, requests.auth.HTTPDigestAuth)


def test_http_call_rejects_authorization_header_with_basic_authentication() -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    with pytest.raises(WorkflowError, match="cannot combine endpoint authentication"):
        handler.handle(
            _call(
                {
                    "method": "get",
                    "endpoint": {
                        "uri": "https://example.test/private",
                        "authentication": {"basic": {"username": "svc", "password": "secret"}},
                    },
                    "headers": {"Authorization": "Bearer explicit"},
                }
            ),
            _environment(),
        )

    assert session.calls == []


def test_http_call_rejects_authentication_over_plain_http() -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    with pytest.raises(WorkflowError, match="requires HTTPS") as error:
        handler.handle(
            _call(
                {
                    "method": "get",
                    "endpoint": {
                        "uri": "http://example.test/private",
                        "authentication": {"bearer": {"token": "do-not-send"}},
                    },
                }
            ),
            _environment(),
        )

    assert error.value.status == 400
    assert session.calls == []


def test_http_call_rejects_userinfo_embedded_in_endpoint_uri() -> None:
    session = _Session(_Response())
    handler = HttpStepHandler(session=session)

    with pytest.raises(WorkflowError, match="must not embed user credentials") as error:
        handler.handle(
            _call(
                {
                    "method": "get",
                    "endpoint": "https://user:password@example.test/private",
                }
            ),
            _environment(),
        )

    assert error.value.status == 400
    assert session.calls == []


def test_http_call_disables_redirects_when_endpoint_authentication_is_configured() -> None:
    session = _Session(_Response(status_code=302, content=b""))
    handler = HttpStepHandler(session=session)

    with pytest.raises(WorkflowError, match="credential-bearing redirects are disabled"):
        handler.handle(
            _call(
                {
                    "method": "get",
                    "endpoint": {
                        "uri": "https://example.test/private",
                        "authentication": {"bearer": {"token": "do-not-forward"}},
                    },
                    "redirect": True,
                }
            ),
            _environment(),
        )

    assert session.calls[0][2]["allow_redirects"] is False


def test_http_call_disables_redirects_for_explicit_authorization_header() -> None:
    session = _Session(_Response(status_code=302, content=b""))
    handler = HttpStepHandler(session=session)

    with pytest.raises(WorkflowError, match="credential-bearing redirects are disabled"):
        handler.handle(
            _call(
                {
                    "method": "get",
                    "endpoint": "https://example.test/private",
                    "headers": {"Authorization": "Bearer explicit-secret"},
                    "redirect": True,
                }
            ),
            _environment(),
        )

    assert session.calls[0][2]["allow_redirects"] is False
