"""Tests for HttpRequestComposer request building behavior."""

from __future__ import annotations

import gzip
import json

import pytest

from brave_http_client.brave_http_client_http_request_composer import HttpRequestComposer


def test_compose_rejects_multiple_body_inputs() -> None:
    composer = HttpRequestComposer()

    with pytest.raises(ValueError, match="pass only one of"):
        composer.compose(
            json_body={"a": 1},
            form_body={"b": 2},
            body=None,
            content_type=None,
            headers=None,
            accept_compression=True,
            compress_request=False,
            propagate_headers_from=None,
            propagate_header_names=None,
        )


def test_compose_builds_json_payload_with_headers() -> None:
    composer = HttpRequestComposer()

    payload, headers = composer.compose(
        json_body={"ok": True},
        form_body=None,
        body=None,
        content_type=None,
        headers={"X-Trace": "abc"},
        accept_compression=True,
        compress_request=False,
        propagate_headers_from={"Authorization": "Bearer token"},
        propagate_header_names=["Authorization"],
    )

    assert payload is not None
    assert json.loads(payload.decode("utf-8")) == {"ok": True}
    assert headers["Accept"] == "application/json"
    assert headers["Content-Type"] == "application/json"
    assert headers["X-Trace"] == "abc"
    assert headers["Authorization"] == "Bearer token"
    assert headers["Accept-Encoding"] == "gzip"


def test_compose_can_compress_payload() -> None:
    composer = HttpRequestComposer()

    payload, headers = composer.compose(
        json_body={"hello": "world"},
        form_body=None,
        body=None,
        content_type=None,
        headers=None,
        accept_compression=False,
        compress_request=True,
        propagate_headers_from=None,
        propagate_header_names=None,
    )

    assert payload is not None
    assert headers["Content-Encoding"] == "gzip"
    assert json.loads(gzip.decompress(payload).decode("utf-8")) == {"hello": "world"}
