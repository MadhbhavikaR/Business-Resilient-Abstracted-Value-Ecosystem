"""Drive a Chromium browser over CDP and record pages, elements, screenshots, and API calls."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from brave_browser_cdp_services.brave_browser_cdp_flow_step import FlowStep
from brave_browser_cdp_services.brave_browser_cdp_redactor import Redactor

_ELEMENTS_SCRIPT = """
() => {
  const selector = 'a[href], button, input, select, textarea, form, [role="button"]';
  const attr = (el, name) => el.getAttribute(name) || '';
  const hint = (el) => attr(el, 'aria-label') || attr(el, 'placeholder') || attr(el, 'title');
  return Array.from(document.querySelectorAll(selector)).slice(0, 200).map((el) => {
    const tag = el.tagName.toLowerCase();
    const type = (el.getAttribute('type') || '').toLowerCase();
    let kind = 'action';
    if (tag === 'a') kind = 'link';
    else if (tag === 'form') kind = 'form';
    else if (['input', 'select', 'textarea'].includes(tag) && !['submit', 'button'].includes(type)) {
      kind = 'field';
    }
    let label = '';
    if (tag === 'form') label = '';
    else if (kind === 'field') {
      const own = el.labels && el.labels[0] ? el.labels[0].innerText : '';
      label = own || hint(el);
    }
    else label = el.innerText || hint(el);
    const action = tag === 'form' ? new URL(el.getAttribute('action') || '', location.href).pathname : '';
    return {
      kind, tag, type,
      name: el.getAttribute('name') || '',
      id: el.id || '',
      label: (label || '').trim().slice(0, 80),
      action,
    };
  });
}
"""


class BrowserRecorder:
    """Run one flow in Edge and return the recorded pages and API calls."""

    def __init__(self, endpoint: str, timeout_seconds: int, screenshot_dir: Path) -> None:
        """Store the CDP endpoint, the timeout, and the screenshot folder."""
        self._endpoint = endpoint
        self._timeout_ms = timeout_seconds * 1000
        self._screenshot_dir = screenshot_dir
        self._playwright_error: type[Exception] = Exception
        self._pages: dict[str, dict[str, Any]] = {}
        self._transitions: list[dict[str, str]] = []
        self._api_calls: list[dict[str, Any]] = []
        self._current_path: str | None = None

    def record(self, start_url: str, steps: tuple[FlowStep, ...]) -> dict[str, Any]:
        """Open the start page, run the steps, and return the capture data.

        Raises:
            RuntimeError: Playwright is missing, the browser refuses the connection, or a step fails.
        """
        sync_playwright, playwright_error = _load_playwright()
        self._playwright_error = playwright_error
        self._screenshot_dir.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as playwright:
            browser = self._connect(playwright)
            page = self._first_page(browser)
            page.on("response", self._on_response)
            self._goto(page, start_url)
            self._snapshot(page, trigger=f"start {Redactor.normalize_path(start_url)}")
            for step in steps:
                self._run_step(page, step)
                self._snapshot(page, trigger=_describe(step))
        return {
            "start_path": Redactor.normalize_path(start_url),
            "pages": list(self._pages.values()),
            "transitions": self._transitions,
            "api_calls": self._api_calls,
        }

    def _connect(self, playwright: Any) -> Any:
        try:
            return playwright.chromium.connect_over_cdp(self._endpoint, timeout=self._timeout_ms)
        except self._playwright_error as error:
            raise RuntimeError(
                f"cannot connect Playwright to the browser at {self._endpoint}: {error}. "
                "fix: close other automation sessions and retry"
            ) from error

    @staticmethod
    def _first_page(browser: Any) -> Any:
        if not browser.contexts:
            raise RuntimeError(
                "The browser exposed no browser context. fix: restart the browser with a clean profile_dir"
            )
        context = browser.contexts[0]
        return context.pages[0] if context.pages else context.new_page()

    def _goto(self, page: Any, url: str) -> None:
        try:
            page.goto(url, timeout=self._timeout_ms, wait_until="load")
        except self._playwright_error as error:
            raise RuntimeError(
                f"cannot open {url}: {error}. fix: verify the URL and network access"
            ) from error

    def _run_step(self, page: Any, step: FlowStep) -> None:
        try:
            if step.action == "goto":
                self._goto(page, step.url)
            elif step.action == "click":
                page.click(step.selector, timeout=self._timeout_ms)
                page.wait_for_load_state("load", timeout=self._timeout_ms)
            elif step.action == "fill":
                page.fill(step.selector, step.value, timeout=self._timeout_ms)
            else:
                page.wait_for_timeout(step.seconds * 1000)
        except self._playwright_error as error:
            raise RuntimeError(
                f"flow step {step.number} ({step.action}) failed: {error}. "
                "fix: check the selector and the page state"
            ) from error

    def _snapshot(self, page: Any, trigger: str) -> None:
        path = Redactor.normalize_path(page.url)
        if path not in self._pages:
            shot = self._screenshot_dir / f"{len(self._pages) + 1:03d}-{_slug(path)}.png"
            page.screenshot(path=str(shot))
            self._pages[path] = {
                "path": path,
                "title": page.title(),
                "elements": page.evaluate(_ELEMENTS_SCRIPT),
                "screenshot": f"screenshots/{shot.name}",
            }
        if self._current_path is not None and self._current_path != path:
            self._transitions.append({"from": self._current_path, "to": path, "trigger": trigger})
        self._current_path = path

    def _on_response(self, response: Any) -> None:
        request = response.request
        if request.resource_type not in ("xhr", "fetch"):
            return
        self._api_calls.append(
            {
                "page": self._current_path or "/",
                "method": request.method,
                "path": Redactor.normalize_path(response.url),
                "query_keys": Redactor.query_keys(response.url),
                "status": response.status,
                "request_shape": self._request_shape(request),
                "response_shape": self._response_shape(response),
            }
        )

    def _request_shape(self, request: Any) -> object:
        try:
            body = request.post_data
        except self._playwright_error:
            return "unavailable"
        if not body:
            return None
        try:
            return Redactor.json_shape(json.loads(body))
        except json.JSONDecodeError:
            return "non-json"

    def _response_shape(self, response: Any) -> object:
        if "json" not in response.headers.get("content-type", ""):
            return None
        try:
            return Redactor.json_shape(response.json())
        except (self._playwright_error, ValueError):
            return "unavailable"


def _load_playwright() -> tuple[Any, type[Exception]]:
    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise RuntimeError(
            "Playwright is not installed. fix: install the brave-browser-cdp dependencies with uv sync"
        ) from error
    return sync_playwright, PlaywrightError


def _describe(step: FlowStep) -> str:
    if step.action == "goto":
        return f"goto {urlparse(step.url).path or '/'}"
    if step.action == "wait":
        return f"wait {step.seconds:g}s"
    return f"{step.action} {step.selector}"


def _slug(path: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-") or "root"
