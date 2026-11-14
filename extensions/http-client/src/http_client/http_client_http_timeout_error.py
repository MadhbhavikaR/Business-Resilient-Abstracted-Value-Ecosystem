"""Timeout error for the stdlib-backed HTTP client extension."""

from http_client.http_client_http_error import HttpError


class HttpTimeoutError(HttpError):
    """Raised when a request exceeds its configured timeout."""
