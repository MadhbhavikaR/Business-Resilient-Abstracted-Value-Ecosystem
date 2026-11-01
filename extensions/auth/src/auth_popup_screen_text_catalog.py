"""Auth-owned TUI popup text/placeholder catalog."""

from __future__ import annotations

from functools import lru_cache
import xml.etree.ElementTree as ET

from auth_screen.auth_controller import AuthViewController


class AuthPopupScreenTextCatalog:
    """Loads and resolves BSML text and placeholders for auth screens."""

    _VIEW_CONTROLLER = AuthViewController()

    @staticmethod
    @lru_cache(maxsize=1)
    def bsml_values() -> dict[str, str]:
        """Load auth screen literals from BSML contracts."""
        values: dict[str, str] = {}
        for bsml_path in AuthPopupScreenTextCatalog._VIEW_CONTROLLER.bsml_paths().values():
            bsml_text = bsml_path.read_text(encoding="utf-8")
            try:
                root = ET.fromstring(bsml_text)
            except ET.ParseError as exc:
                raise ValueError(f"Invalid auth BSML view contract: {bsml_path}") from exc

            for element in root.iter():
                element_id = str(element.attrib.get("id", "")).strip()
                if not element_id:
                    continue
                text_value = "".join(element.itertext()).strip()
                if text_value:
                    values[element_id] = text_value
                placeholder = str(element.attrib.get("placeholder", "")).strip()
                if placeholder:
                    values[f"{element_id}.placeholder"] = placeholder
        return values

    @classmethod
    def screen_text(cls, element_id: str, default: str) -> str:
        value = cls.bsml_values().get(element_id, "").strip()
        return value or default

    @classmethod
    def screen_placeholder(cls, element_id: str, default: str) -> str:
        value = cls.bsml_values().get(f"{element_id}.placeholder", "").strip()
        return value or default


_bsml_values = AuthPopupScreenTextCatalog.bsml_values
_screen_text = AuthPopupScreenTextCatalog.screen_text
_screen_placeholder = AuthPopupScreenTextCatalog.screen_placeholder
