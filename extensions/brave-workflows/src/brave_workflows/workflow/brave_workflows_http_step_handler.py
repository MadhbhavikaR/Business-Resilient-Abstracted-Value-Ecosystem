"""Specification 1.0 HTTP call task executor."""

from __future__ import annotations

import base64
import math
import time
from typing import Any
from urllib.parse import urlsplit

import requests
from requests.auth import HTTPBasicAuth, HTTPDigestAuth

from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_step_environment import StepEnvironment
from brave_workflows.workflow.brave_workflows_step_handler import StepHandler
from brave_workflows.workflow.brave_workflows_workflow_cancelled_error import WorkflowCancelledError
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError
from brave_workflows.workflow.brave_workflows_workflow_timeout_error import WorkflowTimeoutError

_COMMUNICATION_ERROR = "https://open-workflow-specification.org/spec/1.0.0/errors/communication"
_AUTHENTICATION_ERROR = "https://serverlessworkflow.io/spec/1.0.0/errors/authentication"
_VALIDATION_ERROR = "https://serverlessworkflow.io/spec/1.0.0/errors/validation"


class HttpStepHandler(StepHandler):
    """Execute the normative `call: http` task using an injectable HTTP session."""

    def __init__(
        self,
        session: requests.Session | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)):
            raise ValueError("HTTP timeout_seconds must be a finite positive number")
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("HTTP timeout_seconds must be a finite positive number")
        self._session = session or requests.Session()
        self._timeout_seconds = float(timeout_seconds)

    @property
    def kind(self) -> OperationKind:
        """Return the standard HTTP call kind."""
        return OperationKind.HTTP

    def handle(self, call: StepCall, env: StepEnvironment) -> Any:
        """Send the HTTP request and return the selected specification output."""
        self._check_runtime(call, env)
        arguments = call.arguments
        method = arguments.get("method")
        raw_endpoint = arguments.get("endpoint")
        endpoint = self._endpoint_uri(raw_endpoint)
        if not isinstance(method, str) or not method.strip():
            raise WorkflowError(f"HTTP task '{call.step_name}' requires a non-empty method")

        headers = arguments.get("headers") or {}
        query = arguments.get("query") or {}
        if not isinstance(headers, dict) or not isinstance(query, dict):
            raise WorkflowError(f"HTTP task '{call.step_name}' headers and query must be objects")
        headers = dict(headers)
        authentication, request_auth = self._resolve_authentication(
            raw_endpoint if isinstance(raw_endpoint, dict) else {}, env, call.step_name
        )
        parsed_endpoint = urlsplit(endpoint)
        if parsed_endpoint.username is not None or parsed_endpoint.password is not None:
            raise WorkflowError(
                f"HTTP task '{call.step_name}' endpoint must not embed user credentials",
                error_type=_VALIDATION_ERROR,
                status=400,
                title="Workflow Validation Error",
            )
        if authentication is not None and parsed_endpoint.scheme.lower() != "https":
            raise WorkflowError(
                f"HTTP task '{call.step_name}' requires HTTPS when endpoint authentication is configured",
                error_type=_VALIDATION_ERROR,
                status=400,
                title="Insecure Authentication Transport",
            )
        if authentication is not None:
            if any(str(name).lower() == "authorization" for name in headers):
                raise WorkflowError(
                    f"HTTP task '{call.step_name}' cannot combine endpoint authentication "
                    "with an Authorization header",
                    error_type=_VALIDATION_ERROR,
                    status=400,
                    title="Workflow Validation Error",
                )
            if authentication[0] == "bearer":
                headers["Authorization"] = f"Bearer {authentication[1]}"

        body = arguments.get("body")
        request: dict[str, Any] = {
            "method": method.upper(),
            "uri": endpoint,
            "headers": {
                name: "[REDACTED]" if str(name).lower() == "authorization" else value
                for name, value in headers.items()
            },
        }
        credential_bearing = authentication is not None or any(
            str(name).lower() == "authorization" for name in headers
        )
        redirect_requested = bool(arguments.get("redirect", False))
        request_kwargs: dict[str, Any] = {
            "headers": headers,
            "params": query,
            # Requests can strip Authorization on cross-origin redirects, but
            # auth handlers and future transports may reapply credentials.
            # Fail closed until the adapter can validate every redirect hop.
            "allow_redirects": redirect_requested and not credential_bearing,
            "timeout": self._effective_timeout(call),
        }
        if request_auth is not None:
            request_kwargs["auth"] = request_auth
        if body is not None:
            if isinstance(body, str | bytes):
                request_kwargs["data"] = body
            else:
                request_kwargs["json"] = body

        try:
            response = self._session.request(method.upper(), endpoint, **request_kwargs)
        except requests.Timeout as error:
            self._check_deadline(call)
            raise WorkflowError(
                f"{_COMMUNICATION_ERROR}: HTTP request for task '{call.step_name}' timed out: {error}",
                error_type=_COMMUNICATION_ERROR,
                status=504,
                title="HTTP Communication Timeout",
            ) from error
        except requests.RequestException as error:
            raise WorkflowError(
                f"{_COMMUNICATION_ERROR}: HTTP request for task '{call.step_name}' failed: {error}",
                error_type=_COMMUNICATION_ERROR,
                status=502,
                title="HTTP Communication Error",
            ) from error

        self._check_runtime(call, env)
        if credential_bearing and redirect_requested and 300 <= response.status_code < 400:
            raise WorkflowError(
                f"{_COMMUNICATION_ERROR}: HTTP task '{call.step_name}' received a redirect "
                "while credentials were present; automatic credential-bearing redirects are disabled",
                error_type=_COMMUNICATION_ERROR,
                status=502,
                title="HTTP Redirect Rejected",
            )
        allow_redirects = redirect_requested
        accepted = 200 <= response.status_code < (400 if allow_redirects else 300)
        if not accepted:
            raise WorkflowError(
                f"{_COMMUNICATION_ERROR}: HTTP task '{call.step_name}' received "
                f"status {response.status_code}",
                error_type=_COMMUNICATION_ERROR,
                status=502,
                title="HTTP Communication Error",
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
        raise WorkflowError(f"HTTP task '{call.step_name}' has unsupported output mode '{output_mode}'")

    @staticmethod
    def _deadline(call: StepCall) -> float | None:
        deadline = call.deadline_monotonic
        if deadline is None:
            return None
        if (
            isinstance(deadline, bool)
            or not isinstance(deadline, (int, float))
            or not math.isfinite(deadline)
        ):
            raise WorkflowError(f"HTTP task '{call.step_name}' has an invalid monotonic deadline")
        return float(deadline)

    def _effective_timeout(self, call: StepCall) -> float:
        """Bound the socket timeout by the remaining workflow/task deadline."""
        deadline = self._deadline(call)
        if deadline is None:
            return self._timeout_seconds
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise WorkflowTimeoutError(f"task '{call.step_name}' exceeded its timeout")
        return min(self._timeout_seconds, remaining)

    @classmethod
    def _check_deadline(cls, call: StepCall) -> None:
        deadline = cls._deadline(call)
        if deadline is not None and time.monotonic() >= deadline:
            raise WorkflowTimeoutError(f"task '{call.step_name}' exceeded its timeout")

    @classmethod
    def _check_runtime(cls, call: StepCall, env: StepEnvironment) -> None:
        cancel_token = getattr(env, "cancel_token", None)
        if cancel_token is not None and cancel_token.is_cancelled:
            raise WorkflowCancelledError("workflow run was cancelled")
        cls._check_deadline(call)

    @staticmethod
    def _resolve_authentication(
        endpoint: dict[str, Any], env: StepEnvironment, task_name: str
    ) -> tuple[tuple[str, str | None] | None, Any | None]:
        """Resolve the HTTP endpoint's inline or named Basic/Bearer/Digest policy.

        Secret-backed Basic credentials are looked up only in host-injected run
        secrets; workflow documents never supply secret values through this path.
        """
        policy = endpoint.get("authentication")
        if policy is None:
            return None, None
        if not isinstance(policy, dict):
            raise WorkflowError(
                f"HTTP task '{task_name}' authentication must be an object",
                error_type=_VALIDATION_ERROR,
                status=400,
                title="Workflow Validation Error",
            )
        if "use" in policy:
            name = policy.get("use")
            if not isinstance(name, str) or not name:
                raise WorkflowError(
                    f"HTTP task '{task_name}' authentication use must name a reusable policy",
                    error_type=_VALIDATION_ERROR,
                    status=400,
                    title="Workflow Validation Error",
                )
            policy = env.authentications.get(name)
            if not isinstance(policy, dict):
                raise WorkflowError(
                    f"HTTP task '{task_name}' references an unknown authentication policy",
                    error_type=_VALIDATION_ERROR,
                    status=400,
                    title="Workflow Validation Error",
                )
            if "use" in policy:
                raise WorkflowError(
                    f"HTTP task '{task_name}' reusable authentication policies "
                    "cannot reference another policy",
                    error_type=_VALIDATION_ERROR,
                    status=400,
                    title="Workflow Validation Error",
                )

        supported_schemes = ("basic", "bearer", "digest", "certificate", "oauth2", "oidc")
        schemes = [name for name in supported_schemes if name in policy]
        if len(schemes) != 1:
            raise WorkflowError(
                f"HTTP task '{task_name}' authentication must select exactly one scheme",
                error_type=_VALIDATION_ERROR,
                status=400,
                title="Workflow Validation Error",
            )
        scheme = schemes[0]
        config = policy[scheme]
        if not isinstance(config, dict):
            raise WorkflowError(
                f"HTTP task '{task_name}' authentication scheme configuration must be an object",
                error_type=_VALIDATION_ERROR,
                status=400,
                title="Workflow Validation Error",
            )
        if scheme == "basic":
            if "use" in config:
                secret_name = config.get("use")
                secret = env.secrets.get(secret_name) if isinstance(secret_name, str) else None
                if not isinstance(secret, dict):
                    raise WorkflowError(
                        f"HTTP task '{task_name}' Basic authentication secret is unavailable",
                        error_type=_AUTHENTICATION_ERROR,
                        status=401,
                        title="Authentication Failed",
                    )
                username, password = secret.get("username"), secret.get("password")
            else:
                username, password = config.get("username"), config.get("password")
            if not isinstance(username, str) or not username or not isinstance(password, str) or not password:
                raise WorkflowError(
                    f"HTTP task '{task_name}' Basic authentication credentials are incomplete",
                    error_type=_AUTHENTICATION_ERROR,
                    status=401,
                    title="Authentication Failed",
                )
            return ("basic", None), HTTPBasicAuth(username, password)
        if scheme == "bearer":
            token = config.get("token")
            if not isinstance(token, str) or not token:
                raise WorkflowError(
                    f"HTTP task '{task_name}' Bearer authentication token is unavailable",
                    error_type=_AUTHENTICATION_ERROR,
                    status=401,
                    title="Authentication Failed",
                )
            return ("bearer", token), None
        if scheme == "digest":
            username, password = config.get("username"), config.get("password")
            if not isinstance(username, str) or not username or not isinstance(password, str) or not password:
                raise WorkflowError(
                    f"HTTP task '{task_name}' Digest authentication credentials are incomplete",
                    error_type=_AUTHENTICATION_ERROR,
                    status=401,
                    title="Authentication Failed",
                )
            return ("digest", None), HTTPDigestAuth(username, password)
        raise WorkflowError(
            f"HTTP task '{task_name}' authentication scheme '{scheme}' is not supported by this adapter",
            error_type=_VALIDATION_ERROR,
            status=400,
            title="Unsupported Authentication Scheme",
        )

    @staticmethod
    def _endpoint_uri(endpoint: Any) -> str:
        if isinstance(endpoint, str):
            return endpoint
        if isinstance(endpoint, dict):
            uri = endpoint.get("uri")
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
            except ValueError:
                return base64.b64encode(response.content).decode("ascii")
        if content_type.startswith("text/"):
            return response.text
        return base64.b64encode(response.content).decode("ascii")
