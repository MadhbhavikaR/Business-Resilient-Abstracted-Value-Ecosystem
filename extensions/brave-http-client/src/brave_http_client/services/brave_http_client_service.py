"""Shared HTTP client service configuration helpers."""

from __future__ import annotations

from brave_http_client.brave_http_client_bool_value import HttpBoolValue
from brave_http_client.brave_http_client_http_client import HttpClient
from brave_http_client.brave_http_client_runtime_binding import HttpRuntimeBinding


class HttpClientService:
    """Builds configured HTTP client instances from extension config."""

    @classmethod
    def from_config(cls, section: dict[str, object], runtime: HttpRuntimeBinding) -> HttpClient:
        base_url = str(section.get("base_url") or "")
        timeout = float(section.get("timeout", 10.0))
        verify_ssl = HttpBoolValue.coerce(section.get("verify_ssl"), default=True, name="verify_ssl")
        return HttpClient(base_url=base_url, timeout=timeout, verify_ssl=verify_ssl, runtime=runtime)
