"""Load an OpenAPI or Swagger spec from a file or an https URL."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from brave_browser_cdp_services.brave_browser_cdp_bindings import BraveBrowserCdpBindings
from brave_browser_cdp_services.brave_browser_cdp_ref_resolver import RefResolver
from brave_browser_cdp_services.brave_browser_cdp_settings import BraveBrowserCdpSettings

CALLER_NAME = "brave-browser-cdp"


class SpecLoader:
    """Read a spec and resolve its internal references. Tokens come from ``auth`` only."""

    def __init__(self, bindings: BraveBrowserCdpBindings) -> None:
        """Store the bound runtime services."""
        self._bindings = bindings

    def load(self, spec: str, settings: BraveBrowserCdpSettings) -> dict[str, Any]:
        """Return the fully resolved spec document.

        Raises:
            ValueError: The spec is missing, is not a supported spec, or has external references.
            RuntimeError: The URL fetch fails or a required service is unbound.
        """
        target = spec.strip()
        if target.startswith("https://"):
            raw = self._fetch(target, settings)
        elif "://" in target:
            raise ValueError("swagger URL must use https. fix: use an https:// URL")
        else:
            raw = self._read_file(target)
        document = self._parse(raw, target)
        self._check_version(document)
        return RefResolver(document).resolve()

    @staticmethod
    def _read_file(target: str) -> bytes:
        path = Path(target).expanduser()
        if not path.is_file():
            raise ValueError(f"spec file not found at {path}. fix: pass an existing YAML or JSON spec")
        try:
            return path.read_bytes()
        except OSError as error:
            raise ValueError(f"spec file {path} cannot be read: {error}. fix: verify file access") from error

    def _fetch(self, url: str, settings: BraveBrowserCdpSettings) -> bytes:
        brave_http_client = self._bindings.brave_http_client
        if brave_http_client is None:
            raise RuntimeError(
                "swagger URL needs the http.client service, which is unavailable. "
                "fix: enable the brave-http-client extension"
            )
        headers = self._authorization_headers(settings)
        try:
            response = brave_http_client.request("GET", url, caller=CALLER_NAME, headers=headers)
        except Exception as error:
            raise RuntimeError(
                f"swagger fetch failed for {url}: {error}. fix: verify network access and URL"
            ) from error
        if not response.ok:
            raise RuntimeError(
                f"swagger fetch failed with status {response.status} for {url}. fix: verify URL and access"
            )
        return response.content

    def _authorization_headers(self, settings: BraveBrowserCdpSettings) -> dict[str, str]:
        provider = settings.auth_provider
        if not provider:
            return {}
        auth_service = self._bindings.auth_service
        if auth_service is None:
            raise RuntimeError(
                f"swagger URL needs auth provider '{provider}', but the auth service is unavailable. "
                "fix: enable the brave-auth extension or clear auth_provider"
            )
        get_access_token = getattr(auth_service, "get_access_token", None)
        if not callable(get_access_token):
            raise RuntimeError(
                "auth service has no get_access_token method. fix: use the foundational brave-auth extension"
            )
        try:
            token = get_access_token(provider, env=settings.auth_env or None)
        except ValueError as error:
            raise RuntimeError(
                f"auth token request failed for provider '{provider}': {error}. fix: verify auth settings"
            ) from error
        token_text = str(token).strip()
        if not token_text:
            raise RuntimeError(
                f"auth provider '{provider}' returned an empty token. fix: verify auth settings"
            )
        return {"Authorization": token_text if " " in token_text else f"Bearer {token_text}"}

    @staticmethod
    def _parse(raw: bytes, label: str) -> dict[str, Any]:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            raise ValueError(f"spec at {label} is not UTF-8 text. fix: pass a YAML or JSON spec") from error
        if text.lstrip().startswith("<"):
            raise ValueError(
                f"spec at {label} is an HTML page, not an OpenAPI or Swagger spec. "
                "fix: pass the spec file or the spec URL"
            )
        try:
            document = yaml.safe_load(text)
        except yaml.YAMLError as error:
            raise ValueError(
                f"spec at {label} is not valid YAML or JSON: {error}. fix: correct the spec"
            ) from error
        if not isinstance(document, dict):
            raise ValueError(f"spec at {label} must be a mapping at the top level. fix: pass a valid spec")
        return document

    @staticmethod
    def _check_version(document: dict[str, Any]) -> None:
        if str(document.get("openapi", "")).startswith("3."):
            return
        if str(document.get("swagger", "")) == "2.0":
            return
        raise ValueError("spec must be OpenAPI 3.x or Swagger 2.0. fix: pass a supported spec")
