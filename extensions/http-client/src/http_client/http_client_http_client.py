"""Minimal stdlib-backed HTTP client for REST endpoints."""

from __future__ import annotations

import gzip
import logging
import ssl
import time
import urllib.error
import urllib.request

from http_client.http_client_bounded_redirect_handler import _BoundedRedirectHandler
from http_client.http_client_http_connection_error import HttpConnectionError
from http_client.http_client_http_request_composer import HttpRequestComposer
from http_client.http_client_http_response import HttpResponse
from http_client.http_client_http_timeout_error import HttpTimeoutError
from http_client.http_client_no_redirect_handler import _NoRedirectHandler

log = logging.getLogger(__name__)


class HttpClient:
    """Issues HTTP requests against a base URL using the standard library."""

    def __init__(
        self,
        base_url: str = "",
        timeout: float = 10.0,
        verify_ssl: bool = True,
    ) -> None:
        self._base_url = (base_url or "").rstrip("/")
        self.timeout = float(timeout)
        self.verify_ssl = bool(verify_ssl)
        self._ssl_context = self._build_ssl_context(self.verify_ssl)
        self._request_composer = HttpRequestComposer()

    @staticmethod
    def _decode_body(raw: bytes, encoding: str = "") -> str:
        normalized = str(encoding or "").strip().lower()
        payload = raw
        if normalized == "gzip":
            try:
                payload = gzip.decompress(raw)
            except OSError:
                payload = raw
        return payload.decode("utf-8", errors="replace")

    @staticmethod
    def _masked_authorization(value: str) -> str:
        scheme, _, token = value.partition(" ")
        return f"{scheme} ***" if token.strip() else "***"

    @staticmethod
    def _read_quietly(error: urllib.error.HTTPError) -> bytes:
        try:
            return error.read()
        except (OSError, ValueError):
            return b""

    def request(
        self,
        method: str,
        path: str = "",
        *,
        json_body=None,
        form_body=None,
        body=None,
        content_type: str | None = None,
        params=None,
        headers=None,
        app=None,
        accept_compression: bool = True,
        compress_request: bool = False,
        allow_redirects: bool = True,
        max_redirects: int = 10,
        propagate_headers_from: dict[str, object] | None = None,
        propagate_header_names: list[str] | tuple[str, ...] | None = None,
    ) -> HttpResponse:
        """Perform one HTTP request and return its response."""
        url = self._build_url(path, params)
        payload, request_headers = self._request_composer.compose(
            json_body=json_body,
            form_body=form_body,
            body=body,
            content_type=content_type,
            headers=headers,
            accept_compression=accept_compression,
            compress_request=compress_request,
            propagate_headers_from=propagate_headers_from,
            propagate_header_names=propagate_header_names,
        )

        req = urllib.request.Request(
            url,
            data=payload,
            headers=request_headers,
            method=str(method).upper(),
        )
        self._set_processing_status(app, f"http {req.get_method().lower()} {url}")

        started_at = time.monotonic()
        opener = self._build_opener(allow_redirects=allow_redirects, max_redirects=max_redirects)

        try:
            with opener.open(req, timeout=self.timeout) as response:
                status = response.status
                response_headers = dict(response.headers)
                body_text = self._decode_body(
                    response.read(),
                    str(response_headers.get("Content-Encoding") or ""),
                )
        except urllib.error.HTTPError as exc:
            status = exc.code
            response_headers = dict(exc.headers or {})
            body_text = self._decode_body(
                self._read_quietly(exc),
                str(response_headers.get("Content-Encoding") or ""),
            )
        except TimeoutError as exc:
            raise HttpTimeoutError(f"request to {url} timed out after {self.timeout}s") from exc
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise HttpTimeoutError(f"connecting to {url} timed out after {self.timeout}s") from exc
            raise HttpConnectionError(f"request to {url} failed: {exc.reason}") from exc

        elapsed_ms = (time.monotonic() - started_at) * 1000.0
        authorization = next(
            (v for k, v in request_headers.items() if str(k).lower() == "authorization"),
            None,
        )
        masked = (
            f" [Authorization: {self._masked_authorization(str(authorization))}]"
            if authorization is not None
            else ""
        )
        log.debug(
            "%s %s -> HTTP %d in %.1f ms%s",
            req.get_method(),
            url,
            status,
            elapsed_ms,
            masked,
        )
        self._set_processing_status(app, f"http {req.get_method().lower()} {url} -> {status}")
        return HttpResponse(status=status, headers=response_headers, text=body_text)

    def get(self, path: str = "", **kwargs) -> HttpResponse:
        return self.request("GET", path, **kwargs)

    def post(self, path: str = "", **kwargs) -> HttpResponse:
        return self.request("POST", path, **kwargs)

    def put(self, path: str = "", **kwargs) -> HttpResponse:
        return self.request("PUT", path, **kwargs)

    def patch(self, path: str = "", **kwargs) -> HttpResponse:
        return self.request("PATCH", path, **kwargs)

    def delete(self, path: str = "", **kwargs) -> HttpResponse:
        return self.request("DELETE", path, **kwargs)

    def _set_processing_status(self, app, text: str) -> None:
        if app is None:
            return
        setter = getattr(app, "set_footer_message", None)
        if not callable(setter):
            return
        call_from_thread = getattr(app, "call_from_thread", None)
        if callable(call_from_thread):
            try:
                call_from_thread(setter, str(text))
                return
            except RuntimeError:
                pass
        setter(str(text))

    def _build_ssl_context(self, verify_ssl: bool) -> ssl.SSLContext:
        if verify_ssl:
            return ssl.create_default_context()
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        return context

    def _build_opener(self, *, allow_redirects: bool, max_redirects: int):
        handlers: list[urllib.request.BaseHandler] = []
        if not allow_redirects:
            handlers.append(_NoRedirectHandler())
        else:
            handlers.append(_BoundedRedirectHandler(max_redirects=max_redirects))
        handlers.append(urllib.request.HTTPSHandler(context=self._ssl_context))
        return urllib.request.build_opener(*handlers)

    def _build_url(self, path: str, params=None) -> str:
        target = (path or "").strip()
        if not target.startswith(("http://", "https://")):
            base = self._base_url.rstrip("/")
            suffix = f"/{target.lstrip('/')}" if target else ""
            url = f"{base}{suffix}"
        else:
            url = target
        query = urllib.parse.urlencode(params or {})
        return f"{url}?{query}" if query else url
