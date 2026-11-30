"""Tests for in-memory runtime activity log store."""

from __future__ import annotations

import logging

from brave_tui.tui_runtime_pkg.brave_tui_runtime_log_store import RuntimeLogStore


def test_runtime_log_store_records_explicit_runtime_entries_only() -> None:
    store = RuntimeLogStore(max_entries=5)
    baseline = len(store.list_items())

    logging.getLogger("brave.runtime.test").warning("should not be auto-captured")
    assert len(store.list_items()) == baseline

    store.append_runtime_entry(
        logger="brave.tui.notifications",
        level="INFO",
        message="[notification:push] test entry",
    )
    items = store.list_items()
    assert len(items) == baseline + 1
    assert items[-1]["logger"] == "brave.tui.notifications"
    assert "test entry" in items[-1]["message"]
