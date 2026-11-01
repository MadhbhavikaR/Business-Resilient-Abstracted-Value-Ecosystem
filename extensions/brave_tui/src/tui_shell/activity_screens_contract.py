"""Shared BSML contract loader for logs and notifications screens."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import xml.etree.ElementTree as ET


class ActivityScreensContract:
    """Provides BSML-backed localized text for activity screens."""

    @staticmethod
    @lru_cache(maxsize=1)
    def values() -> dict[str, str]:
        dashboard_path = Path(__file__).resolve().parent.parent / "tui_dashboard"
        bsml_paths = (
            dashboard_path / "activity_screens.bsml",
            dashboard_path / "activity_logs_screen.bsml",
            dashboard_path / "activity_notifications_screen.bsml",
            dashboard_path / "activity_extensions_screen.bsml",
            dashboard_path / "activity_login_screen.bsml",
            dashboard_path / "activity_help_screen.bsml",
            dashboard_path / "activity_settings_screen.bsml",
            dashboard_path / "activity_input_form_screen.bsml",
        )

        values: dict[str, str] = {}
        for bsml_path in bsml_paths:
            try:
                root = ET.fromstring(bsml_path.read_text(encoding="utf-8"))
            except ET.ParseError as exc:
                raise ValueError(f"Invalid BSML contract: {bsml_path}") from exc
            for element in root.iter():
                element_id = str(element.attrib.get("id", "")).strip()
                if not element_id:
                    continue
                content = "".join(element.itertext()).strip()
                if content:
                    values[element_id] = content
        return values

    @classmethod
    def screen_text(cls, element_id: str, default: str) -> str:
        value = cls.values().get(element_id, "").strip()
        return value or default

    @classmethod
    def screen_format(cls, element_id: str, default: str, **values: str | int) -> str:
        template = cls.screen_text(element_id, default)
        try:
            return template.format(**values)
        except KeyError:
            return default.format(**values)


screen_text = ActivityScreensContract.screen_text
screen_format = ActivityScreensContract.screen_format
