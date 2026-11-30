"""Settings shared by every agents harness, read from the ``agents`` config section."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class HarnessAgentsSettings:
    """Validated settings from the ``agents`` section of config.yaml.

    Each harness reads the keys that apply to it. A harness with no handoff
    concept ignores ``handoff_retention_days``.
    """

    handoff_retention_days: int = 30
    stop_wait_seconds: float = 10.0
    popup_wait_seconds: float = 120.0
    model_cache_ttl_seconds: float = 3600.0

    DESCRIPTIONS: ClassVar[dict[str, str]] = {
        "model_cache_ttl_seconds": (
            "Seconds that the saved model list and reasoning effort levels are used before Copilot "
            "is asked again. Number of 0 or more. 0 turns the cache off."
        ),
        "handoff_retention_days": (
            "Days that a handoff file is kept in the BRAVE home handoffs folder. "
            "Files older than this are deleted when the next handoff is written. "
            "Whole number, at least 1."
        ),
        "stop_wait_seconds": (
            "Seconds that the next prompt waits for a stopped prompt to end. "
            "When it does not end in time, the harness process restarts with a handoff file. "
            "Number above 0."
        ),
        "popup_wait_seconds": (
            "Seconds that a question or permission popup waits for an answer. "
            "The popup shows a countdown. When the time ends, the popup closes and the prompt "
            "stops with a timeout message. The prompt run limit (300 s) keeps running. "
            "Number above 0."
        ),
    }

    @classmethod
    def from_section(cls, values: Mapping[str, object]) -> HarnessAgentsSettings:
        """Build the settings from the ``agents`` config section.

        Raises:
            ValueError: When ``handoff_retention_days`` is not a whole number of at least 1,
                or ``stop_wait_seconds`` or ``popup_wait_seconds`` is not a number above 0,
                or ``model_cache_ttl_seconds`` is not a number of 0 or more.
        """
        raw_days = values.get("handoff_retention_days", cls.handoff_retention_days)
        if isinstance(raw_days, bool) or not isinstance(raw_days, int) or raw_days < 1:
            raise ValueError(
                "agents.handoff_retention_days must be a whole number of days, at least 1. "
                "fix: set it in the agents section of config.yaml."
            )
        raw_wait = values.get("stop_wait_seconds", cls.stop_wait_seconds)
        if isinstance(raw_wait, bool) or not isinstance(raw_wait, (int, float)) or raw_wait <= 0:
            raise ValueError(
                "agents.stop_wait_seconds must be a number of seconds above 0. "
                "fix: set it in the agents section of config.yaml."
            )
        raw_popup = values.get("popup_wait_seconds", cls.popup_wait_seconds)
        if isinstance(raw_popup, bool) or not isinstance(raw_popup, (int, float)) or raw_popup <= 0:
            raise ValueError(
                "agents.popup_wait_seconds must be a number of seconds above 0. "
                "fix: set it in the agents section of config.yaml."
            )
        raw_ttl = values.get("model_cache_ttl_seconds", cls.model_cache_ttl_seconds)
        if isinstance(raw_ttl, bool) or not isinstance(raw_ttl, (int, float)) or raw_ttl < 0:
            raise ValueError(
                "agents.model_cache_ttl_seconds must be a number of seconds, 0 or more. "
                "fix: set it in the agents section of config.yaml."
            )
        return cls(
            handoff_retention_days=raw_days,
            stop_wait_seconds=float(raw_wait),
            popup_wait_seconds=float(raw_popup),
            model_cache_ttl_seconds=float(raw_ttl),
        )
