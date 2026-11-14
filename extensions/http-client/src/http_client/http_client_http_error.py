"""Base error for the stdlib-backed HTTP client extension."""


class HttpError(Exception):
    """Raised when an HTTP request fails or is misconfigured."""
