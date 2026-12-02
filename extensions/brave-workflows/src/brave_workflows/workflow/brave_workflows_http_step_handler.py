"""Specification 1.0 HTTP call task executor."""

from __future__ import annotations

import base64
from typing import Any

import requests

from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_step_environment import StepEnvironment
from brave_workflows.workflow.brave_workflows_step_handler import StepHandler
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

_COMMUNICATION_ERROR = "https://serverlessworkflow.io/spec/1.0.0/errors/communication"


class HttpStepHandler(StepHandler):
    """Execute the normative `call: http` task using an injectable HTTP session."""

    def __init__(
        self,
        session: requests.Session | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        self._session = session or requests.Session()
        self._timeout_seconds = timeout_seconds

    @property
    def kind(self) -> OperationKind:
        """Return the standard HTTP call kind."""
        return OperationKind.HTTP

    def handle(self, call: StepCall, env: StepEnvironment) -> Any:
        """Send the HTTP request and return the selected specification output."""
        arguments = call.arguments
        method = arguments.get("method")
        endpoint = self._endpoint_uri(arguments.get("endpoint"))
        if not isinstance(method, str) or not method.strip():
            raise WorkflowError(f"HTTP task '{call.step_name}' requires a non-empty method")

        headers = arguments.get("headers") or {}
        query = arguments.get("query") or {}
        if not isinstance(headers, dict) or not isinstance(query, dict):
            raise WorkflowError(f"HTTP task '{call.step_name}' headers and query must be objects")

        body = arguments.get("body")
        request: dict[str, Any] = {
            "method": method.upper(),
            "uri": endpoint,
            "headers": headers,
        }
        request_kwargs: dict[str, Any] = {
            "headers": headers,
            "params": query,
            "allow_redirects": bool(arguments.get("redirect", False)),
            "timeout": self._timeout_seconds,
        }
        if body is not None:
            if isinstance(body, str | bytes):
                request_kwargs["data"] = body
            else:
                request_kwargs["json"] = body

        try:
            response = self._session.request(method.upper(), endpoint, **request_kwargs)
        except requests.RequestException as error:
            raise WorkflowError(
                f"{_COMMUNICATION_ERROR}: HTTP request for task '{call.step_name}' failed: {error}"
            ) from error

        allow_redirects = bool(arguments.get("redirect", False))
        accepted = 200 <= response.status_code < (400 if allow_redirects else 300)
        if not accepted:
            raise WorkflowError(
                f"{_COMMUNICATION_ERROR}: HTTP task '{call.step_name}' received "
                f"status {response.status_code}"
            )

        content = self._response_content(response)
        output_mode = str(arguments.get("output") or "content")
        if output_mode == "raw":
            return base64.b64encode(response.content).decode("ascii")
        if output_mode == "content":
            return content
        if output_mode == "response":
            return {
                "request": request,
                "statusCode": response.status_code,
                "headers": dict(response.headers),
                "content": content,
            }
        raise WorkflowError(
            f"HTTP task '{call.step_name}' has unsupported output mode '{output_mode}'"
        )

    @staticmethod
    def _endpoint_uri(endpoint: Any) -> str:
        if isinstance(endpoint, str):
            return endpoint
        if isinstance(endpoint, dict):
            uri = endpoint.get("uri")
            if endpoint.get("authentication") is not None:
                raise WorkflowError(
                    "HTTP endpoint authentication is not configured in the current runtime"
                )
            if isinstance(uri, str) and uri.strip():
                return uri
        raise WorkflowError("HTTP task endpoint must be a URI string or an endpoint object with uri")

    @staticmethod
    def _response_content(response: requests.Response) -> Any:
        content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if not response.content:
            return None
        if content_type == "application/json" or content_type.endswith("+json"):
            try:
                return response.json()
            except requests.JSONDecodeError:
                return base64.b64encode(response.content).decode("ascii")
        if content_type.startswith("text/"):
            return response.text
        return base64.b64encode(response.content).decode("ascii")
