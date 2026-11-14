"""Business service for help screen state and filtering."""

from __future__ import annotations


class HelpService:
    """Encapsulates help-topic business logic."""

    def component_name(self) -> str:
        return "help"

    @staticmethod
    def normalize_query(query: str) -> str:
        return query.strip().lower()

    @staticmethod
    def filter_topics(topics: list[str], query: str) -> list[str]:
        if not query:
            return topics
        needle = query.strip().lower()
        if not needle:
            return topics
        return [topic for topic in topics if needle in topic.lower()]
