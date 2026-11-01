"""Connection error for the stdlib-backed HTTP client extension."""

from http_error import HttpError


class HttpConnectionError(HttpError):
    """Raised when a request cannot be completed (refused, DNS, reset...)."""
