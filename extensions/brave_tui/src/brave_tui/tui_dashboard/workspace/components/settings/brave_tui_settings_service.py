"""Business service for settings screen filtering and paging."""

from __future__ import annotations


class SettingsService:
    """Encapsulates settings-list business logic."""

    def component_name(self) -> str:
        return "settings"

    @staticmethod
    def normalize_query(query: str) -> str:
        return query.strip().lower()

    @staticmethod
    def filter_keys(keys: list[str], query: str) -> list[str]:
        if not query:
            return keys
        needle = query.strip().lower()
        if not needle:
            return keys
        return [key for key in keys if needle in key.lower()]

    @staticmethod
    def page_keys(keys: list[str], *, page_index: int, page_size: int) -> list[str]:
        if not keys:
            return []
        size = max(1, page_size)
        start = max(0, page_index) * size
        end = min(len(keys), start + size)
        return keys[start:end]
