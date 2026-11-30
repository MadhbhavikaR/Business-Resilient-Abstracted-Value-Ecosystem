"""Tests for per-request proxy routing of brave-http-client calls."""

import pytest

from brave_http_client.brave_http_client_http_connection_error import HttpConnectionError
from brave_http_client.brave_http_client_proxy_route import HttpProxyRoute


def test_whitelisted_caller_without_proxy_url_fails_closed():
    payload = {"proxied": True, "env": {"HTTPS_PROXY": "", "HTTP_PROXY": ""}}

    with pytest.raises(HttpConnectionError, match="HTTPS_PROXY is empty"):
        HttpProxyRoute.resolve("https://api.example.com/x", payload)


def test_no_proxy_entry_bypasses_matching_host():
    payload = {
        "proxied": True,
        "env": {"HTTPS_PROXY": "http://proxy:8080", "NO_PROXY": "internal.example.com"},
    }

    assert HttpProxyRoute.resolve("https://api.internal.example.com/x", payload) is None
    assert HttpProxyRoute.resolve("https://api.example.com/x", payload) == "http://proxy:8080"


def test_blacklisted_caller_connects_directly():
    payload = {"proxied": False, "env": {}}

    assert HttpProxyRoute.resolve("https://api.example.com/x", payload) is None
