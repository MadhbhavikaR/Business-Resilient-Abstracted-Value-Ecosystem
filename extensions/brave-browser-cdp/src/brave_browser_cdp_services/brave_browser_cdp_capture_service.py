"""Capture one page in a Chromium browser and store the result."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from brave_browser_cdp_services.brave_browser_cdp_browser_launcher import BrowserLauncher
from brave_browser_cdp_services.brave_browser_cdp_browser_recorder import BrowserRecorder
from brave_browser_cdp_services.brave_browser_cdp_capture_store import CaptureStore
from brave_browser_cdp_services.brave_browser_cdp_flow_script import FlowScript
from brave_browser_cdp_services.brave_browser_cdp_settings import BraveBrowserCdpSettings


class BraveBrowserCdpCaptureService:
    """Start the browser, record the flow, stop the browser, and write the capture."""

    def capture(
        self, settings: BraveBrowserCdpSettings, start_url: str, output_dir: Path, flow_path: str
    ) -> dict[str, Any]:
        """Record the page and return a summary of the capture.

        Raises:
            ValueError: The URL or the flow script is invalid.
            RuntimeError: The browser or Playwright fails during the capture.
        """
        if not start_url.startswith(("https://", "http://")):
            raise ValueError("url must start with https:// or http://. fix: pass a page URL")
        steps = FlowScript.load(flow_path).steps if flow_path else ()
        launcher = BrowserLauncher(settings)
        process, endpoint = launcher.start()
        try:
            recorder = BrowserRecorder(endpoint, settings.capture_timeout_seconds, output_dir / "screenshots")
            data = recorder.record(start_url, steps)
        finally:
            launcher.stop(process)
        capture_file = CaptureStore.write(output_dir, data)
        return {
            "capture": str(capture_file),
            "pages": len(data["pages"]),
            "transitions": len(data["transitions"]),
            "api_calls": len(data["api_calls"]),
        }
