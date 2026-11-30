"""Load and validate the flow script that drives the captured page."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

import yaml

from brave_browser_cdp_services.brave_browser_cdp_flow_step import FlowStep


class FlowScript:
    """An ordered list of validated flow steps."""

    MAX_STEPS: ClassVar[int] = 50
    MAX_WAIT_SECONDS: ClassVar[float] = 30.0
    ACTION_KEYS: ClassVar[dict[str, frozenset[str]]] = {
        "goto": frozenset({"url"}),
        "click": frozenset({"selector"}),
        "fill": frozenset({"selector", "value"}),
        "wait": frozenset({"seconds"}),
    }

    def __init__(self, steps: tuple[FlowStep, ...]) -> None:
        """Store already validated steps."""
        self.steps: tuple[FlowStep, ...] = steps

    @classmethod
    def load(cls, path: str) -> FlowScript:
        """Load a YAML or JSON flow file. An empty path gives no steps.

        Raises:
            ValueError: The file is missing, unreadable, or a step is invalid.
        """
        if not path.strip():
            return cls(())
        flow_file = Path(path).expanduser()
        if not flow_file.is_file():
            raise ValueError(
                f"flow file not found at {flow_file}. fix: pass an existing YAML or JSON flow file"
            )
        try:
            data = yaml.safe_load(flow_file.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
            raise ValueError(
                f"flow file {flow_file} cannot be read: {error}. fix: write valid YAML or JSON"
            ) from error
        raw_steps = data.get("steps") if isinstance(data, Mapping) else None
        if not isinstance(raw_steps, list):
            raise ValueError("flow file must hold a 'steps' list. fix: add a steps list to the flow file")
        if len(raw_steps) > cls.MAX_STEPS:
            raise ValueError(
                f"flow file has {len(raw_steps)} steps; the limit is {cls.MAX_STEPS}. fix: split the flow"
            )
        return cls(tuple(cls._parse_step(number, raw) for number, raw in enumerate(raw_steps, start=1)))

    @classmethod
    def _parse_step(cls, number: int, raw: object) -> FlowStep:
        if not isinstance(raw, Mapping):
            raise ValueError(f"flow step {number} must be a mapping. fix: write action and its keys")
        action = str(raw.get("action", "")).strip()
        if action not in cls.ACTION_KEYS:
            raise ValueError(
                f"flow step {number} has unknown action '{action}'. fix: use goto, click, fill, or wait"
            )
        required = cls.ACTION_KEYS[action]
        unknown = sorted(set(raw) - required - {"action"})
        if unknown:
            raise ValueError(f"flow step {number} has unknown keys {unknown}. fix: remove them")
        missing = sorted(required - set(raw))
        if missing:
            raise ValueError(f"flow step {number} is missing {missing}. fix: add the keys for {action}")
        if action == "goto":
            url = _text(raw, "url", number)
            if not url.startswith(("https://", "http://")):
                raise ValueError(
                    f"flow step {number} url must start with https:// or http://. fix: correct the url"
                )
            return FlowStep(number=number, action=action, url=url)
        if action == "wait":
            seconds = raw["seconds"]
            if (
                isinstance(seconds, bool)
                or not isinstance(seconds, int | float)
                or not 0 < seconds <= cls.MAX_WAIT_SECONDS
            ):
                raise ValueError(
                    f"flow step {number} seconds must be a number from 0 to {cls.MAX_WAIT_SECONDS:g}. "
                    "fix: correct the wait time"
                )
            return FlowStep(number=number, action=action, seconds=float(seconds))
        selector = _text(raw, "selector", number)
        if action == "click":
            return FlowStep(number=number, action=action, selector=selector)
        value = raw["value"]
        if not isinstance(value, str):
            raise ValueError(f"flow step {number} value must be text. fix: quote the value")
        return FlowStep(number=number, action=action, selector=selector, value=value)


def _text(raw: Mapping[str, object], key: str, number: int) -> str:
    value = raw[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"flow step {number} {key} must be non-empty text. fix: set {key}")
    return value.strip()
