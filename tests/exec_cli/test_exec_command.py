"""Tests for ExecCommand: routing, exit codes, and output streams."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from typing import Any

import pytest
from brave.exec_cli import ExecCommand
from brave_core_sdk import CliCommand, CliParameter, CliResult
from doubles.exec_cli.demo_extension import DemoExtension
from doubles.exec_cli.fake_engine import FakeEngine
from doubles.exec_cli.fake_runner import FakeRunner
from doubles.exec_cli.missing_dependency_runner import MissingDependencyRunner
from doubles.exec_cli.missing_source_runner import MissingSourceRunner
from doubles.exec_cli.rejecting_runner import RejectingRunner


def _commands() -> tuple[CliCommand, ...]:
    def say(inputs: dict[str, str]) -> CliResult:
        return CliResult(text=f"hello {inputs['who']}", data={"who": inputs["who"]})

    def explode(_inputs: dict[str, str]) -> CliResult:
        raise RuntimeError("boom")

    def silent(_inputs: dict[str, str]) -> CliResult:
        return CliResult(text="")

    return (
        CliCommand(name="silent", summary="prints nothing", handler=silent),
        CliCommand(
            name="say:hello",
            summary="say hello",
            handler=say,
            parameters=(CliParameter(name="who", description="who", required=True, positional=True),),
        ),
        CliCommand(name="explode", summary="always fails", handler=explode),
    )


def _run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str, FakeEngine]:
    engine = FakeEngine({"demo": DemoExtension(_commands())})
    code = ExecCommand(FakeRunner(engine)).main(argv)  # type: ignore[arg-type]
    captured = capsys.readouterr()
    return code, captured.out, captured.err, engine


def test_text_output_and_exit_zero(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _, engine = _run(["say:hello", "world"], capsys)
    assert code == 0
    assert out.strip() == "hello world"
    assert engine.stopped


def test_empty_text_result_prints_nothing_to_stdout(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _, _ = _run(["silent"], capsys)
    assert code == 0
    assert out == ""


def test_json_flag_prints_parseable_result(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _, _ = _run(["say:hello", "world", "--json"], capsys)
    assert code == 0
    payload: dict[str, Any] = json.loads(out)
    assert payload["data"] == {"who": "world"}


def test_list_json_is_parseable(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _, _ = _run(["--list", "--json"], capsys)
    assert code == 0
    assert json.loads(out)


def test_missing_required_input_exits_two(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, err, _ = _run(["say:hello"], capsys)
    assert code == 2
    assert out == ""
    assert "required" in err


def test_unknown_command_exits_two_with_fix(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, err, _ = _run(["nope"], capsys)
    assert code == 2
    assert out == ""
    assert "fix: run 'brave exec --list'" in err


def test_handler_failure_exits_one_and_keeps_stdout_clean(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, out, err, engine = _run(["explode"], capsys)
    assert code == 1
    assert out == ""
    assert "failed; see logs" in err
    assert engine.stopped


@pytest.fixture
def restore_root_log_level() -> Iterator[None]:
    root = logging.getLogger()
    saved = root.level
    yield
    root.setLevel(saved)


def test_log_level_defaults_to_warning(
    capsys: pytest.CaptureFixture[str], restore_root_log_level: None
) -> None:
    code, _, _, _ = _run(["say:hello", "world"], capsys)
    assert code == 0
    assert logging.getLogger().level == logging.WARNING


def test_log_level_option_overrides_default(
    capsys: pytest.CaptureFixture[str], restore_root_log_level: None
) -> None:
    code, out, _, _ = _run(["--log-level", "debug", "say:hello", "world"], capsys)
    assert code == 0
    assert out.strip() == "hello world"
    assert logging.getLogger().level == logging.DEBUG


def test_command_help_exits_zero_and_lists_inputs(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _, _ = _run(["say:hello", "--help"], capsys)
    assert code == 0
    assert "who" in out


def test_platform_start_error_exits_two_with_fix(capsys: pytest.CaptureFixture[str]) -> None:
    code = ExecCommand(RejectingRunner()).main(["say:hello", "world"])  # type: ignore[arg-type]
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "fix: export it" in captured.err
    assert "Traceback" not in captured.err


def test_missing_dependency_exits_two_without_traceback(capsys: pytest.CaptureFixture[str]) -> None:
    code = ExecCommand(MissingDependencyRunner()).main(["say:hello", "world"])  # type: ignore[arg-type]
    captured = capsys.readouterr()
    assert code == 2
    assert "requires 'y'" in captured.err
    assert "Traceback" not in captured.err


def test_missing_extension_path_exits_two_with_fix(capsys: pytest.CaptureFixture[str]) -> None:
    code = ExecCommand(MissingSourceRunner()).main(["say:hello", "world"])  # type: ignore[arg-type]
    captured = capsys.readouterr()
    assert code == 2
    assert "does not exist: /nope" in captured.err
    assert "fix: check that every --extension path" in captured.err
    assert "Traceback" not in captured.err
