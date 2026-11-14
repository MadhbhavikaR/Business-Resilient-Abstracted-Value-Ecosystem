"""Region-manifest v3 loader for header/footer/workspace component mounting."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from brave_tui_sdk.parser.bsml_xml import parse_bsml_root

from brave_tui.tui_dashboard.workspace.brave_tui_region_spec import RegionSpec


class RegionManifestService:
    """Loads region contracts from dashboard family BSML files."""

    _DEFAULT_OVERFLOW = "scroll_both"
    _DEFAULT_SIZING = "fill_slot"
    _FAMILY_FILES = (
        ("header", "brave_tui_header.bsml"),
        ("footer", "brave_tui_footer.bsml"),
        ("workspace", "brave_tui_workspace.bsml"),
    )
    _TEXT_PREFIX = "region-manifest-"

    @staticmethod
    @lru_cache(maxsize=1)
    def specs() -> dict[str, RegionSpec]:
        base = Path(__file__).resolve().parent.parent
        specs: dict[str, RegionSpec] = {}
        for family, filename in RegionManifestService._FAMILY_FILES:
            bsml_path = base / family / filename
            if not bsml_path.exists():
                continue
            # Parses only developer-owned BSML files shipped with the repo.
            root = parse_bsml_root(bsml_path.read_text(encoding="utf-8"))
            for element in root.iter():
                if element.tag != "text":
                    continue
                element_id = str(element.attrib.get("id", "")).strip()
                if not element_id.startswith(RegionManifestService._TEXT_PREFIX):
                    continue
                key_suffix = element_id.removeprefix(RegionManifestService._TEXT_PREFIX)
                key = key_suffix.replace("-", ".")
                if not key:
                    continue
                config = RegionManifestService._parse_manifest_line("".join(element.itertext()))
                overflow = config.get("overflow", RegionManifestService._DEFAULT_OVERFLOW)
                sizing = config.get("sizing", RegionManifestService._DEFAULT_SIZING)
                specs[key] = RegionSpec(
                    key=key,
                    family=family,
                    overflow=overflow,
                    sizing=sizing,
                )
        return specs

    @classmethod
    def spec(cls, key: str) -> RegionSpec | None:
        return cls.specs().get(key.strip())

    @staticmethod
    def _parse_manifest_line(raw: str) -> dict[str, str]:
        values: dict[str, str] = {}
        for token in str(raw or "").split(";"):
            key, _, value = token.partition("=")
            normalized_key = key.strip().lower()
            normalized_value = value.strip().lower()
            if normalized_key and normalized_value:
                values[normalized_key] = normalized_value
        return values
