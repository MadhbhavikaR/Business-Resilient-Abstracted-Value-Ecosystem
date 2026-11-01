"""Tests for centralized logging setup."""

import io
import logging
import re

import pytest

from brave.core.config.models import Config
from brave.engine.logging_setup import (
    LEVELS,
    _FILE_HANDLER_MARKER,
    _HANDLER_MARKER,
    configure_logging,
)


def _marked_handlers():
    return [h for h in logging.getLogger().handlers if getattr(h, _HANDLER_MARKER, False)]


def _marked_file_handlers():
    return [h for h in logging.getLogger().handlers if getattr(h, _FILE_HANDLER_MARKER, False)]


@pytest.fixture(autouse=True)
def reset_root_logging():
    """Remove handlers installed by configure_logging so tests stay isolated."""
    root = logging.getLogger()
    original_level = root.level
    for handler in list(root.handlers):
        if getattr(handler, _HANDLER_MARKER, False) or getattr(
            handler, _FILE_HANDLER_MARKER, False
        ):
            root.removeHandler(handler)
            try:
                handler.close()
            except OSError:
                pass
    yield
    for handler in list(root.handlers):
        if getattr(handler, _HANDLER_MARKER, False) or getattr(
            handler, _FILE_HANDLER_MARKER, False
        ):
            root.removeHandler(handler)
            try:
                handler.close()
            except OSError:
                pass
    root.setLevel(original_level)


def test_known_level_names_map_to_logging_constants():
    assert LEVELS["debug"] == logging.DEBUG
    assert LEVELS["info"] == logging.INFO
    assert LEVELS["warning"] == logging.WARNING
    assert LEVELS["warn"] == logging.WARNING
    assert LEVELS["error"] == logging.ERROR
    assert LEVELS["critical"] == logging.CRITICAL


def test_default_is_info_on_current_stderr(monkeypatch):
    buffer = io.StringIO()
    monkeypatch.setattr("sys.stderr", buffer)
    configure_logging(Config(values={}))
    assert logging.getLogger().level == logging.INFO
    handlers = _marked_handlers()
    assert len(handlers) == 1
    assert handlers[0].stream is buffer


def test_level_comes_from_log_level_config_key(monkeypatch):
    monkeypatch.setattr("sys.stderr", io.StringIO())
    configure_logging(Config(values={"log.level": "debug"}))
    assert logging.getLogger().level == logging.DEBUG


def test_unknown_level_raises_value_error():
    try:
        configure_logging(Config(values={"log.level": "loud"}))
    except ValueError as exc:
        assert "unknown log level 'loud'" in str(exc)
        return
    raise AssertionError("expected ValueError")


def test_second_call_reuses_handler_and_updates_levels(monkeypatch):
    buffer = io.StringIO()
    monkeypatch.setattr("sys.stderr", buffer)
    configure_logging(Config(values={"log.level": "debug"}))
    first = _marked_handlers()[0]
    configure_logging(Config(values={}))  # default info must take effect too
    handlers = _marked_handlers()
    assert len(handlers) == 1 and handlers[0] is first
    assert logging.getLogger().level == logging.INFO


def test_formatted_output_reaches_configured_stream(monkeypatch):
    buffer = io.StringIO()
    monkeypatch.setattr("sys.stderr", buffer)
    configure_logging(Config(values={"log.level": "debug"}))
    logger = logging.getLogger("brave.logging.test")
    logger.info("hello %s", "world")
    line = next(line for line in buffer.getvalue().splitlines() if ": hello world" in line)
    assert re.match(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d+ ", line)
    assert line.endswith("INFO     brave.logging.test: hello world")


def test_debug_records_filtered_at_info_level(monkeypatch):
    buffer = io.StringIO()
    monkeypatch.setattr("sys.stderr", buffer)
    configure_logging(Config(values={}))  # default info
    logging.getLogger("brave.logging.test").debug("hidden detail")
    assert "hidden detail" not in buffer.getvalue()


def test_debug_records_pass_at_debug_level(monkeypatch):
    buffer = io.StringIO()
    monkeypatch.setattr("sys.stderr", buffer)
    configure_logging(Config(values={"log.level": "debug"}))
    logging.getLogger("brave.logging.test").debug("visible detail")
    assert "visible detail" in buffer.getvalue()


def test_general_file_logging_writes_to_rotating_file(tmp_path):
    log_path = tmp_path / "logs" / "brave.log"
    configure_logging(
        Config(
            values={
                "log.level": "info",
                "general.log.file.enabled": True,
                "general.log.file.level": "debug",
                "general.log.file.path": str(log_path),
                "general.log.file.max_mb": 1,
            }
        )
    )

    logger = logging.getLogger("brave.logging.file")
    logger.debug("debug line")
    logger.info("info line")

    assert len(_marked_file_handlers()) == 1
    content = log_path.read_text(encoding="utf-8")
    assert "debug line" in content
    assert "info line" in content


def test_general_file_logging_can_be_disabled(tmp_path):
    log_path = tmp_path / "logs" / "brave.log"
    configure_logging(
        Config(
            values={
                "general.log.file.enabled": True,
                "general.log.file.path": str(log_path),
            }
        )
    )
    assert len(_marked_file_handlers()) == 1

    configure_logging(Config(values={"general.log.file.enabled": False}))
    assert _marked_file_handlers() == []
