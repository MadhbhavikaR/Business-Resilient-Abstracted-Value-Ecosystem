"""Tests for the bounded-redirect HTTP handler module."""

from http_client.http_client_bounded_redirect_handler import _BoundedRedirectHandler


class TestBoundedRedirectHandler:
    """Verify redirect bound configuration behavior."""

    def test_max_redirections_accepts_positive_int(self) -> None:
        handler = _BoundedRedirectHandler(max_redirects=3)

        assert handler.max_redirections == 3

    def test_max_redirections_clamps_negative_values_to_zero(self) -> None:
        handler = _BoundedRedirectHandler(max_redirects=-7)

        assert handler.max_redirections == 0

    def test_max_redirections_coerces_numeric_string(self) -> None:
        handler = _BoundedRedirectHandler(max_redirects="5")

        assert handler.max_redirections == 5
