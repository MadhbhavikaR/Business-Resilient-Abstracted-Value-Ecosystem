"""Tests for the extension test runner."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave_core_sdk.extension_cli import extension_test_runner
from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError
from brave_core_sdk.extension_cli.extension_test_runner import ExtensionTestRunner
from doubles.brave_core_sdk.extension_cli.fake_completed_process import FakeCompletedProcess


def test_run_passes_src_on_pythonpath_and_returns_exit_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "tests").mkdir()
    captured: dict[str, object] = {}

    def fake_run(cmd: list[str], **kwargs: object) -> FakeCompletedProcess:
        captured["cmd"] = cmd
        captured["env"] = kwargs["env"]
        captured["cwd"] = kwargs["cwd"]
        return FakeCompletedProcess(3)

    monkeypatch.setattr(extension_test_runner.subprocess, "run", fake_run)

    code = ExtensionTestRunner().run(tmp_path)

    assert code == 3
    assert captured["cwd"] == tmp_path
    assert str(tmp_path / "src") in str(captured["env"]["PYTHONPATH"])  # type: ignore[index]
    assert "pytest" in captured["cmd"]  # type: ignore[operator]


def test_run_without_tests_directory_raises_with_fix(tmp_path: Path) -> None:
    with pytest.raises(ExtensionCliError) as info:
        ExtensionTestRunner().run(tmp_path)

    assert "no tests directory" in str(info.value)
    assert "tests/" in info.value.fix


def test_no_tests_collected_returns_exit_five_with_fix(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "tests").mkdir()

    monkeypatch.setattr(
        extension_test_runner.subprocess,
        "run",
        lambda cmd, **kw: FakeCompletedProcess(extension_test_runner.NO_TESTS_COLLECTED),
    )

    code = ExtensionTestRunner().run(tmp_path)

    assert code == 5
    err = capsys.readouterr().err
    assert "collected no test functions" in err
    assert "fix:" in err
    assert "test_" in err


def test_run_without_pytest_raises_with_fix(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "tests").mkdir()
    monkeypatch.setattr(extension_test_runner.importlib.util, "find_spec", lambda name: None)

    with pytest.raises(ExtensionCliError) as info:
        ExtensionTestRunner().run(tmp_path)

    assert "pytest is not installed" in str(info.value)
    assert "pytest" in info.value.fix
