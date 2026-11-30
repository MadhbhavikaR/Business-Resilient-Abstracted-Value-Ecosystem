"""Timeout error for the stdlib-backed HTTP client extension."""

from brave_http_client.brave_http_client_http_error import HttpError


class HttpTimeoutError(HttpError):
    """Raised when a request exceeds its configured timeout."""
