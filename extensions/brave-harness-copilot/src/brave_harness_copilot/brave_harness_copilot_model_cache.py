"""Caches the Copilot model list and the reasoning levels of each model for a time to live."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Iterable
from pathlib import Path

logger = logging.getLogger(__name__)

MODEL_CACHE_FILE = "copilot-model-cache.json"


class CopilotModelCache:
    """Keeps the model cards and reasoning levels in the BRAVE home folder.

    An entry older than the time to live is ignored. A time to live of 0 turns the cache off.
    A file that cannot be read or parsed is logged and ignored. The next save replaces it.
    """

    def __init__(self, path: Path, ttl_seconds: float, clock: Callable[[], float] = time.time) -> None:
        self._path = path
        self._ttl_seconds = ttl_seconds
        self._clock = clock

    def cached_models(self) -> tuple[dict[str, str], ...] | None:
        """Return the cached model cards, or None when there is no fresh list."""
        entry = self._fresh(self._load().get("models"))
        if entry is None:
            return None
        cards = entry.get("cards")
        if not isinstance(cards, list) or not all(isinstance(card, dict) for card in cards):
            return None
        return tuple({str(key): str(value) for key, value in card.items()} for card in cards)

    def cached_efforts(self, model: str) -> tuple[str, ...] | None:
        """Return the cached reasoning levels of ``model``, or None when there are no fresh levels."""
        efforts = self._load().get("efforts")
        if not isinstance(efforts, dict):
            return None
        entry = self._fresh(efforts.get(model))
        if entry is None:
            return None
        levels = entry.get("levels")
        if not isinstance(levels, list) or not all(isinstance(level, str) for level in levels):
            return None
        return tuple(levels)

    def save_models(self, cards: Iterable[dict[str, str]]) -> None:
        """Replace the cached model list with ``cards``."""
        data = self._load()
        data["models"] = {"fetched_at": self._clock(), "cards": [dict(card) for card in cards]}
        self._write(data)

    def save_efforts(self, model: str, levels: Iterable[str]) -> None:
        """Store the reasoning levels of ``model`` and keep the other models."""
        data = self._load()
        efforts = data.get("efforts")
        if not isinstance(efforts, dict):
            efforts = {}
        efforts[model] = {"fetched_at": self._clock(), "levels": list(levels)}
        data["efforts"] = efforts
        self._write(data)

    def _fresh(self, entry: object) -> dict[str, object] | None:
        if self._ttl_seconds <= 0 or not isinstance(entry, dict):
            return None
        fetched_at = entry.get("fetched_at")
        if isinstance(fetched_at, bool) or not isinstance(fetched_at, (int, float)):
            return None
        if self._clock() - fetched_at > self._ttl_seconds:
            return None
        return entry

    def _load(self) -> dict[str, object]:
        if not self._path.is_file():
            return {}
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            logger.warning(
                "copilot model cache in %s cannot be read, asking Copilot again: %s. "
                "fix: delete the file or correct its JSON.",
                self._path,
                exc,
            )
            return {}
        if not isinstance(data, dict):
            logger.warning(
                "copilot model cache in %s must be a JSON object, asking Copilot again. "
                "fix: delete the file or correct its JSON.",
                self._path,
            )
            return {}
        return data

    def _write(self, data: dict[str, object]) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            logger.warning(
                "copilot model cache was not saved to %s, the next start asks Copilot again: %s. "
                "fix: check the folder permissions.",
                self._path,
                exc,
            )
