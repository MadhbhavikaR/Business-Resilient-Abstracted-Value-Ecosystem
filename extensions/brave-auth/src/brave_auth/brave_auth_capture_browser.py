"""Capture the bearer token from the user's own Edge sign-in over the DevTools Protocol."""

from __future__ import annotations

import logging
import os
import time

from brave_auth.brave_auth_capture_settings import AuthCaptureSettings
from brave_auth.brave_auth_capture_token_filter import AuthCaptureTokenFilter
from brave_auth.brave_auth_record import TokenRecord

_log: logging.Logger = logging.getLogger(__name__)
_POLL_MILLISECONDS = 250
_PRIVATE_DIR_MODE = 0o700


class AuthCaptureBrowser:
    """Open Edge on a private profile and return the first accepted bearer token.

    Playwright drives Edge through the Chrome DevTools Protocol. The token never
    leaves this process except through the returned record.
    """

    def __init__(self, settings: AuthCaptureSettings) -> None:
        self._settings = settings

    def capture(self) -> TokenRecord:
        """Open Edge, wait for the sign-in request, and return its token.

        Raises:
            ValueError: Edge is missing, cannot start, closes early, or times out.
        """
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright

        settings = self._settings
        if not settings.edge_path.is_file():
            raise ValueError(
                f"Edge executable not found at {settings.edge_path}. "
                f"fix: set extensions.brave-auth.providers.{settings.provider}.edge_path"
            )
        settings.profile_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(settings.profile_dir, _PRIVATE_DIR_MODE)

        token_filter = AuthCaptureTokenFilter(settings)
        found: list[TokenRecord] = []

        def on_request(request: object) -> None:
            if found:
                return
            headers = getattr(request, "headers", {}) or {}
            record = token_filter.accept(
                str(getattr(request, "url", "")),
                str(headers.get("authorization", "")),
                time.time(),
            )
            if record is not None:
                found.append(record)

        deadline = time.monotonic() + settings.timeout_seconds
        with sync_playwright() as playwright:
            try:
                context = playwright.chromium.launch_persistent_context(
                    str(settings.profile_dir),
                    executable_path=str(settings.edge_path),
                    headless=False,
                    args=["--no-first-run", "--no-default-browser-check"],
                )
            except PlaywrightError as exc:
                raise ValueError(
                    f"could not start Edge for provider '{settings.provider}': {exc}. "
                    f"fix: close Edge windows that use {settings.profile_dir} and retry"
                ) from exc
            try:
                context.on("request", on_request)
                page = context.pages[0] if context.pages else context.new_page()
            except PlaywrightError as exc:
                context.close()
                raise ValueError(
                    f"could not open a page in Edge for provider '{settings.provider}': {exc}. "
                    f"fix: close the Edge window that uses {settings.profile_dir} and retry"
                ) from exc
            try:
                page.goto(settings.start_url)
            except PlaywrightError as exc:
                context.close()
                raise ValueError(
                    f"could not open {settings.start_url} in Edge: {exc}. "
                    f"fix: check that the URL is reachable and retry"
                ) from exc
            try:
                while not found:
                    if time.monotonic() >= deadline:
                        raise ValueError(
                            f"no bearer token for provider '{settings.provider}' within "
                            f"{settings.timeout_seconds} seconds. "
                            f"fix: sign in to {settings.origin} in the Edge window and retry"
                        )
                    page.wait_for_timeout(_POLL_MILLISECONDS)
            except PlaywrightError as exc:
                raise ValueError(
                    f"Edge closed before a bearer token was captured for provider '{settings.provider}'. "
                    f"fix: keep the Edge window open until sign-in completes, then retry"
                ) from exc
            finally:
                context.close()

        _log.info("bearer token captured for provider '%s' from %s", settings.provider, settings.origin)
        return found[0]
