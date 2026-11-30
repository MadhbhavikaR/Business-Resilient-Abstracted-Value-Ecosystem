"""Command runner: output capture, exit codes, and timeout kill."""

from __future__ import annotations

import asyncio
import os

import pytest
from brave_terminal.brave_terminal_command_runner import CommandRunner

posix_only = pytest.mark.skipif(os.name == "nt", reason="uses POSIX shell commands")


@posix_only
def test_captures_stdout_and_stderr_with_exit_zero() -> None:
    result = asyncio.run(CommandRunner().run("echo hello; echo oops 1>&2", 5))

    assert result.exit_code == 0
    assert result.timed_out is False
    assert "hello" in result.output
    assert "oops" in result.output


@posix_only
def test_reports_non_zero_exit_code() -> None:
    result = asyncio.run(CommandRunner().run("echo fail; exit 3", 5))

    assert result.exit_code == 3
    assert result.timed_out is False
    assert result.output == "fail"


@posix_only
def test_kills_command_on_timeout() -> None:
    result = asyncio.run(CommandRunner().run("sleep 10", 0.2))

    assert result.timed_out is True
    assert result.exit_code is None


def test_default_shell_argv_is_platform_default() -> None:
    argv = CommandRunner().shell_argv("echo hi")

    if os.name == "nt":
        assert argv[:3] == ["powershell", "-NoProfile", "-Command"]
    else:
        assert argv == ["/bin/sh", "-c", "echo hi"]


def test_configured_posix_shell_uses_dash_c() -> None:
    assert CommandRunner(("bash", "-l")).shell_argv("echo hi") == ["bash", "-l", "-c", "echo hi"]


def test_configured_powershell_uses_dash_command() -> None:
    runner = CommandRunner(("C:/Program Files/PowerShell/7/pwsh.exe",))

    assert runner.shell_argv("Get-Date") == [
        "C:/Program Files/PowerShell/7/pwsh.exe",
        "-Command",
        "Get-Date",
    ]


@posix_only
def test_configured_shell_runs_command() -> None:
    result = asyncio.run(CommandRunner(("/bin/sh",)).run("echo custom", 5))

    assert result.output == "custom"
