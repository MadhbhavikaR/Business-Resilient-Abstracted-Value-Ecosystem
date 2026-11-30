"""Find the executable of a supported Chromium browser."""

from __future__ import annotations

import sys
from pathlib import Path

SUPPORTED_BROWSERS = ("edge", "chrome", "brave")
AUTO_BROWSER = "auto"

_INSTALL_PATHS: dict[str, dict[str, tuple[str, ...]]] = {
    "darwin": {
        "edge": ("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",),
        "chrome": ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",),
        "brave": ("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",),
    },
    "win32": {
        "edge": ("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",),
        "chrome": (
            "C:/Program Files/Google/Chrome/Application/chrome.exe",
            "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
        ),
        "brave": (
            "C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe",
            "C:/Program Files (x86)/BraveSoftware/Brave-Browser/Application/brave.exe",
        ),
    },
    "linux": {
        "edge": ("/usr/bin/microsoft-edge",),
        "chrome": ("/usr/bin/google-chrome",),
        "brave": ("/usr/bin/brave-browser",),
    },
}


class BrowserLocator:
    """Resolve the browser executable from settings or from the usual install paths."""

    @staticmethod
    def resolve(browser: str, configured_path: Path | None) -> tuple[str, Path]:
        """Return the browser name and the executable path.

        An explicit ``configured_path`` always wins. Otherwise ``auto`` picks the first
        installed browser in the order edge, chrome, brave.

        Args:
            browser: ``auto``, ``edge``, ``chrome``, or ``brave``.
            configured_path: Executable set by the user, or None to auto-detect.

        Returns:
            The browser name and an existing executable path.

        Raises:
            RuntimeError: No executable is found. The message names the fix.
        """
        if configured_path is not None:
            if not configured_path.is_file():
                raise RuntimeError(
                    f"Browser executable not found at {configured_path}. "
                    "fix: set browser_path in the brave-browser-cdp settings"
                )
            return browser, configured_path
        candidates = SUPPORTED_BROWSERS if browser == AUTO_BROWSER else (browser,)
        platform_paths = _INSTALL_PATHS.get(sys.platform, _INSTALL_PATHS["linux"])
        for name in candidates:
            for raw_path in platform_paths[name]:
                path = Path(raw_path)
                if path.is_file():
                    return name, path
        searched = ", ".join(candidates)
        raise RuntimeError(
            f"No browser found for {searched}. "
            "fix: install one, or set browser_path in the brave-browser-cdp settings"
        )
