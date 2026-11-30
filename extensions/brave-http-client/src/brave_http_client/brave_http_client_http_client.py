"""HTTP client for REST endpoints with pooled connections and per-caller proxy routing."""

from __future__ import annotations

import gzip
import logging
import ssl
import time
import urllib.parse

from urllib3.exceptions import EmptyPoolError, HTTPError, MaxRetryError, NewConnectionError
from urllib3.exceptions import TimeoutError as Urllib3TimeoutError
from urllib3.util.retry import Retry

from brave_http_client.brave_http_client_connection_pool import HttpConnectionPool
from brave_http_client.brave_http_client_http_connection_error import HttpConnectionError
from brave_http_client.brave_http_client_http_request_composer import HttpRequestComposer
from brave_http_client.brave_http_client_http_response import HttpResponse
from brave_http_client.brave_http_client_http_timeout_error import HttpTimeoutError
from brave_http_client.brave_http_client_manager_factory import HttpManagerFactory
from brave_http_client.brave_http_client_pool_key import HttpPoolKey
from brave_http_client.brave_http_client_runtime_binding import HttpRuntimeBinding

log = logging.getLogger(__name__)


class HttpClient:
    """Issues HTTP requests against a base URL. Every request names its caller."""

    def __init__(
        self,
        base_url: str = "",
        timeout: float = 10.0,
        verify_ssl: bool = True,
        runtime: HttpRuntimeBinding | None = None,
    ) -> None:
        self._base_url = (base_url or "").rstrip("/")
        self.timeout = float(timeout)
        self.verify_ssl = bool(verify_ssl)
        self._ssl_context = self._build_ssl_context(self.verify_ssl)
        self._request_composer = HttpRequestComposer()
        self._runtime = runtime if runtime is not None else HttpRuntimeBinding()
        self._pool = HttpConnectionPool()
        self._managers = HttpManagerFactory(self._ssl_context)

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

    def request(
        self,
        method: str,
        path: str = "",
        *,
        caller: str,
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
        """Perform one HTTP request for ``caller`` and return its response.

        The caller name selects the pool settings (``extensions.<caller>``)
        and the proxy route (brave-proxy whitelist).
        """
        caller = self._require_caller(caller)
        if max_redirects < 0:
            raise ValueError(
                f"max_redirects must be 0 or more, got {max_redirects}. fix: pass max_redirects=0 or more"
            )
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
        verb = str(method).upper()
        self._set_processing_status(app, f"http {verb.lower()} {url}")

        started_at = time.monotonic()
        proxy_url = self._runtime.proxy_url(caller, url)
        settings = self._runtime.pool_settings(caller)
        key = HttpPoolKey(
            caller=caller,
            proxy_url=proxy_url,
            verify_ssl=self.verify_ssl,
            max_connections=settings.max_connections,
        )
        retries = self._retries(allow_redirects=allow_redirects, max_redirects=max_redirects)

        try:
            with self._pool.lease(
                key,
                settings,
                lambda: self._managers.build(proxy_url, settings.max_connections),
            ) as manager:
                response = manager.urlopen(
                    verb,
                    url,
                    body=payload,
                    headers=request_headers,
                    retries=retries,
                    timeout=self.timeout,
                    pool_timeout=self.timeout,
                    preload_content=True,
                    decode_content=False,
                )
        except EmptyPoolError as exc:
            raise HttpTimeoutError(
                f"{verb} {url} waited more than {self.timeout}s for a free connection to a host. "
                f"fix: raise extensions.{caller}.http_pool_max_connections or the timeout"
            ) from exc
        except MaxRetryError as exc:
            raise self._transport_error(exc.reason, url) from exc
        except (Urllib3TimeoutError, TimeoutError) as exc:
            raise self._transport_error(exc, url) from exc
        except (HTTPError, OSError) as exc:
            raise self._transport_error(exc, url) from exc

        status = response.status
        response_headers = dict(response.headers)
        raw = response.data or b""
        body_text = self._decode_body(raw, str(response_headers.get("Content-Encoding") or ""))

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
            "%s %s via %s -> HTTP %d in %.1f ms%s",
            verb,
            url,
            proxy_url or "direct",
            status,
            elapsed_ms,
            masked,
        )
        self._set_processing_status(app, f"http {verb.lower()} {url} -> {status}")
        return HttpResponse(status=status, headers=response_headers, text=body_text, content=raw)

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

    @staticmethod
    def _require_caller(caller: str) -> str:
        name = str(caller or "").strip()
        if not name:
            raise ValueError(
                "http.client needs a caller name. fix: pass caller=<extension name> to request()"
            )
        return name

    @staticmethod
    def _retries(*, allow_redirects: bool, max_redirects: int) -> Retry:
        # Redirects follow the bound. Connection and read errors are never retried.
        return Retry(
            total=max_redirects,
            connect=0,
            read=0,
            redirect=max_redirects if allow_redirects else False,
            raise_on_redirect=False,
        )

    def _transport_error(
        self, reason: BaseException | None, url: str
    ) -> HttpTimeoutError | HttpConnectionError:
        if isinstance(reason, NewConnectionError):
            return HttpConnectionError(f"request to {url} failed: {reason}")
        if isinstance(reason, (Urllib3TimeoutError, TimeoutError)):
            return HttpTimeoutError(f"request to {url} timed out after {self.timeout}s")
        return HttpConnectionError(f"request to {url} failed: {reason}")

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
