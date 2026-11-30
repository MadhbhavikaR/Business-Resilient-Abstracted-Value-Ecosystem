"""Validated settings for the brave-workflows extension."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

_DEFAULT_RUNS_DIR = ".brave/workflow-runs"
_DEFAULT_WORKFLOWS_DIR = "workflows"


@dataclass(frozen=True)
class WorkflowSettings:
    """Immutable runtime settings. Built once from ``config.yaml`` values.

    Attributes:
        workflows_dir: Directory of Serverless workflow files. Relative paths
            resolve against the extension root.
        runs_dir: Directory that stores one sub-directory per run. Relative
            paths resolve against the current working directory.
        default_harness: Harness used when a step names none.
        harness_timeout_seconds: Wall-clock limit for one harness invocation.
        harness_max_attempts: Maximum AI attempts for one harness step.
        max_transitions: Maximum state transitions per run.
        max_ai_attempts: Maximum harness invocations per run.
        stale_run_seconds: Heartbeat age after which a running run counts as
            abandoned and may resume. Always greater than the longest time a
            harness step can spend between two checkpoints.
    """

    workflows_dir: Path
    runs_dir: Path
    default_harness: str
    harness_timeout_seconds: float
    harness_max_attempts: int
    max_transitions: int
    max_ai_attempts: int
    stale_run_seconds: float

    @classmethod
    def from_config(cls, config: Mapping[str, Any], extension_root: Path) -> "WorkflowSettings":
        """Build settings from a config mapping, applying defaults.

        Raises:
            ValueError: If a value has the wrong type, is out of range, or the stale
                limit does not exceed the longest harness step.
        """
        workflows_dir = _text(config, "workflows_dir", _DEFAULT_WORKFLOWS_DIR)
        runs_dir = _text(config, "runs_dir", _DEFAULT_RUNS_DIR)
        default_harness = _text(config, "default_harness", "copilot")
        if not default_harness:
            raise ValueError("default_harness must not be empty")
        timeout = _number(config, "harness_timeout_seconds", 300.0)
        if timeout <= 0:
            raise ValueError("harness_timeout_seconds must be greater than zero")
        max_attempts = _positive_int(config, "harness_max_attempts", 3)
        stale = _number(config, "stale_run_seconds", 1800.0)
        if stale <= timeout * max_attempts:
            raise ValueError(
                "stale_run_seconds must be greater than harness_timeout_seconds multiplied "
                "by harness_max_attempts"
            )
        return cls(
            workflows_dir=_resolve(Path(workflows_dir), extension_root),
            runs_dir=_resolve(Path(runs_dir), Path.cwd()),
            default_harness=default_harness,
            harness_timeout_seconds=timeout,
            harness_max_attempts=max_attempts,
            max_transitions=_positive_int(config, "max_transitions", 100),
            max_ai_attempts=_positive_int(config, "max_ai_attempts", 10),
            stale_run_seconds=stale,
        )


def _resolve(path: Path, base: Path) -> Path:
    return path if path.is_absolute() else (base / path).resolve()


def _text(config: Mapping[str, Any], key: str, default: str) -> str:
    value = config.get(key, default)
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string")
    return value.strip()


def _number(config: Mapping[str, Any], key: str, default: float) -> float:
    value = config.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{key} must be a number")
    return float(value)


def _positive_int(config: Mapping[str, Any], key: str, default: int) -> int:
    value = config.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{key} must be a positive integer")
    return value
