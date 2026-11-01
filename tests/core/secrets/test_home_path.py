"""Tests for the BRAVE_HOME resolution helper."""

from __future__ import annotations

from pathlib import Path

from brave.core.secrets.home_path import BRAVE_HOME_ENV, brave_home


def test_env_override_wins() -> None:
    expected = Path.home() / "brave-home-override"
    assert brave_home({BRAVE_HOME_ENV: str(expected)}) == expected


def test_default_is_user_dot_brave() -> None:
    # An empty environ pins the fallback deterministically (no os.environ read).
    assert brave_home({}) == Path.home() / ".brave"


def test_none_reads_os_environ(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv(BRAVE_HOME_ENV, str(tmp_path))

    assert brave_home(None) == tmp_path
