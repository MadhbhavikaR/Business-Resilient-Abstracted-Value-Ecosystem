"""Tests for the no-redirect HTTP handler module."""

from http_client.http_client_no_redirect_handler import _NoRedirectHandler


class TestNoRedirectHandler:
    """Verify redirect blocking behavior."""

    def test_redirect_request_returns_none(self) -> None:
        handler = _NoRedirectHandler()
        result = handler.redirect_request(
            req=None,
            fp=None,
            code=302,
            msg="Found",
            headers={},
            newurl="https://example.com/next",
        )

        assert result is None
