"""Tests for extension source resolution installer behavior."""

from __future__ import annotations

import subprocess
import sys

import pytest

from brave.core.extensions import resolution


def test_pip_install_uses_python_pip_when_available(monkeypatch):
    calls: list[list[str]] = []

    def fake_run(command, capture_output, text, check, timeout):
        del capture_output, text, check, timeout
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr(resolution.subprocess, "run", fake_run)

    resolution._pip_install("demo-ext==1.0")

    assert calls == [[sys.executable, "-m", "pip", "install", "demo-ext==1.0"]]


def test_pip_install_falls_back_to_uv_when_pip_module_missing(monkeypatch):
    calls: list[list[str]] = []

    def fake_run(command, capture_output, text, check, timeout):
        del capture_output, text, check, timeout
        calls.append(command)
        if command[:3] == [sys.executable, "-m", "pip"]:
            return subprocess.CompletedProcess(
                command,
                1,
                stdout="",
                stderr="No module named pip",
            )
        if command[:3] == ["uv", "--system-certs", "pip"]:
            return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")
        raise AssertionError(f"unexpected command: {command}")

    monkeypatch.setattr(resolution.subprocess, "run", fake_run)

    resolution._pip_install("demo-ext==1.0")

    assert calls == [
        [sys.executable, "-m", "pip", "install", "demo-ext==1.0"],
        ["uv", "--system-certs", "pip", "install", "demo-ext==1.0"],
    ]


def test_pip_install_raises_when_uv_fallback_not_available(monkeypatch):
    def fake_run(command, capture_output, text, check, timeout):
        del capture_output, text, check, timeout
        if command[:3] == [sys.executable, "-m", "pip"]:
            return subprocess.CompletedProcess(
                command,
                1,
                stdout="",
                stderr="No module named pip",
            )
        if command[:3] == ["uv", "--system-certs", "pip"]:
            raise FileNotFoundError("uv missing")
        raise AssertionError(f"unexpected command: {command}")

    monkeypatch.setattr(resolution.subprocess, "run", fake_run)

    with pytest.raises(RuntimeError, match="fallback installer unavailable"):
        resolution._pip_install("demo-ext==1.0")
