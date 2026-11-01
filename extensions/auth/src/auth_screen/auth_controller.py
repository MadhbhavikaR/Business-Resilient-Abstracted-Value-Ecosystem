"""Controller wiring for auth popup screen view assets."""

from __future__ import annotations

from pathlib import Path


class AuthViewController:
    """Controller owning auth popup screen view contracts."""

    def _screen_root(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_paths(self) -> dict[str, Path]:
        return {
            "device_code": self._screen_root() / "auth.bsml",
            "mode_forms": self._screen_root() / "auth_mode_forms.bsml",
        }

    def tcss_paths(self) -> dict[str, Path]:
        return {
            "device_code": self._screen_root() / "auth.tcss",
            "mode_forms": self._screen_root() / "auth_mode_forms.tcss",
        }

    def bsml_path(self) -> Path:
        return self.bsml_paths()["device_code"]

    def tcss_path(self) -> Path:
        return self.tcss_paths()["device_code"]
