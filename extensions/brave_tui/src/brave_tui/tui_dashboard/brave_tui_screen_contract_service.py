"""Shared BSML contract loader for logs and notifications screens."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from brave_tui_sdk.parser.bsml_xml import ParseError, parse_bsml_root


class ActivityScreensContract:
    """Provides BSML-backed localized text for activity screens."""

    @staticmethod
    @lru_cache(maxsize=1)
    def values() -> dict[str, str]:
        dashboard_path = Path(__file__).resolve().parent
        shared_path = dashboard_path / "workspace" / "components" / "brave_tui_activity_screens.bsml"
        bsml_paths = [shared_path] if shared_path.exists() else []
        bsml_paths.extend(path for path in sorted(dashboard_path.rglob("*.bsml")) if path != shared_path)

        values: dict[str, str] = {}
        for bsml_path in bsml_paths:
            try:
                # Parses only developer-owned BSML files shipped with the repo.
                root = parse_bsml_root(bsml_path.read_text(encoding="utf-8"))
            except ParseError as exc:
                raise ValueError(f"Invalid BSML contract: {bsml_path}") from exc
            for element in root.iter():
                element_id = str(element.attrib.get("id", "")).strip()
                if not element_id:
                    continue
                content = "".join(element.itertext())
                if content.strip():
                    values[element_id] = content
        return values

    @classmethod
    def screen_text(cls, element_id: str, default: str = "") -> str:
        value = cls.values().get(element_id, "")
        return value if value.strip() else default

    @classmethod
    def screen_text_required(cls, element_id: str) -> str:
        value = cls.values().get(element_id, "")
        if not value.strip():
            raise ValueError(f"Missing required BSML text contract for id: {element_id}")
        return value

    @classmethod
    def screen_format(cls, element_id: str, default: str = "", **values: str | int) -> str:
        template = cls.screen_text(element_id, default)
        try:
            return template.format(**values)
        except KeyError:
            return default.format(**values)

    @classmethod
    def screen_format_required(cls, element_id: str, **values: str | int) -> str:
        template = cls.screen_text_required(element_id)
        try:
            return template.format(**values)
        except KeyError as exc:
            raise ValueError(f"Missing format token in BSML text contract id: {element_id}") from exc


screen_text = ActivityScreensContract.screen_text
screen_format = ActivityScreensContract.screen_format
required_screen_text = ActivityScreensContract.screen_text_required
required_screen_format = ActivityScreensContract.screen_format_required
