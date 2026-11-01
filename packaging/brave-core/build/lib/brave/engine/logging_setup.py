"""Central logging setup shared by core modules and plugin loggers."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys
from typing import Any

LEVELS = {
    "debug": 10,
    "info": 20,
    "warning": 30,
    "warn": 30,
    "error": 40,
    "critical": 50,
}
_HANDLER_MARKER = "_brave_logging"
_FILE_HANDLER_MARKER = "_brave_logging_file"
_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
_DEFAULT_FILE_PATH = "~/.brave/logs/brave.log"


def configure_logging(config: Any | None = None, *, stream=None) -> logging.Handler:
    """Install BRAVE stream/file handlers on the root logger (idempotent).

    Reads ``log.level`` from the resolved config when given; accepted names are
    debug/info/warning|warn/error/critical (default info), unknown ones raise
    ValueError. File logging is configured from ``general.log.file.*``:
    ``enabled`` (bool), ``path`` (default ``~/.brave/logs/brave.log``),
    ``level`` (default same as ``log.level``), and ``max_mb`` (default 50).
    Repeated calls reuse existing BRAVE handlers instead of adding duplicates.
    Returns the active StreamHandler.
    """
    level_name = "info" if config is None else str(config.get("log.level", "") or "info")
    level = _level_from_name(level_name)
    root = logging.getLogger()
    stream_handler: logging.Handler | None = None
    for handler in list(root.handlers):
        if getattr(handler, _HANDLER_MARKER, False):
            handler.setLevel(level)
            root.setLevel(level)
            stream_handler = handler
            break
    if stream_handler is None:
        stream_handler = logging.StreamHandler(sys.stderr if stream is None else stream)
        setattr(stream_handler, _HANDLER_MARKER, True)
        stream_handler.setFormatter(logging.Formatter(_FORMAT))
        stream_handler.setLevel(level)
        root.addHandler(stream_handler)

    file_level = _configure_general_file_handler(root=root, config=config, default_level=level)
    root_level = level if file_level is None else min(level, file_level)
    root.setLevel(root_level)
    return stream_handler


def _configure_general_file_handler(
    root: logging.Logger, config: Any | None, default_level: int
) -> int | None:
    enabled = _bool_value(_config_value(config, "general.log.file.enabled", False))
    level_name = str(_config_value(config, "general.log.file.level", "") or "").strip()
    level = default_level if not level_name else _level_from_name(level_name)
    path_raw = str(_config_value(config, "general.log.file.path", _DEFAULT_FILE_PATH) or "").strip()
    max_mb_raw = _config_value(config, "general.log.file.max_mb", 50)
    max_mb = _int_at_least_one(max_mb_raw)

    for handler in list(root.handlers):
        if getattr(handler, _FILE_HANDLER_MARKER, False):
            root.removeHandler(handler)
            try:
                handler.close()
            except OSError:
                pass

    if not enabled:
        return None

    log_path = Path(path_raw).expanduser()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=max_mb * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    setattr(file_handler, _FILE_HANDLER_MARKER, True)
    file_handler.setFormatter(logging.Formatter(_FORMAT))
    file_handler.setLevel(level)
    root.addHandler(file_handler)
    return level


def _config_value(config: Any | None, key: str, default: Any) -> Any:
    if config is None:
        return default
    getter = getattr(config, "get", None)
    if not callable(getter):
        return default
    return getter(key, default)


def _level_from_name(level_name: str) -> int:
    normalized = str(level_name).strip().lower()
    try:
        return LEVELS[normalized]
    except KeyError as exc:
        raise ValueError(
            f"unknown log level '{normalized}'; expected one of {', '.join(LEVELS)}"
        ) from exc


def _bool_value(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    normalized = str(value).strip().lower()
    return normalized in {"1", "true", "yes", "on"}


def _int_at_least_one(value: Any) -> int:
    try:
        return max(1, int(float(value)))
    except (TypeError, ValueError):
        return 50
