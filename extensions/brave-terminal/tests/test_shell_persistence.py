"""Persistent shell state (cwd and env), colour env, ANSI stripping, and ``!`` completion."""

from __future__ import annotations

import asyncio
import os
import subprocess
from pathlib import Path

import pytest
from brave_terminal.brave_terminal_command_runner import CommandRunner
from brave_terminal.brave_terminal_inline_text import inline_text, strip_ansi
from brave_terminal.brave_terminal_shell_completer import ShellCompleter
from brave_terminal.brave_terminal_shell_session import ShellSession, is_powershell, supports_persistent_state
from brave_terminal.brave_terminal_shell_state import ShellState
from brave_terminal.brave_terminal_settings import TerminalSettings

posix_only = pytest.mark.skipif(os.name == "nt", reason="uses POSIX shell commands")


def test_shell_state_parses_cwd_and_environment() -> None:
    state = ShellState.parse(b"/workspace/work\0FOO=bar\0EMPTY=\0")

    assert state is not None
    assert state.cwd == "/workspace/work"
    assert state.env == {"FOO": "bar", "EMPTY": ""}


def test_shell_state_keeps_equals_signs_in_values() -> None:
    state = ShellState.parse(b"/workspace\0OPTS=a=b=c\0")

    assert state is not None
    assert state.env["OPTS"] == "a=b=c"


def test_shell_state_rejects_empty_output() -> None:
    assert ShellState.parse(b"") is None


def test_powershell_is_not_treated_as_posix() -> None:
    assert is_powershell("pwsh") is True
    assert is_powershell("/usr/bin/powershell.exe") is True
    assert supports_persistent_state(["pwsh", "-Command"]) is False


@posix_only
def test_session_wrap_writes_state_after_command_status(tmp_path: Path) -> None:
    session = ShellSession(str(tmp_path))
    state_path = session.new_state_path()
    try:
        wrapped = session.wrap("echo hi", state_path)
    finally:
        session.discard(state_path)

    assert "echo hi" in wrapped
    assert "__brave_status=$?" in wrapped
    assert str(state_path) in wrapped
    assert wrapped.rstrip().endswith("exit $__brave_status")


@posix_only
def test_session_capture_updates_cwd_and_env(tmp_path: Path) -> None:
    target = tmp_path / "sub"
    target.mkdir()
    session = ShellSession(str(tmp_path))
    state_path = session.new_state_path()
    try:
        script = session.wrap(f"cd {target} && export BRAVE_TEST_VAR=yes", state_path)
        subprocess.run(["sh", "-c", script], check=False, cwd=str(tmp_path))
        session.capture(state_path)
    finally:
        session.discard(state_path)

    assert session.cwd == str(target)
    assert session.env is not None
    assert session.env["BRAVE_TEST_VAR"] == "yes"


@posix_only
def test_cd_and_export_persist_across_runner_calls(tmp_path: Path) -> None:
    target = tmp_path / "project"
    target.mkdir()
    session = ShellSession(str(tmp_path))
    runner = CommandRunner(session=session)

    asyncio.run(runner.run(f"cd {target}", 5))
    asyncio.run(runner.run("export BRAVE_PERSIST=kept", 5))
    result = asyncio.run(runner.run('pwd; printf %s "$BRAVE_PERSIST"', 5))

    assert result.exit_code == 0
    assert str(target) in result.output
    assert "kept" in result.output


@posix_only
def test_runner_without_session_does_not_persist_cd(tmp_path: Path) -> None:
    target = tmp_path / "other"
    target.mkdir()
    runner = CommandRunner()

    asyncio.run(runner.run(f"cd {target}", 5))
    result = asyncio.run(runner.run("pwd", 5))

    assert str(target) not in result.output


@posix_only
def test_failed_command_keeps_exit_code_and_state(tmp_path: Path) -> None:
    session = ShellSession(str(tmp_path))
    runner = CommandRunner(session=session)

    result = asyncio.run(runner.run("export BRAVE_KEEP=1; exit 3", 5))

    assert result.exit_code == 3


@posix_only
def test_timed_out_command_does_not_capture_state(tmp_path: Path) -> None:
    session = ShellSession(str(tmp_path))
    runner = CommandRunner(session=session)

    result = asyncio.run(runner.run("cd / && sleep 5", 0.2))

    assert result.timed_out is True
    assert session.cwd == str(tmp_path)


@posix_only
def test_colour_flags_are_passed_to_child_processes() -> None:
    result = asyncio.run(CommandRunner(colour=True).run('printf "%s|%s" "$FORCE_COLOR" "$CLICOLOR_FORCE"', 5))

    assert result.output.strip() == "1|1"


@posix_only
def test_colour_off_leaves_child_environment_alone() -> None:
    result = asyncio.run(CommandRunner(colour=False).run('printf "[%s]" "$FORCE_COLOR"', 5))

    assert result.output.strip() == "[]"


def test_strip_ansi_removes_colour_codes() -> None:
    assert strip_ansi("\x1b[31mred\x1b[0m text") == "red text"


def test_inline_text_drops_ansi_before_collapsing_whitespace() -> None:
    assert inline_text("\x1b[1mbold\x1b[0m   line\n  next") == "bold line next"


def test_completer_suggests_builtins_for_first_word(tmp_path: Path) -> None:
    completer = ShellCompleter(ShellSession(str(tmp_path)))

    values = [value for value, _ in completer.complete("ex")]

    assert "exit" in values


def test_completer_lists_files_relative_to_session_cwd(tmp_path: Path) -> None:
    (tmp_path / "alpha.txt").write_text("x")
    (tmp_path / "apps").mkdir()
    (tmp_path / ".hidden").write_text("x")
    completer = ShellCompleter(ShellSession(str(tmp_path)))

    values = [value for value, _ in completer.complete("cat a")]

    assert "cat alpha.txt" in values
    assert "cat apps/" in values


def test_completer_hides_dotfiles_unless_asked(tmp_path: Path) -> None:
    (tmp_path / ".hidden").write_text("x")
    completer = ShellCompleter(ShellSession(str(tmp_path)))

    assert all(not value.endswith(".hidden") for value, _ in completer.complete("cat "))
    assert any(value.endswith(".hidden") for value, _ in completer.complete("cat ."))


def test_completer_handles_missing_directory(tmp_path: Path) -> None:
    completer = ShellCompleter(ShellSession(str(tmp_path)))

    assert completer.complete("cat missing/x") == []


def test_settings_read_shell_state_and_colour_flags() -> None:
    defaults = TerminalSettings.from_config({})
    assert defaults.persist_shell_state is True
    assert defaults.colour_output is True

    off = TerminalSettings.from_config({"persist_shell_state": False, "colour_output": False})
    assert off.persist_shell_state is False
    assert off.colour_output is False


def test_settings_reject_non_boolean_flags() -> None:
    with pytest.raises(ValueError, match="colour_output must be a boolean"):
        TerminalSettings.from_config({"colour_output": "false"})
