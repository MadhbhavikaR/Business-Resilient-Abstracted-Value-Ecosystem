"""Pseudo-terminal session tests. POSIX only."""

from __future__ import annotations

import os
import time

import pytest

if os.name == "nt":
    pytestmark = pytest.mark.skipif(os.name == "nt", reason="PTY sessions need POSIX")
    PtySession = None
else:
    from brave_terminal.brave_terminal_pty_session import PtySession


def _wait_for_text(session: object, needle: str, timeout: float = 5.0) -> str:
    deadline = time.monotonic() + timeout
    text = ""
    while time.monotonic() < deadline:
        text = session.snapshot().plain  # type: ignore[attr-defined]
        if needle in text:
            return text
        time.sleep(0.05)
    return text


def test_child_output_appears_in_snapshot_and_stop_ends_process() -> None:
    session = PtySession(["cat"], rows=10, cols=40)
    try:
        assert session.is_running
        session.write(b"hello-pty\n")

        assert "hello-pty" in _wait_for_text(session, "hello-pty")
    finally:
        session.stop()

    assert session.is_running is False


def test_stop_is_idempotent() -> None:
    session = PtySession(["cat"])

    session.stop()
    session.stop()

    assert session.is_running is False


def test_write_after_stop_is_ignored() -> None:
    session = PtySession(["cat"])
    session.stop()

    session.write(b"ignored\n")


def test_resize_updates_screen_size() -> None:
    session = PtySession(["cat"], rows=10, cols=40)
    try:
        session.resize(12, 60)
        assert session.snapshot().plain.count("\n") + 1 == 12
    finally:
        session.stop()


def test_exit_code_is_reported_after_child_exits() -> None:
    session = PtySession(["/bin/sh", "-c", "exit 3"])
    deadline = time.monotonic() + 5.0
    while session.is_running and time.monotonic() < deadline:
        time.sleep(0.02)
    session.stop()

    assert session.exit_code == 3


def test_snapshot_is_reused_until_the_screen_changes() -> None:
    session = PtySession(["cat"], rows=10, cols=40)
    try:
        first_version = session.version
        first = session.snapshot()
        assert session.snapshot() is first

        session.write(b"cache-probe\n")
        _wait_for_text(session, "cache-probe")

        assert session.version != first_version
        assert session.snapshot() is not first
    finally:
        session.stop()


def test_write_returns_without_waiting_for_a_busy_child() -> None:
    session = PtySession(["sh", "-c", "sleep 3"], rows=10, cols=40)
    try:
        started = time.monotonic()
        for _ in range(200):
            session.write(b"x")
        elapsed = time.monotonic() - started

        assert elapsed < 0.5
    finally:
        session.stop()
