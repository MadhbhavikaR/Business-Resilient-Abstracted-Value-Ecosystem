"""Start a Chromium browser with a CDP endpoint and stop it again."""

from __future__ import annotations

import subprocess
import time
import urllib.error
import urllib.request

from brave_browser_cdp_services.brave_browser_cdp_browser_locator import BrowserLocator
from brave_browser_cdp_services.brave_browser_cdp_settings import BraveBrowserCdpSettings


class BrowserLauncher:
    """Own the browser process that serves the Chrome DevTools Protocol endpoint."""

    def __init__(self, settings: BraveBrowserCdpSettings) -> None:
        """Store the validated settings."""
        self._settings = settings

    def start(self) -> tuple[subprocess.Popen[bytes], str]:
        """Start the browser and wait until the CDP endpoint answers.

        Returns:
            The browser process and the CDP endpoint URL.

        Raises:
            RuntimeError: The browser is missing, exits, or does not open the endpoint.
        """
        _, executable = BrowserLocator.resolve(self._settings.browser, self._settings.browser_path)
        profile_dir = self._settings.profile_dir
        profile_dir.mkdir(parents=True, exist_ok=True)
        port = self._settings.cdp_port
        process = subprocess.Popen(
            [
                str(executable),
                f"--remote-debugging-port={port}",
                f"--user-data-dir={profile_dir}",
                "--no-first-run",
                "--no-default-browser-check",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        endpoint = f"http://127.0.0.1:{port}"
        try:
            self._wait_for_endpoint(process, endpoint)
        except RuntimeError:
            self.stop(process)
            raise
        return process, endpoint

    def _wait_for_endpoint(self, process: subprocess.Popen[bytes], endpoint: str) -> None:
        deadline = time.monotonic() + self._settings.capture_timeout_seconds
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(
                    f"Browser exited before it opened port {self._settings.cdp_port}. "
                    f"fix: close browser windows that use {self._settings.profile_dir}, or change cdp_port"
                )
            if self._is_ready(endpoint):
                return
            time.sleep(0.25)
        raise RuntimeError(
            f"Browser did not open the CDP endpoint on port {self._settings.cdp_port}. "
            "fix: close other browser windows that use the same profile, or change cdp_port"
        )

    @staticmethod
    def _is_ready(endpoint: str) -> bool:
        try:
            request = urllib.request.Request(
                f"{endpoint}/json/version",
                headers={"Accept": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=1):  # nosec B310: fixed loopback CDP endpoint
                return True
        except (urllib.error.URLError, OSError):
            return False

    @staticmethod
    def stop(process: subprocess.Popen[bytes]) -> None:
        """Terminate the browser. Kill it when it does not stop within 10 seconds."""
        if process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
