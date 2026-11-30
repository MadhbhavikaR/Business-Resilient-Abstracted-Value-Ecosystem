"""Headless CLI commands for the brave-http-client extension."""

from __future__ import annotations

from brave_core_sdk import CliCommand, CliParameter, CliResult

from brave_http_client.brave_http_client_http_client import HttpClient
from brave_http_client.brave_http_client_http_response import HttpResponse

HTTP_CLIENT_CALLER = "brave-http-client"
_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
_EXIT_HTTP_ERROR = 1


class HttpCliCommands:
    """Build the brave-http-client CLI commands. The shared HTTP client does the work."""

    def __init__(self, client: HttpClient) -> None:
        self._client = client

    def commands(self) -> tuple[CliCommand, ...]:
        path = CliParameter(
            name="path",
            description="Path appended to the configured base URL",
            required=True,
            positional=True,
        )
        return (
            CliCommand(
                name="http:get",
                summary="Send a GET request through the shared http.client service",
                parameters=(path,),
                handler=self._get,
            ),
            CliCommand(
                name="http:request",
                summary="Send a request with any supported method and an optional body",
                parameters=(
                    CliParameter(
                        name="method",
                        description="HTTP method",
                        required=True,
                        positional=True,
                        choices=_METHODS,
                    ),
                    path,
                    CliParameter(
                        name="body",
                        description="Raw request body text. Omit for no body",
                    ),
                    CliParameter(
                        name="content_type",
                        description=("Content-Type header for the body, for example application/json"),
                    ),
                ),
                handler=self._request,
            ),
        )

    def _get(self, args: dict[str, str]) -> CliResult:
        return self._result(self._client.get(args["path"], caller=HTTP_CLIENT_CALLER))

    def _request(self, args: dict[str, str]) -> CliResult:
        response = self._client.request(
            args["method"],
            args["path"],
            caller=HTTP_CLIENT_CALLER,
            body=args.get("body") or None,
            content_type=args.get("content_type") or None,
        )
        return self._result(response)

    @staticmethod
    def _result(response: HttpResponse) -> CliResult:
        return CliResult(
            text=response.text,
            data={
                "status": response.status,
                "headers": dict(response.headers),
                "body": response.text,
            },
            exit_code=0 if response.ok else _EXIT_HTTP_ERROR,
        )
