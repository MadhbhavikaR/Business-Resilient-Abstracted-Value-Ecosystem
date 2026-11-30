"""Request payload and header composition helpers for HttpClient."""

from __future__ import annotations

import gzip
import json
import urllib.parse


class HttpRequestComposer:
    """Builds request payload and headers from HTTP client call parameters."""

    _JSON_CONTENT_TYPE = "application/json"
    _FORM_CONTENT_TYPE = "application/x-www-form-urlencoded"

    def compose(
        self,
        *,
        json_body,
        form_body,
        body,
        content_type: str | None,
        headers,
        accept_compression: bool,
        compress_request: bool,
        propagate_headers_from: dict[str, object] | None,
        propagate_header_names: list[str] | tuple[str, ...] | None,
    ) -> tuple[bytes | None, dict[str, str]]:
        if sum(value is not None for value in (json_body, form_body, body)) > 1:
            raise ValueError("pass only one of json_body, form_body, or body")

        payload: bytes | None = None
        request_headers: dict[str, str] = {"Accept": "application/json"}

        self._apply_propagated_headers(
            request_headers=request_headers,
            propagate_headers_from=propagate_headers_from,
            propagate_header_names=propagate_header_names,
        )

        if json_body is not None:
            payload = self._encode_json_payload(json_body)
            request_headers["Content-Type"] = self._JSON_CONTENT_TYPE
        elif form_body is not None:
            payload = self._encode_form_payload(form_body)
            request_headers["Content-Type"] = self._FORM_CONTENT_TYPE
        elif body is not None:
            payload, inferred_content_type = self._encode_body_payload(body)
            if inferred_content_type is not None:
                request_headers["Content-Type"] = inferred_content_type
            if content_type:
                request_headers["Content-Type"] = str(content_type)

        self._apply_headers(request_headers, headers)

        if accept_compression:
            request_headers.setdefault("Accept-Encoding", "gzip")

        if payload is not None and compress_request:
            payload = gzip.compress(payload)
            request_headers["Content-Encoding"] = "gzip"

        return payload, request_headers

    @staticmethod
    def _apply_propagated_headers(
        *,
        request_headers: dict[str, str],
        propagate_headers_from: dict[str, object] | None,
        propagate_header_names: list[str] | tuple[str, ...] | None,
    ) -> None:
        if not isinstance(propagate_headers_from, dict) or not propagate_header_names:
            return
        for key in propagate_header_names:
            source_value = propagate_headers_from.get(key)
            if source_value is None:
                continue
            request_headers[str(key)] = str(source_value)

    @staticmethod
    def _encode_json_payload(json_body) -> bytes:
        return json.dumps(json_body).encode("utf-8")

    @staticmethod
    def _encode_form_payload(form_body) -> bytes:
        return urllib.parse.urlencode(form_body).encode("utf-8")

    def _encode_body_payload(self, body) -> tuple[bytes, str | None]:
        if isinstance(body, bytes):
            return body, None
        if isinstance(body, str):
            return body.encode("utf-8"), None
        return self._encode_json_payload(body), self._JSON_CONTENT_TYPE

    @staticmethod
    def _apply_headers(request_headers: dict[str, str], headers) -> None:
        for key, value in (headers or {}).items():
            resolved = value() if callable(value) else value
            request_headers[str(key)] = str(resolved)
