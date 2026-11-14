"""Business service for extensions screen parsing and state updates."""

from __future__ import annotations


class ExtensionsService:
    """Encapsulates extensions screen parsing and data update rules."""

    def component_name(self) -> str:
        return "extensions"

    @staticmethod
    def key_setting(raw: str, *, element_id: str) -> str:
        value = raw.strip().lower()
        if not value:
            raise ValueError(f"Empty required key setting: {element_id}")
        return value

    @staticmethod
    def editable_columns_setting(raw: str, *, element_id: str) -> dict[int, str]:
        mapping: dict[int, str] = {}
        for token in raw.split(","):
            item = token.strip()
            if not item or ":" not in item:
                continue
            key_text, value = item.split(":", 1)
            value_name = value.strip()
            if not value_name:
                continue
            try:
                column_index = int(key_text.strip())
            except ValueError:
                continue
            mapping[column_index] = value_name
        if not mapping:
            raise ValueError(f"Invalid editable columns setting for: {element_id}")
        return mapping

    @staticmethod
    def sources_text(
        sources: list[str],
        *,
        empty_text: str,
        header_text: str,
        item_prefix: str,
    ) -> str:
        if not sources:
            return empty_text
        lines = [header_text]
        lines.extend(f"{item_prefix}{source}" for source in sources)
        return "\n".join(lines)

    @staticmethod
    def update_entry_field(
        entries: list[dict[str, str]],
        *,
        row_name: str,
        field: str,
        value: str,
    ) -> None:
        for entry in entries:
            if entry.get("name") == row_name:
                entry[field] = value
                break
